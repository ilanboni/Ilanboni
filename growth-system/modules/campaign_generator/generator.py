"""
Campaign Generator
Genera nuove campagne complete basate su pattern vincenti, segnali e segmenti.
"""
import json
from datetime import datetime
from database.connection import get_db
from database.models import Campaign, WinningPattern, SellerSegment
from config.settings import settings
from config.milan_zones import MILAN_ZONES, get_zone_info
from config.seller_segments import SELLER_SEGMENTS, get_segment_info
from modules.ads_copy_generator.generator import AdsCopyGenerator
from modules.offer_generator.generator import OfferGenerator
from modules.landing_generator.generator import LandingGenerator
from modules.audience_manager.manager import AudienceManager
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("campaign_generator")
copy_gen = AdsCopyGenerator()
offer_gen = OfferGenerator()
landing_gen = LandingGenerator()
audience_mgr = AudienceManager()


CREATIVE_ANGLES = [
    "valutazione",         # Quanto vale il tuo immobile
    "svendita",            # Stai vendendo sotto prezzo
    "velocita",            # Vendi più velocemente
    "errore",              # Errori comuni dei proprietari
    "cambio_agenzia",      # Perché i proprietari cambiano agenzia
    "costo_sfitto",        # Quanto costa tenere una casa vuota
    "eredita",             # Gestione immobile ereditato
    "dati_zona",           # Prezzi e dati del quartiere
]


