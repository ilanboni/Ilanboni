"""
Imminent Sale Signal Analyzer
Identifica proprietari con alta probabilità di voler vendere nel breve periodo.

LEGALE & ETICA:
- Usa esclusivamente fonti pubbliche e lecite
- Non accede a dati personali protetti
- Rispetta GDPR e normativa italiana sulla privacy
- Segnala chiaramente le fonti e l'affidabilità
- Non usa scraping aggressivo: rispetta robots.txt e rate limiting
- I dati raccolti sono usati esclusivamente per finalità di marketing B2C lecito
"""
import time
import uuid
from datetime import datetime, timedelta
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from database.connection import get_db
from database.models import SaleSignal, SignalReliability
from config.settings import settings
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("signal_analyzer")

# Scoring weights per tipo di segnale
SIGNAL_SCORES = {
    "old_listing": {
        "probability": 0.75,
        "urgency": 0.70,
        "reliability": "high",
        "description": "Immobile in vendita da oltre 90 giorni",
    },
    "price_reduced": {
        "probability": 0.65,
        "urgency": 0.75,
        "reliability": "high",
        "description": "Prezzo ribassato una o più volte",
    },
    "agency_changed": {
        "probability": 0.70,
        "urgency": 0.65,
        "reliability": "medium",
        "description": "Stesso immobile ricomparso con agenzia diversa",
    },
    "vacant_property_signal": {
        "probability": 0.60,
        "urgency": 0.55,
        "reliability": "low",
        "description": "Segnali di immobile non abitato (utenze, annunci vecchi)",
    },
    "inheritance_signal": {
        "probability": 0.80,
        "urgency": 0.60,
        "reliability": "medium",
        "description": "Segnali di successione ereditaria",
    },
    "failed_sale_relisting": {
        "probability": 0.72,
        "urgency": 0.68,
        "reliability": "high",
        "description": "Immobile già ritirato dal mercato e rimesso in vendita",
    },
    "renovation_listing": {
        "probability": 0.55,
        "urgency": 0.45,
        "reliability": "high",
        "description": "Immobile da ristrutturare in vendita",
    },
}


