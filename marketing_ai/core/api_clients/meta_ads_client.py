"""
Client per Meta Ads API (Facebook Marketing API).
Wrappa tutte le chiamate: campagne, adset, ads, insights, audiences.
"""
import logging
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger(__name__)


class MetaAdsClient:
    """
    Wrapper Meta Marketing API v19.0.
    Docs: https://developers.facebook.com/docs/marketing-apis
    """

    def __init__(self, app_id: str, app_secret: str, access_token: str,
                 ad_account_id: str, api_version: str = "v19.0"):
        self.access_token = access_token
        self.ad_account_id = ad_account_id  # act_XXXXXXXXX
        self.base_url = f"https://graph.facebook.com/{api_version}"
        self._client = httpx.AsyncClient(timeout=30.0)

    # ── Campagne ─────────────────────────────────────────────────────────────

    async def create_campaign(self, name: str, objective: str,
                               status: str = "PAUSED",
                               special_ad_categories: List[str] = None) -> Dict:
        """Crea una nuova campagna."""
        payload = {
            "name": name,
            "objective": objective,
            "status": status,
            "special_ad_categories": special_ad_categories or ["HOUSING"],
            "access_token": self.access_token,
        }
        return await self._post(f"/{self.ad_account_id}/campaigns", payload)

    async def get_campaigns(self, status_filter: Optional[List[str]] = None) -> List[Dict]:
        """Recupera tutte le campagne dell'account."""
        fields = "id,name,status,objective,daily_budget,lifetime_budget,start_time,stop_time"
        params = {"fields": fields, "access_token": self.access_token}
        if status_filter:
            params["effective_status"] = ",".join(status_filter)
        return await self._get_paged(f"/{self.ad_account_id}/campaigns", params)

    async def update_campaign(self, campaign_id: str, updates: Dict) -> Dict:
        updates["access_token"] = self.access_token
        return await self._post(f"/{campaign_id}", updates)

    # ── Ad Sets ───────────────────────────────────────────────────────────────

    async def create_adset(self, campaign_id: str, name: str, targeting: Dict,
                            daily_budget_cents: int, optimization_goal: str,
                            billing_event: str, bid_amount: Optional[int] = None,
                            status: str = "PAUSED") -> Dict:
        payload = {
            "name": name,
            "campaign_id": campaign_id,
            "targeting": targeting,
            "daily_budget": daily_budget_cents,
            "optimization_goal": optimization_goal,
            "billing_event": billing_event,
            "status": status,
            "access_token": self.access_token,
        }
        if bid_amount:
            payload["bid_amount"] = bid_amount
        return await self._post(f"/{self.ad_account_id}/adsets", payload)

    # ── Ads ──────────────────────────────────────────────────────────────────

    async def create_ad(self, adset_id: str, name: str, creative_id: str,
                         status: str = "PAUSED") -> Dict:
        payload = {
            "name": name,
            "adset_id": adset_id,
            "creative": {"creative_id": creative_id},
            "status": status,
            "access_token": self.access_token,
        }
        return await self._post(f"/{self.ad_account_id}/ads", payload)

    async def create_ad_creative(self, name: str, object_story_spec: Dict,
                                  degrees_of_freedom_spec: Optional[Dict] = None) -> Dict:
        payload = {
            "name": name,
            "object_story_spec": object_story_spec,
            "access_token": self.access_token,
        }
        if degrees_of_freedom_spec:
            payload["degrees_of_freedom_spec"] = degrees_of_freedom_spec
        return await self._post(f"/{self.ad_account_id}/adcreatives", payload)

    # ── Insights (Analytics) ─────────────────────────────────────────────────

    async def get_campaign_insights(self, campaign_id: str,
                                     date_preset: str = "last_7d",
                                     fields: Optional[List[str]] = None) -> Dict:
        default_fields = [
            "impressions", "clicks", "spend", "reach", "frequency",
            "cpm", "cpc", "ctr", "cpp", "actions", "cost_per_action_type",
            "conversions", "cost_per_conversion"
        ]
        params = {
            "fields": ",".join(fields or default_fields),
            "date_preset": date_preset,
            "access_token": self.access_token,
        }
        return await self._get(f"/{campaign_id}/insights", params)

    async def get_account_insights(self, date_preset: str = "last_30d") -> Dict:
        fields = "impressions,clicks,spend,reach,cpm,cpc,ctr,actions,cost_per_action_type"
        params = {
            "fields": fields,
            "date_preset": date_preset,
            "level": "account",
            "access_token": self.access_token,
        }
        return await self._get(f"/{self.ad_account_id}/insights", params)

    # ── Custom Audiences ─────────────────────────────────────────────────────

    async def create_custom_audience(self, name: str, subtype: str,
                                      description: str = "") -> Dict:
        payload = {
            "name": name,
            "subtype": subtype,
            "description": description,
            "access_token": self.access_token,
        }
        return await self._post(f"/{self.ad_account_id}/customaudiences", payload)

    async def add_users_to_audience(self, audience_id: str,
                                     users: List[Dict], schema: List[str]) -> Dict:
        payload = {
            "payload": {"schema": schema, "data": users},
            "access_token": self.access_token,
        }
        return await self._post(f"/{audience_id}/users", payload)

    async def create_lookalike_audience(self, source_audience_id: str,
                                         country: str = "IT",
                                         ratio: float = 0.01) -> Dict:
        payload = {
            "name": f"LAL_{source_audience_id}_{int(ratio*100)}pct",
            "origin_audience_id": source_audience_id,
            "lookalike_spec": {
                "type": "similarity",
                "country": country,
                "ratio": ratio,
            },
            "access_token": self.access_token,
        }
        return await self._post(f"/{self.ad_account_id}/customaudiences", payload)

    # ── Ad Library (competitor analysis) ────────────────────────────────────

    async def search_ad_library(self, search_terms: str,
                                 country: str = "IT",
                                 ad_type: str = "ALL",
                                 limit: int = 50) -> List[Dict]:
        params = {
            "search_terms": search_terms,
            "ad_reached_countries": country,
            "ad_type": ad_type,
            "fields": "id,ad_creation_time,ad_creative_bodies,ad_creative_link_captions,"
                      "ad_creative_link_descriptions,ad_creative_link_titles,"
                      "page_name,page_id,spend,impressions,currency",
            "limit": limit,
            "access_token": self.access_token,
        }
        return await self._get_paged("/ads_archive", params)

    # ── HTTP helpers ─────────────────────────────────────────────────────────

    async def _get(self, endpoint: str, params: Dict) -> Dict:
        resp = await self._client.get(f"{self.base_url}{endpoint}", params=params)
        resp.raise_for_status()
        return resp.json()

    async def _post(self, endpoint: str, payload: Dict) -> Dict:
        resp = await self._client.post(f"{self.base_url}{endpoint}", data=payload)
        resp.raise_for_status()
        return resp.json()

    async def _get_paged(self, endpoint: str, params: Dict) -> List[Dict]:
        results = []
        url = f"{self.base_url}{endpoint}"
        while url:
            resp = await self._client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            results.extend(data.get("data", []))
            url = data.get("paging", {}).get("next")
            params = {}  # next URL già include params
        return results

    async def close(self) -> None:
        await self._client.aclose()
