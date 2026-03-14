"""
Raccoglie metriche da Meta Ads API e le normalizza nel DB.
Gira ogni ora via scheduler.
"""
import logging
from datetime import date, timedelta
from typing import List

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.api_clients.meta_ads_client import MetaAdsClient
from marketing_ai.core.models.analytics import CampaignMetrics
from marketing_ai.config.constants import CampaignStatus

logger = logging.getLogger(__name__)


class AnalyticsCollector(BaseModule):
    """
    Scarica insights da Meta per tutte le campagne attive.
    Normalizza e salva su PostgreSQL.
    Pubblica evento: marketing.analytics.collected
    """

    def __init__(self, db, event_bus, settings, meta_client: MetaAdsClient):
        super().__init__(db, event_bus, settings)
        self.meta = meta_client

    async def collect_all(self) -> List[CampaignMetrics]:
        """Entry point: raccoglie metriche di tutte le campagne attive."""
        self.log_execution("collect_all_analytics")

        # Prendi lista campagne attive dal DB
        active_campaigns = await self._get_active_campaigns()
        logger.info(f"Raccogliendo metriche per {len(active_campaigns)} campagne")

        metrics_list = []
        for campaign in active_campaigns:
            try:
                metrics = await self._collect_campaign_metrics(campaign)
                await self._persist_metrics(metrics)
                metrics_list.append(metrics)
            except Exception as e:
                self.log_error(f"collect_campaign {campaign['meta_campaign_id']}", e)

        # Aggiorna summary account-level
        await self._collect_account_summary()

        self.emit("marketing.analytics.collected", {
            "campaigns_collected": len(metrics_list),
            "date": str(date.today()),
        })

        return metrics_list

    async def _collect_campaign_metrics(self, campaign: dict) -> CampaignMetrics:
        """Scarica e normalizza insights per una singola campagna."""
        raw = await self.meta.get_campaign_insights(
            campaign_id=campaign["meta_campaign_id"],
            date_preset="yesterday",
        )

        data = raw.get("data", [{}])[0] if raw.get("data") else {}

        # Estrai lead dalle actions
        leads = 0
        cost_per_lead = None
        for action in data.get("actions", []):
            if action.get("action_type") in ["lead", "offsite_conversion.fb_pixel_lead"]:
                leads = int(action.get("value", 0))
        for cpa in data.get("cost_per_action_type", []):
            if cpa.get("action_type") in ["lead", "offsite_conversion.fb_pixel_lead"]:
                cost_per_lead = float(cpa.get("value", 0))

        return CampaignMetrics(
            campaign_id=campaign["id"],
            meta_campaign_id=campaign["meta_campaign_id"],
            snapshot_date=date.today() - timedelta(days=1),
            impressions=int(data.get("impressions", 0)),
            reach=int(data.get("reach", 0)),
            frequency=float(data.get("frequency", 0)),
            clicks=int(data.get("clicks", 0)),
            spend_eur=float(data.get("spend", 0)),
            cpm=float(data.get("cpm", 0)),
            cpc=float(data.get("cpc", 0)),
            ctr=float(data.get("ctr", 0)),
            leads=leads,
            cost_per_lead=cost_per_lead,
            raw_data=data,
        )

    async def _persist_metrics(self, m: CampaignMetrics) -> None:
        async with self.db.session() as session:
            await session.execute(
                """
                INSERT INTO campaign_metrics
                    (campaign_id, meta_campaign_id, snapshot_date, impressions, reach,
                     frequency, clicks, spend_eur, cpm, cpc, ctr, leads, cost_per_lead,
                     raw_data, collected_at)
                VALUES
                    (:campaign_id, :meta_id, :snap_date, :impressions, :reach,
                     :freq, :clicks, :spend, :cpm, :cpc, :ctr, :leads, :cpl,
                     :raw::jsonb, NOW())
                ON CONFLICT (meta_campaign_id, snapshot_date) DO UPDATE SET
                    impressions = EXCLUDED.impressions,
                    spend_eur = EXCLUDED.spend_eur,
                    leads = EXCLUDED.leads,
                    cost_per_lead = EXCLUDED.cost_per_lead,
                    collected_at = NOW()
                """,
                {
                    "campaign_id": str(m.campaign_id),
                    "meta_id": m.meta_campaign_id,
                    "snap_date": m.snapshot_date,
                    "impressions": m.impressions,
                    "reach": m.reach,
                    "freq": m.frequency,
                    "clicks": m.clicks,
                    "spend": m.spend_eur,
                    "cpm": m.cpm,
                    "cpc": m.cpc,
                    "ctr": m.ctr,
                    "leads": m.leads,
                    "cpl": m.cost_per_lead,
                    "raw": m.model_dump_json(include={"raw_data"}),
                }
            )

    async def _get_active_campaigns(self) -> List[dict]:
        async with self.db.session() as session:
            result = await session.execute(
                "SELECT id, meta_campaign_id, name FROM campaigns WHERE status = 'ACTIVE'"
            )
            return [dict(row) for row in result.fetchall()]

    async def _collect_account_summary(self) -> None:
        """Snapshot giornaliero dell'account completo."""
        try:
            summary = await self.meta.get_account_insights(date_preset="yesterday")
            data = summary.get("data", [{}])[0] if summary.get("data") else {}
            async with self.db.session() as session:
                await session.execute(
                    """
                    INSERT INTO account_daily_summary
                        (summary_date, total_spend_eur, total_impressions, total_clicks, raw_data)
                    VALUES (:date, :spend, :impr, :clicks, :raw::jsonb)
                    ON CONFLICT (summary_date) DO UPDATE SET
                        total_spend_eur = EXCLUDED.total_spend_eur,
                        total_impressions = EXCLUDED.total_impressions,
                        total_clicks = EXCLUDED.total_clicks
                    """,
                    {
                        "date": date.today() - timedelta(days=1),
                        "spend": float(data.get("spend", 0)),
                        "impr": int(data.get("impressions", 0)),
                        "clicks": int(data.get("clicks", 0)),
                        "raw": str(data),
                    }
                )
        except Exception as e:
            logger.warning(f"Errore raccolta account summary: {e}")
