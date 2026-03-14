"""
Crea campagne Meta end-to-end: campaign → adset → creative → ad.
"""
import logging
from typing import Optional

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.api_clients.meta_ads_client import MetaAdsClient
from marketing_ai.core.models.campaign import CampaignSpec, Campaign
from marketing_ai.config.constants import CampaignStatus

logger = logging.getLogger(__name__)


class CampaignGenerator(BaseModule):
    """
    Orchestratore creazione campagna Meta.
    Riceve CampaignSpec completo (copy + creative + audience + budget)
    e crea la struttura completa su Meta Ads Manager.
    Pubblica evento: marketing.campaign.created
    """

    def __init__(self, db, event_bus, settings, meta_client: MetaAdsClient):
        super().__init__(db, event_bus, settings)
        self.meta = meta_client

    async def create_campaign(self, spec: CampaignSpec) -> Campaign:
        self.log_execution("create_campaign", {
            "name": spec.name,
            "zona": spec.zona,
            "budget": spec.daily_budget_eur,
        })

        # 1. Crea campagna Meta
        meta_campaign = await self.meta.create_campaign(
            name=spec.name,
            objective=spec.objective,
            status="PAUSED",           # Sempre in PAUSED prima della review
            special_ad_categories=["HOUSING"],
        )
        meta_campaign_id = meta_campaign["id"]

        # 2. Crea AdSet per ogni adset spec
        meta_adset_ids = []
        for adset_spec in spec.adsets:
            meta_adset = await self.meta.create_adset(
                campaign_id=meta_campaign_id,
                name=adset_spec.name,
                targeting=adset_spec.targeting.model_dump(),
                daily_budget_cents=int(adset_spec.daily_budget_eur * 100),
                optimization_goal=adset_spec.optimization_goal,
                billing_event=adset_spec.billing_event,
                status="PAUSED",
            )
            meta_adset_ids.append(meta_adset["id"])

        # 3. Crea creative per ogni copy variant
        created_ads = []
        if meta_adset_ids and spec.copy_variants and spec.landing_url:
            adset_id = meta_adset_ids[0]
            for i, copy in enumerate(spec.copy_variants[:3]):  # max 3 creative per adset
                creative_spec = {
                    "page_id": await self._get_page_id(),
                    "link_data": {
                        "link": spec.landing_url,
                        "message": copy.primary_text,
                        "name": copy.headline,
                        "description": copy.description,
                        "call_to_action": {"type": copy.cta},
                    }
                }
                creative = await self.meta.create_ad_creative(
                    name=f"{spec.name}_creative_{i+1}",
                    object_story_spec=creative_spec,
                )
                ad = await self.meta.create_ad(
                    adset_id=adset_id,
                    name=f"{spec.name}_ad_{i+1}",
                    creative_id=creative["id"],
                    status="PAUSED",
                )
                created_ads.append(ad["id"])

        # 4. Salva nel DB
        campaign = Campaign(
            meta_campaign_id=meta_campaign_id,
            name=spec.name,
            status=CampaignStatus.PAUSED,
            objective=spec.objective,
            offer_type=spec.offer_type,
            audience_type=spec.audience_type,
            zona=spec.zona,
            daily_budget_eur=spec.daily_budget_eur,
            meta_data={
                "adset_ids": meta_adset_ids,
                "ad_ids": created_ads,
                "landing_url": spec.landing_url,
            }
        )
        campaign_id = await self._persist_campaign(campaign)
        campaign.id = campaign_id

        self.emit("marketing.campaign.created", {
            "campaign_id": str(campaign_id),
            "meta_campaign_id": meta_campaign_id,
            "name": spec.name,
            "zona": spec.zona,
        })

        return campaign

    async def pause_campaign(self, meta_campaign_id: str) -> None:
        await self.meta.update_campaign(meta_campaign_id, {"status": "PAUSED"})
        async with self.db.session() as session:
            await session.execute(
                "UPDATE campaigns SET status = 'PAUSED', updated_at = NOW() WHERE meta_campaign_id = :id",
                {"id": meta_campaign_id}
            )
        self.emit("marketing.campaign.paused", {"meta_campaign_id": meta_campaign_id})

    async def activate_campaign(self, meta_campaign_id: str) -> None:
        await self.meta.update_campaign(meta_campaign_id, {"status": "ACTIVE"})
        async with self.db.session() as session:
            await session.execute(
                "UPDATE campaigns SET status = 'ACTIVE', updated_at = NOW() WHERE meta_campaign_id = :id",
                {"id": meta_campaign_id}
            )
        self.emit("marketing.campaign.updated", {
            "meta_campaign_id": meta_campaign_id,
            "change": "activated",
        })

    async def scale_budget(self, meta_campaign_id: str, new_daily_budget_eur: float) -> None:
        # Trova adset della campagna
        async with self.db.session() as session:
            row = await session.execute(
                "SELECT meta_data FROM campaigns WHERE meta_campaign_id = :id",
                {"id": meta_campaign_id}
            )
            data = row.fetchone()
        if data and data.meta_data:
            for adset_id in data.meta_data.get("adset_ids", []):
                await self.meta.update_campaign(adset_id, {
                    "daily_budget": int(new_daily_budget_eur * 100 / max(len(data.meta_data.get("adset_ids", [1])), 1))
                })

    async def _get_page_id(self) -> str:
        """Recupera Facebook Page ID dell'agenzia."""
        # In produzione: da config o chiamata API
        return "YOUR_FB_PAGE_ID"

    async def _persist_campaign(self, campaign: Campaign) -> str:
        import json
        async with self.db.session() as session:
            result = await session.execute(
                """
                INSERT INTO campaigns
                    (meta_campaign_id, name, status, objective, offer_type,
                     audience_type, zona, daily_budget_eur, meta_data, created_at)
                VALUES
                    (:meta_id, :name, :status, :objective, :offer_type,
                     :audience_type, :zona, :budget, :meta_data::jsonb, NOW())
                RETURNING id
                """,
                {
                    "meta_id": campaign.meta_campaign_id,
                    "name": campaign.name,
                    "status": campaign.status,
                    "objective": campaign.objective,
                    "offer_type": campaign.offer_type,
                    "audience_type": campaign.audience_type,
                    "zona": campaign.zona,
                    "budget": campaign.daily_budget_eur,
                    "meta_data": json.dumps(campaign.meta_data),
                }
            )
            return result.scalar()