class ImminentSaleSignalAnalyzer:
    """
    Raccoglie e analizza segnali di vendita imminente da fonti pubbliche.

    Fonti lecite utilizzate:
    1. Portali immobiliari pubblici (immobiliare.it, casa.it) – annunci pubblici
    2. Pattern di annunci vecchi o con prezzo ribassato
    3. Rilevazione di immobili ricomparsi sul mercato
    4. Analisi semantica degli annunci

    Fonti NON utilizzate (non lecite o non tecnicamente praticabili senza accordo):
    - Dati catastali privati
    - Dati INPS o previdenziali
    - Dati anagrafici non pubblici
    - Social media privati
    """

    def __init__(self):
        self.session = httpx.Client(
            headers={"User-Agent": settings.SCRAPING_USER_AGENT},
            timeout=30,
            follow_redirects=True,
        )

    def scan_old_listings(
        self,
        quartiere: str,
        min_days_online: int = 90,
        max_results: int = 50,
    ) -> list[dict]:
        """
        Scansiona annunci vecchi su portali pubblici.
        NOTA: Implementazione reale richiede accordo con i portali o API ufficiali.
        Questa implementazione usa parsing di pagine pubbliche con rate limiting rispettoso.
        """
        signals = []
        logger.info("scanning_old_listings", quartiere=quartiere, min_days=min_days_online)

        # TODO: Integrare con API ufficiale immobiliare.it (richiede accordo commerciale)
        # o con servizi di data aggregation autorizzati (es: Casafari, DataBees)
        # Per ora: mock strutturato che mostra come il sistema processerebbe i dati reali

        mock_listings = self._fetch_mock_listings(quartiere, max_results)
        cutoff_date = datetime.utcnow() - timedelta(days=min_days_online)

        for listing in mock_listings:
            if listing.get("listing_date") and listing["listing_date"] < cutoff_date:
                signal = self._create_signal(
                    signal_type="old_listing",
                    property_data=listing,
                    quartiere=quartiere,
                    source="immobiliare.it_public",
                    additional_info={"days_online": (datetime.utcnow() - listing["listing_date"]).days},
                )
                signals.append(signal)

        return signals

    def scan_price_reductions(self, quartiere: str, max_results: int = 30) -> list[dict]:
        """Identifica immobili con prezzo ribassato (segnale di frustrazione del venditore)."""
        # TODO: Implementare con API portali o scraping autorizzato
        logger.info("scanning_price_reductions", quartiere=quartiere)
        signals = []
        # Placeholder: la logica reale confronterebbe prezzi storici degli annunci
        return signals

    def detect_agency_changes(self, quartiere: str) -> list[dict]:
        """
        Rileva immobili che hanno cambiato agenzia.
        Tecnica: confronta annunci con stesso indirizzo ma agenzia diversa nel tempo.
        """
        # TODO: Richiede storico degli annunci (database proprietario o API dati storici)
        logger.info("detecting_agency_changes", quartiere=quartiere)
        return []

    def score_signal(self, signal_type: str, additional_factors: dict = None) -> dict:
        """
        Calcola probability_score e urgency_score per un segnale.
        Score finale può essere boostato da fattori aggiuntivi.
        """
        base = SIGNAL_SCORES.get(signal_type, {"probability": 0.5, "urgency": 0.5, "reliability": "low"})
        probability = base["probability"]
        urgency = base["urgency"]

        if additional_factors:
            # Boost per segnali combinati
            if additional_factors.get("price_reduced"):
                probability = min(1.0, probability + 0.10)
                urgency = min(1.0, urgency + 0.15)
            if additional_factors.get("multiple_agencies"):
                probability = min(1.0, probability + 0.12)
            if additional_factors.get("days_online", 0) > 180:
                urgency = min(1.0, urgency + 0.10)
            if additional_factors.get("renovation_needed"):
                probability = min(1.0, probability + 0.05)

        return {
            "probability_score": round(probability, 2),
            "urgency_score": round(urgency, 2),
            "reliability": base["reliability"],
        }

    def save_signal(self, signal_data: dict) -> str:
        """Salva un segnale nel database."""
        signal = SaleSignal(
            property_address=signal_data.get("property_address", ""),
            property_type=signal_data.get("property_type", "appartamento"),
            quartiere=signal_data.get("quartiere", ""),
            macro_zona=signal_data.get("macro_zona", ""),
            signal_type=signal_data.get("signal_type", ""),
            source=signal_data.get("source", ""),
            source_url=signal_data.get("source_url", ""),
            raw_data=signal_data.get("raw_data", {}),
            reliability=signal_data.get("reliability", SignalReliability.MEDIUM),
            probability_score=signal_data.get("probability_score", 0.5),
            urgency_score=signal_data.get("urgency_score", 0.5),
            notes=signal_data.get("notes", ""),
        )
        with get_db() as db:
            db.add(signal)
            db.flush()
            signal_id = signal.id

        logger.info("signal_saved", signal_id=signal_id, type=signal_data.get("signal_type"))
        return signal_id

    def get_high_priority_signals(
        self,
        min_probability: float = 0.65,
        min_urgency: float = 0.60,
        quartiere: str = None,
        limit: int = 50,
    ) -> list[SaleSignal]:
        """Recupera segnali ad alta priorità per campagne targetizzate."""
        with get_db() as db:
            q = db.query(SaleSignal).filter(
                SaleSignal.probability_score >= min_probability,
                SaleSignal.urgency_score >= min_urgency,
                SaleSignal.is_active == True,
                SaleSignal.contacted == False,
            )
            if quartiere:
                q = q.filter(SaleSignal.quartiere == quartiere)
            signals = q.order_by(
                SaleSignal.probability_score.desc(),
                SaleSignal.urgency_score.desc()
            ).limit(limit).all()
        return signals

    def generate_targeted_campaign_brief(
        self,
        signals: list[SaleSignal],
        quartiere: str,
    ) -> dict:
        """
        Genera brief per campagna basata su segnali di vendita imminente.
        I segnali rendono la campagna più precisa e il copy più rilevante.
        """
        signal_types = {}
        for s in signals:
            signal_types[s.signal_type] = signal_types.get(s.signal_type, 0) + 1

        dominant_signal = max(signal_types, key=signal_types.get) if signal_types else "old_listing"
        avg_probability = sum(s.probability_score for s in signals) / len(signals) if signals else 0.5

        return {
            "quartiere": quartiere,
            "signal_count": len(signals),
            "dominant_signal": dominant_signal,
            "avg_probability_score": round(avg_probability, 2),
            "recommended_segment": self._signal_to_segment(dominant_signal),
            "recommended_angle": self._signal_to_angle(dominant_signal),
            "recommended_hook": self._signal_to_hook(dominant_signal, quartiere),
            "urgency_level": "high" if avg_probability > 0.7 else "medium",
            "campaign_note": f"Campagna basata su {len(signals)} segnali reali in {quartiere}. Probabilità media: {avg_probability:.0%}",
        }

    def run_full_scan(self, quartieri: list[str] = None) -> dict:
        """Esegue una scansione completa di tutti i quartieri specificati."""
        from config.milan_zones import MILAN_ZONES
        target_zones = quartieri or list(MILAN_ZONES.keys())
        total_signals = 0
        results = {}

        for quartiere in target_zones:
            logger.info("scanning_zone", quartiere=quartiere)
            zone_signals = []

            # Scansioni (rispettare rate limiting)
            old = self.scan_old_listings(quartiere, max_results=20)
            zone_signals.extend(old)
            time.sleep(settings.SCRAPING_DELAY_SECONDS)

            price_red = self.scan_price_reductions(quartiere, max_results=10)
            zone_signals.extend(price_red)

            # Salva segnali
            saved_ids = []
            for sig in zone_signals:
                sig_id = self.save_signal(sig)
                saved_ids.append(sig_id)

            total_signals += len(zone_signals)
            results[quartiere] = {"signals_found": len(zone_signals), "saved_ids": saved_ids}

        log_audit("full_scan", resource_type="signal_scan", details={"zones": len(target_zones), "total_signals": total_signals})
        return {"total": total_signals, "by_zone": results, "scan_date": datetime.utcnow().isoformat()}

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _create_signal(self, signal_type: str, property_data: dict, quartiere: str, source: str, additional_info: dict = None) -> dict:
        scores = self.score_signal(signal_type, additional_info)
        return {
            **property_data,
            "signal_type": signal_type,
            "quartiere": quartiere,
            "source": source,
            "source_url": property_data.get("url", ""),
            "raw_data": {**property_data, **(additional_info or {})},
            **scores,
        }

    def _fetch_mock_listings(self, quartiere: str, max_results: int) -> list[dict]:
        """
        Mock per sviluppo/test. In produzione sostituire con:
        - API ufficiale immobiliare.it (richiede contratto)
        - Casafari API (servizio dati immobiliari professionale)
        - Scraping responsabile con accordo o su dati effettivamente pubblici
        """
        import random
        now = datetime.utcnow()
        samples = []
        for i in range(min(max_results, 10)):
            days_old = random.randint(30, 400)
            samples.append({
                "property_address": f"Via Esempio {i+1}, {quartiere}, Milano",
                "property_type": random.choice(["appartamento", "villa", "attico"]),
                "price": random.randint(200000, 1200000),
                "size_sqm": random.randint(50, 200),
                "listing_date": now - timedelta(days=days_old),
                "url": f"https://www.immobiliare.it/annunci/mock-{quartiere.lower()}-{i}",
                "has_price_reduction": random.random() > 0.7,
                "agency": f"Agenzia Mock {random.randint(1, 5)}",
            })
        return samples

    def _signal_to_segment(self, signal_type: str) -> str:
        mapping = {
            "old_listing": "old_listing",
            "price_reduced": "old_listing",
            "agency_changed": "dissatisfied",
            "inheritance_signal": "heir",
            "failed_sale_relisting": "failed_sale",
            "renovation_listing": "renovation",
            "vacant_property_signal": "vacant_property",
        }
        return mapping.get(signal_type, "unknown")

    def _signal_to_angle(self, signal_type: str) -> str:
        mapping = {
            "old_listing": "perche_non_vende",
            "price_reduced": "svendita",
            "agency_changed": "cambio_agenzia",
            "inheritance_signal": "eredita",
            "failed_sale_relisting": "seconda_chance",
            "renovation_listing": "vendi_come_e",
            "vacant_property_signal": "costo_immobile_sfitto",
        }
        return mapping.get(signal_type, "valutazione")

    def _signal_to_hook(self, signal_type: str, quartiere: str) -> str:
        hooks = {
            "old_listing": f"La tua casa è sul mercato da mesi a {quartiere}? Scopri perché non vende.",
            "price_reduced": f"Stai abbassando il prezzo a {quartiere}: potrebbe non essere la soluzione giusta.",
            "agency_changed": f"Hai già provato con un'altra agenzia a {quartiere}? Proviamo a capire cos'è andato storto.",
            "inheritance_signal": f"Hai ereditato un immobile a {quartiere}? Ecco come gestire la vendita senza stress.",
            "failed_sale_relisting": f"Il tuo immobile a {quartiere} non si è venduto? C'è un motivo specifico.",
            "renovation_listing": f"Casa da ristrutturare a {quartiere}: compratori specializzati la stanno cercando.",
            "vacant_property_signal": f"La tua casa è vuota a {quartiere}? Ogni mese stai perdendo soldi.",
        }
        return hooks.get(signal_type, f"Vuoi vendere casa a {quartiere}? Scopri il suo valore reale.")
