"""
Audience Manager
Gestisce pubblici Meta: broad, interest, lookalike, custom, retargeting.
Propone e salva ipotesi di targeting.
"""
import json
from datetime import datetime
from database.connection import get_db
from database.models import Audience
from config.settings import settings
from config.milan_zones import MILAN_ZONES, get_zone_info
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("audience_manager")

# Geo targeting Milano
MILAN_GEO = {
    "countries": ["IT"],
    "cities": [{"key": "Milano", "radius": 0, "distance_unit": "kilometer"}],
}

# Interest targeting per proprietari immobiliari
SELLER_INTERESTS = {
    "property_owners": [
        "Real estate", "Property investment", "Home ownership",
        "Mortgage", "Real estate investing",
    ],
    "high_intent": [
        "Selling house", "Real estate agent", "Home valuation",
        "Notary Italy", "Real estate law",
    ],
    "life_events": [
        "Recently moved", "Recently separated", "Job change",
        "Recently retired",  # Useful but must not discriminate by age
    ],
    "financial": [
        "Personal finance", "Investment", "Bank Italy",
        "Financial planning",
    ],
}


class AudienceManager:

    def propose_audiences_for_campaign(
        self,
        quartiere: str,
        seller_segment: str,
        campaign_objective: str = "LEAD_GENERATION",
    ) -> list[dict]:
        """
        Propone una lista di pubblici ottimizzati per una campagna.
        NON crea su Meta finché non approvato (Suggest Mode) o se AUTO mode.
        """
        zone_info = get_zone_info(quartiere)
        audiences = []

        # 1. Broad targeting geografico (sempre il punto di partenza)
        audiences.append({
            "name": f"Broad – {quartiere} – {seller_segment}",
            "type": "broad",
            "geo": self._build_geo_targeting(quartiere),
            "interests": [],
            "demographics": {},
            "broad_targeting": True,
            "hypothesis": f"Broad targeting su {quartiere}: permette a Meta di ottimizzare verso proprietari con segnali di vendita. Costo inizialmente più alto ma data di qualità.",
            "recommended_budget_pct": 40,
        })

        # 2. Interest targeting
        audiences.append({
            "name": f"Interest – Proprietari – {quartiere}",
            "type": "saved",
            "geo": self._build_geo_targeting(quartiere),
            "interests": SELLER_INTERESTS["property_owners"] + SELLER_INTERESTS["high_intent"],
            "demographics": {},
            "broad_targeting": False,
            "hypothesis": "Interesse in real estate + homeownership. Esclude affittuari in cerca di casa.",
            "recommended_budget_pct": 30,
        })

        # 3. Pubblico custom da lead precedenti
        if seller_segment in ["old_listing", "failed_sale", "dissatisfied"]:
            audiences.append({
                "name": f"Custom – Lead Qualificati – {seller_segment}",
                "type": "custom",
                "source_description": "Lista lead qualificati dallo stesso segmento",
                "geo": self._build_geo_targeting(quartiere),
                "hypothesis": "Retargeting di lead simili già convertiti: alta qualità prevista.",
                "recommended_budget_pct": 15,
            })

        # 4. Lookalike (richiede audience source)
        audiences.append({
            "name": f"Lookalike 1% – Proprietari {quartiere}",
            "type": "lookalike",
            "lookalike_source": "lead_qualificati_venditori",
            "lookalike_percentage": 1,
            "geo": MILAN_GEO,
            "hypothesis": "Lookalike 1% da lead qualificati: targeting preciso basato su comportamenti reali.",
            "recommended_budget_pct": 15,
            "note": "Richiede min 100 lead di qualità come source. Creare dopo accumulo sufficiente.",
        })

        return audiences

    def save_audience(self, audience_data: dict) -> str:
        """Salva un pubblico nel database."""
        audience = Audience(
            name=audience_data.get("name", ""),
            audience_type=audience_data.get("type", "broad"),
            source_description=audience_data.get("source_description", ""),
            geo=audience_data.get("geo", {}),
            interests=audience_data.get("interests", []),
            demographics=audience_data.get("demographics", {}),
            hypothesis=audience_data.get("hypothesis", ""),
            status="active",
        )
        with get_db() as db:
            db.add(audience)
            db.flush()
            audience_id = audience.id
        log_audit("save_audience", "audience", audience_id, audience_data.get("name"))
        return audience_id

    def create_on_meta(self, audience_id: str) -> str:
        """
        Crea il pubblico su Meta Ads.
        TODO: Implementare con facebook-business SDK.
        """
        if not settings.meta_configured:
            logger.warning("meta_not_configured", action="create_audience_skipped")
            return ""

        # TODO: Implementare creazione pubblico via Meta Marketing API
        # from facebook_business.adobjects.adaccount import AdAccount
        # from facebook_business.adobjects.customaudience import CustomAudience
        # account = AdAccount(settings.META_AD_ACCOUNT_ID)
        # audience = account.create_custom_audience(fields=[], params={...})

        logger.info("meta_audience_creation_todo", audience_id=audience_id)
        return "meta_audience_id_placeholder"

    def analyze_time_performance(self, entity_type: str = "campaign") -> dict:
        """
        Analizza pattern temporali: orari e giorni con migliori performance.
        """
        from database.models import PerformanceSnapshot, TimePattern
        with get_db() as db:
            snapshots = db.query(PerformanceSnapshot).filter(
                PerformanceSnapshot.entity_type == entity_type,
                PerformanceSnapshot.period == "hourly",
            ).all()

            if not snapshots:
                return {"status": "no_data"}

            by_hour = {}
            for s in snapshots:
                h = s.hour_of_day
                if h is None:
                    continue
                if h not in by_hour:
                    by_hour[h] = {"ctr_sum": 0, "count": 0, "conv_sum": 0}
                if s.ctr:
                    by_hour[h]["ctr_sum"] += s.ctr
                    by_hour[h]["count"] += 1
                if s.conversion_rate:
                    by_hour[h]["conv_sum"] += s.conversion_rate

            best_hours = sorted(
                [(h, v["ctr_sum"] / v["count"] if v["count"] else 0) for h, v in by_hour.items()],
                key=lambda x: x[1],
                reverse=True,
            )[:5]

            return {
                "best_hours": [{"hour": h, "avg_ctr": round(ctr, 2)} for h, ctr in best_hours],
                "recommendation": f"Aumenta budget nelle ore {[h for h, _ in best_hours[:3]]}",
                "sample_size": len(snapshots),
            }

    def suggest_budget_schedule(self, time_analysis: dict) -> dict:
        """Propone schedule di budget basato su pattern temporali."""
        best_hours = [h["hour"] for h in time_analysis.get("best_hours", [])]
        if not best_hours:
            return {"type": "uniform", "rationale": "Dati insufficienti: distribuzione uniforme"}

        return {
            "type": "dayparting",
            "high_budget_hours": best_hours[:3],
            "low_budget_hours": [h for h in range(24) if h not in best_hours[:5]],
            "budget_multiplier_high": 1.5,
            "budget_multiplier_low": 0.7,
            "rationale": f"Concentra il 70% del budget nelle ore {best_hours[:3]} che mostrano CTR più alto",
        }

    def _build_geo_targeting(self, quartiere: str) -> dict:
        """Costruisce targeting geografico specifico per quartiere."""
        return {
            "countries": ["IT"],
            "cities": [{"key": "Milano", "radius": 0, "distance_unit": "kilometer"}],
            "custom_locations": [
                {
                    "address_string": f"{quartiere}, Milano, Italia",
                    "radius": 1,
                    "distance_unit": "kilometer",
                }
            ],
            "location_types": ["home", "recent"],  # Raggiungi chi ABITA o HA ABITATO nella zona
        }