class CampaignGenerator:

    def generate_campaign_from_pattern(
        self,
        pattern_id: str,
        quartiere: str,
        seller_segment: str,
        budget: float = 20.0,
    ) -> dict:
        """Genera una campagna completa partendo da un pattern vincente."""
        with get_db() as db:
            pattern = db.query(WinningPattern).filter(WinningPattern.id == pattern_id).first()
            if not pattern:
                logger.warning("pattern_not_found", pattern_id=pattern_id)
                return {}

        return self._build_full_campaign(quartiere, seller_segment, budget, pattern=pattern)

    def generate_campaign_from_signal(
        self,
        quartiere: str,
        signal_type: str,
        signal_count: int,
        budget: float = 20.0,
    ) -> dict:
        """Genera campagna targetizzata su proprietari con segnali di vendita."""
        from modules.imminent_sale_signal_analyzer.analyzer import ImminentSaleSignalAnalyzer
        analyzer = ImminentSaleSignalAnalyzer()

        segment = analyzer._signal_to_segment(signal_type)
        angle = analyzer._signal_to_angle(signal_type)
        hook = analyzer._signal_to_hook(signal_type, quartiere)

        logger.info("generating_campaign_from_signal", quartiere=quartiere, signal=signal_type, count=signal_count)
        return self._build_full_campaign(
            quartiere=quartiere,
            seller_segment=segment,
            budget=budget,
            creative_angle=angle,
            seed_hook=hook,
        )

    def generate_campaign_for_quartiere(
        self,
        quartiere: str,
        seller_segment: str = "max_price",
        budget: float = 15.0,
    ) -> dict:
        """Genera campagna standard per un quartiere."""
        return self._build_full_campaign(quartiere, seller_segment, budget)

    def generate_multi_zone_campaigns(
        self,
        zones: list[str] = None,
        segment: str = "max_price",
        budget_per_zone: float = 10.0,
    ) -> list[dict]:
        """Genera campagne per più quartieri in batch."""
        target_zones = zones or list(MILAN_ZONES.keys())[:5]
        campaigns = []
        for zone in target_zones:
            camp = self.generate_campaign_for_quartiere(zone, segment, budget_per_zone)
            campaigns.append(camp)
        return campaigns

    def _build_full_campaign(
        self,
        quartiere: str,
        seller_segment: str,
        budget: float,
        pattern: WinningPattern = None,
        creative_angle: str = None,
        seed_hook: str = None,
    ) -> dict:
        """Pipeline completa: copy → offerta → landing → pubblici → salva."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        # Scegli angolo creativo
        angle = creative_angle or self._pick_angle(seller_segment)

        # Pattern examples per ispirare il copy
        pattern_examples = [pattern.example] if pattern else []

        logger.info("building_campaign", quartiere=quartiere, segment=seller_segment, angle=angle)

        # 1. Genera offerta
        offers = offer_gen.generate_offers_for_campaign(quartiere, seller_segment, n_offers=2)
        best_offer = offers[0] if offers else {"title": "Valutazione Gratuita", "cta_text": "Richiedi ora"}
        offer_id = offer_gen.save_offer({**best_offer, "quartiere": quartiere, "seller_segment": seller_segment})

        # 2. Genera copy
        copy_package = copy_gen.generate_campaign_copy(
            quartiere=quartiere,
            seller_segment=seller_segment,
            offer_name=best_offer["title"],
            creative_angle=angle,
            pattern_examples=pattern_examples,
            winning_hooks=[seed_hook] if seed_hook else [],
        )

        # 3. Genera landing
        seed_hook_for_landing = seed_hook or (copy_package.get("hooks", [""])[0] if copy_package.get("hooks") else "")
        landing_result = landing_gen.create_full_landing(
            quartiere=quartiere,
            seller_segment=seller_segment,
            offer_id=offer_id,
            offer_name=best_offer["title"],
            creative_angle=angle,
            ad_hook=seed_hook_for_landing,
            ad_promise=best_offer.get("main_promise", ""),
            deploy=True,
        )

        # 4. Proponi pubblici
        audiences = audience_mgr.propose_audiences_for_campaign(quartiere, seller_segment)
        audience_ids = [audience_mgr.save_audience(a) for a in audiences]

        # 5. Salva campagna nel DB
        campaign = Campaign(
            name=f"{quartiere} – {segment_info.get('label', seller_segment)} – {angle} – {datetime.utcnow().strftime('%Y%m%d')}",
            status="draft",
            quartiere=quartiere,
            macro_zona=zone_info.get("macro", ""),
            seller_segment=seller_segment,
            offer_id=offer_id,
            daily_budget=budget,
            strategic_hypothesis=copy_package.get("campaign_overview", {}).get("strategic_hypothesis", ""),
            creative_angle=angle,
            target_description=copy_package.get("campaign_overview", {}).get("target_description", ""),
        )
        with get_db() as db:
            db.add(campaign)
            db.flush()
            campaign_id = campaign.id

        log_audit("generate_campaign", "campaign", campaign_id, details={
            "quartiere": quartiere, "segment": seller_segment, "budget": budget
        })

        return {
            "campaign_id": campaign_id,
            "campaign_name": campaign.name,
            "quartiere": quartiere,
            "seller_segment": seller_segment,
            "creative_angle": angle,
            "offer": best_offer,
            "offer_id": offer_id,
            "landing_url": landing_result.get("url"),
            "landing_id": landing_result.get("landing_id"),
            "copy_package": copy_package,
            "audiences": audiences,
            "audience_ids": audience_ids,
            "status": "draft",
            "next_steps": [
                "Revisiona il copy package",
                "Approva o modifica la landing page",
                "Seleziona il pubblico preferito",
                f"Attiva la campagna su Meta Ads Manager (budget: €{budget}/giorno)",
                "Collega pixel Meta al form della landing",
            ],
        }

    def _pick_angle(self, seller_segment: str) -> str:
        """Sceglie l'angolo creativo più adatto al segmento."""
        mapping = {
            "fast_seller": "velocita",
            "max_price": "svendita",
            "heir": "eredita",
            "separation": "velocita",
            "vacant_property": "costo_sfitto",
            "old_listing": "errore",
            "failed_sale": "cambio_agenzia",
            "renovation": "valutazione",
            "investor": "dati_zona",
            "dissatisfied": "cambio_agenzia",
        }
        return mapping.get(seller_segment, "valutazione")
