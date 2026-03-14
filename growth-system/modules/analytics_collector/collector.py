"""
Analytics Collector
Raccoglie metriche da Meta Ads, landing page e CRM.
Produce diagnosi automatiche delle performance.
"""
import json
import time
from datetime import datetime, timedelta
from typing import Optional
import httpx
from database.connection import get_db
from database.models import (
    Campaign, Ad, AdSet, LandingPage, PerformanceSnapshot, Lead
)
from config.settings import settings
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("analytics_collector")

META_INSIGHTS_URL = "https://graph.facebook.com/v19.0/{entity_id}/insights"


class AnalyticsCollector:

    def __init__(self):
        self.http = httpx.Client(timeout=60)

    def pull_meta_insights(
        self,
        entity_type: str,  # campaign | adset | ad
        entity_id: str,
        date_preset: str = "last_7d",
        breakdown: str = None,  # hourly | age | gender
    ) -> dict:
        """
        Scarica insights da Meta Ads API.
        TODO: Collegare con Meta Marketing API reale.
        """
        if not settings.meta_configured:
            logger.warning("meta_not_configured", action="insights_skipped")
            return self._mock_insights(entity_type)

        url = META_INSIGHTS_URL.format(entity_id=entity_id)
        fields = "impressions,clicks,spend,ctr,cpc,cpm,actions,cost_per_action_type,reach"
        params = {
            "access_token": settings.META_ACCESS_TOKEN,
            "date_preset": date_preset,
            "fields": fields,
            "level": entity_type,
        }
        if breakdown:
            params["breakdowns"] = breakdown

        try:
            resp = self.http.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", [{}])[0] if data.get("data") else {}
        except Exception as e:
            logger.error("meta_insights_error", error=str(e), entity_id=entity_id)
            return {}

    def collect_all_campaigns(self, date_preset: str = "last_7d"):
        """Aggiorna le metriche di tutte le campagne attive dal database."""
        with get_db() as db:
            campaigns = db.query(Campaign).filter(Campaign.status == "active").all()
            campaign_ids = [(c.id, c.meta_campaign_id) for c in campaigns]

        logger.info("collecting_campaigns", count=len(campaign_ids))
        for db_id, meta_id in campaign_ids:
            if meta_id:
                insights = self.pull_meta_insights("campaign", meta_id, date_preset)
                self._update_campaign_metrics(db_id, insights)
                self._save_snapshot(db_id, "campaign", insights)
                time.sleep(0.5)  # Rate limiting Meta API

    def collect_all_ads(self, date_preset: str = "last_7d"):
        """Aggiorna metriche di tutti gli ads attivi."""
        with get_db() as db:
            ads = db.query(Ad).filter(Ad.status == "active").all()
            ad_pairs = [(a.id, a.meta_ad_id) for a in ads]

        for db_id, meta_id in ad_pairs:
            if meta_id:
                insights = self.pull_meta_insights("ad", meta_id, date_preset)
                self._update_ad_metrics(db_id, insights)
                self._save_snapshot(db_id, "ad", insights)
                time.sleep(0.3)

    def collect_hourly_breakdown(self, campaign_id: str):
        """Raccoglie breakdown orario per analisi dayparting."""
        with get_db() as db:
            c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
            if not c or not c.meta_campaign_id:
                return

        insights = self.pull_meta_insights("campaign", c.meta_campaign_id, breakdown="hourly_stats_aggregated_by_advertiser_time_zone")
        if not insights:
            return

        for hour_data in insights.get("data", []):
            hour = hour_data.get("hour", 0)
            snap = PerformanceSnapshot(
                entity_type="campaign",
                entity_id=campaign_id,
                period="hourly",
                hour_of_day=int(hour),
                impressions=int(hour_data.get("impressions", 0)),
                clicks=int(hour_data.get("clicks", 0)),
                spend=float(hour_data.get("spend", 0)),
                ctr=float(hour_data.get("ctr", 0)),
                cpm=float(hour_data.get("cpm", 0)),
            )
            with get_db() as db:
                db.add(snap)

    def diagnose_campaign(self, campaign_id: str) -> dict:
        """
        Genera diagnosi automatica basata sulle regole di performance.
        Ogni diagnosi include problema, causa ipotetica e azione consigliata.
        """
        with get_db() as db:
            c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
            if not c:
                return {"error": "campaign_not_found"}

            issues = []
            suggestions = []

            ctr = c.ctr or 0
            cpl = c.cpl or 0
            conv_rate = c.conversion_rate or 0
            impressions = c.impressions or 0
            leads = c.leads_count or 0

            # --- Regole di diagnosi ---

            if impressions < settings.AUTO_MIN_IMPRESSIONS_TO_ACT:
                return {
                    "status": "insufficient_data",
                    "impressions": impressions,
                    "min_required": settings.AUTO_MIN_IMPRESSIONS_TO_ACT,
                }

            # CTR basso → problema creativo
            if ctr < settings.AUTO_PAUSE_CTR_THRESHOLD:
                issues.append({
                    "issue": "ctr_low",
                    "value": ctr,
                    "threshold": settings.AUTO_PAUSE_CTR_THRESHOLD,
                    "diagnosis": "CTR basso: il creativo non ferma lo scroll o non è rilevante per il pubblico",
                    "actions": ["test_new_hooks", "refresh_creative", "check_audience_fit"],
                    "priority": "high",
                })

            # CTR alto ma conv bassa → mismatch ad-landing
            if ctr > 2.0 and conv_rate < 0.02:
                issues.append({
                    "issue": "ad_landing_mismatch",
                    "diagnosis": "CTR buono ma conversione bassa: l'ad promette X e la landing non mantiene la promessa",
                    "actions": ["align_landing_with_ad", "test_landing_variant", "check_form_friction"],
                    "priority": "high",
                })

            # CPL alto → targeting o CPM problema
            if cpl > 0 and leads > 5:
                avg_cpl_reference = 25.0  # TODO: calcolare dalla media reale del DB
                if cpl > avg_cpl_reference * settings.AUTO_PAUSE_CPL_MULTIPLIER:
                    issues.append({
                        "issue": "cpl_high",
                        "value": cpl,
                        "reference": avg_cpl_reference,
                        "diagnosis": "CPL troppo alto: targeting troppo costoso o messaggio non abbastanza rilevante",
                        "actions": ["test_broader_audience", "check_cpm_by_segment", "improve_offer"],
                        "priority": "medium",
                    })

            # Lead economici ma pochi appuntamenti → qualità bassa
            if leads > 10 and cpl < 10:
                issues.append({
                    "issue": "low_quality_leads_suspected",
                    "diagnosis": "Lead economici: verificare se il targeting è troppo broad o l'offerta attira non-proprietari",
                    "actions": ["add_qualifying_question_to_form", "narrow_targeting", "check_lead_quality_manually"],
                    "priority": "medium",
                })

            return {
                "campaign_id": campaign_id,
                "campaign_name": c.name,
                "metrics": {
                    "impressions": impressions,
                    "ctr": ctr,
                    "cpl": cpl,
                    "conv_rate": conv_rate,
                    "leads": leads,
                },
                "issues": issues,
                "overall_health": "critical" if any(i["priority"] == "high" for i in issues) else ("warning" if issues else "good"),
                "diagnosis_at": datetime.utcnow().isoformat(),
            }

    def generate_performance_report(self, period_days: int = 7) -> dict:
        """Report aggregato di tutte le campagne per il periodo."""
        with get_db() as db:
            campaigns = db.query(Campaign).filter(Campaign.status == "active").all()
            leads = db.query(Lead).filter(
                Lead.created_at >= datetime.utcnow() - timedelta(days=period_days)
            ).all()

            total_spend = sum(c.total_spent or 0 for c in campaigns)
            total_leads = len(leads)
            total_impressions = sum(c.impressions or 0 for c in campaigns)
            total_clicks = sum(c.clicks or 0 for c in campaigns)

            avg_cpl = total_spend / total_leads if total_leads else 0
            overall_ctr = (total_clicks / total_impressions * 100) if total_impressions else 0

            by_segment = {}
            for lead in leads:
                seg = (lead.seller_segment or "unknown")
                by_segment.setdefault(seg, {"count": 0, "hot": 0})
                by_segment[seg]["count"] += 1
                if lead.quality == "hot":
                    by_segment[seg]["hot"] += 1

            by_quartiere = {}
            for lead in leads:
                q = lead.quartiere or "unknown"
                by_quartiere.setdefault(q, 0)
                by_quartiere[q] += 1

        return {
            "period_days": period_days,
            "generated_at": datetime.utcnow().isoformat(),
            "summary": {
                "total_spend": round(total_spend, 2),
                "total_leads": total_leads,
                "total_impressions": total_impressions,
                "avg_cpl": round(avg_cpl, 2),
                "overall_ctr": round(overall_ctr, 2),
                "active_campaigns": len(campaigns),
            },
            "by_segment": by_segment,
            "by_quartiere": dict(sorted(by_quartiere.items(), key=lambda x: x[1], reverse=True)),
        }

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _update_campaign_metrics(self, campaign_id: str, insights: dict):
        if not insights:
            return
        with get_db() as db:
            c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
            if c:
                c.impressions = int(insights.get("impressions", c.impressions or 0))
                c.clicks = int(insights.get("clicks", c.clicks or 0))
                c.total_spent = float(insights.get("spend", c.total_spent or 0))
                c.ctr = float(insights.get("ctr", c.ctr or 0))
                c.cpc = float(insights.get("cpc", c.cpc or 0))
                c.cpm = float(insights.get("cpm", c.cpm or 0))
                leads_actions = [a for a in insights.get("actions", []) if a.get("action_type") == "lead"]
                c.leads_count = int(leads_actions[0]["value"]) if leads_actions else c.leads_count
                if c.leads_count and c.total_spent:
                    c.cpl = c.total_spent / c.leads_count
                if c.clicks and c.impressions:
                    c.conversion_rate = c.leads_count / c.clicks if c.clicks else 0

    def _update_ad_metrics(self, ad_id: str, insights: dict):
        if not insights:
            return
        with get_db() as db:
            a = db.query(Ad).filter(Ad.id == ad_id).first()
            if a:
                a.impressions = int(insights.get("impressions", a.impressions or 0))
                a.clicks = int(insights.get("clicks", a.clicks or 0))
                a.ctr = float(insights.get("ctr", a.ctr or 0))
                a.cpc = float(insights.get("cpc", a.cpc or 0))
                leads_actions = [x for x in insights.get("actions", []) if x.get("action_type") == "lead"]
                a.leads_count = int(leads_actions[0]["value"]) if leads_actions else a.leads_count

    def _save_snapshot(self, entity_id: str, entity_type: str, insights: dict):
        if not insights:
            return
        snap = PerformanceSnapshot(
            entity_type=entity_type,
            entity_id=entity_id,
            period="daily",
            impressions=int(insights.get("impressions", 0)),
            clicks=int(insights.get("clicks", 0)),
            spend=float(insights.get("spend", 0)),
            ctr=float(insights.get("ctr", 0)),
            cpc=float(insights.get("cpc", 0)),
            cpm=float(insights.get("cpm", 0)),
        )
        with get_db() as db:
            db.add(snap)

    def _mock_insights(self, entity_type: str) -> dict:
        """Mock per testing senza credenziali Meta."""
        import random
        impressions = random.randint(1000, 50000)
        clicks = int(impressions * random.uniform(0.008, 0.04))
        leads = int(clicks * random.uniform(0.05, 0.20))
        spend = round(impressions * random.uniform(0.005, 0.015), 2)
        return {
            "impressions": impressions,
            "clicks": clicks,
            "spend": spend,
            "ctr": round(clicks / impressions * 100, 2),
            "cpc": round(spend / clicks, 2) if clicks else 0,
            "cpm": round(spend / impressions * 1000, 2),
            "actions": [{"action_type": "lead", "value": str(leads)}],
        }
