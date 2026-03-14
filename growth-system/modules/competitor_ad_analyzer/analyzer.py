"""
Competitor Ad Analyzer
Analizza ads di competitor dal Meta Ad Library e altri canali pubblici.
Estrae pattern vincenti senza copiare.
"""
import json
import re
import time
import anthropic
import httpx
from datetime import datetime
from database.connection import get_db
from database.models import CompetitorAd, WinningPattern, AdFormat, SellerSegment
from config.settings import settings
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("competitor_analyzer")
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

META_AD_LIBRARY_URL = "https://graph.facebook.com/v19.0/ads_archive"

REAL_ESTATE_KEYWORDS_IT = [
    "vendere casa", "vendi casa", "valutazione immobile", "agenzia immobiliare",
    "immobiliare Milano", "casa Milano", "appartamento Milano", "vendi appartamento",
    "prezzo immobile", "agente immobiliare", "mercato immobiliare Milano",
]

REAL_ESTATE_COMPETITORS_MILAN = [
    "Tecnocasa", "RE/MAX Italia", "Coldwell Banker", "Century 21",
    "Engel & Völkers", "Gabetti", "Castelli Immobiliare", "Dils",
]


class CompetitorAdAnalyzer:
    def __init__(self):
        self.client = client
        self.http = httpx.Client(timeout=30)

    def fetch_from_meta_ad_library(
        self,
        keywords: list[str] = None,
        limit: int = 50,
    ) -> list[dict]:
        """
        Scarica ads dal Meta Ad Library (categoria HOUSING).
        Richiede Meta Access Token con permessi ads_read.
        """
        if not settings.META_ACCESS_TOKEN:
            logger.warning("meta_token_missing", action="fetch_skipped")
            return self._mock_competitor_ads()

        keywords = keywords or REAL_ESTATE_KEYWORDS_IT[:3]
        results = []

        for keyword in keywords:
            params = {
                "access_token": settings.META_ACCESS_TOKEN,
                "ad_reached_countries": ["IT"],
                "ad_active_status": "ALL",
                "ad_type": "ALL",
                "search_terms": keyword,
                "ad_delivery_date_max": datetime.utcnow().strftime("%Y-%m-%d"),
                "limit": min(limit // len(keywords), 25),
                "fields": ",".join([
                    "id", "ad_creative_bodies", "ad_creative_link_captions",
                    "ad_creative_link_descriptions", "ad_creative_link_titles",
                    "page_name", "impressions", "spend", "delivery_by_region",
                    "ad_snapshot_url", "ad_delivery_start_time", "ad_delivery_stop_time",
                ]),
            }
            if settings.META_AD_LIBRARY_CATEGORY:
                params["ad_category"] = settings.META_AD_LIBRARY_CATEGORY

            try:
                resp = self.http.get(META_AD_LIBRARY_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
                results.extend(data.get("data", []))
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error("meta_library_fetch_error", keyword=keyword, error=str(e))

        logger.info("meta_library_fetched", total=len(results))
        return results

    def save_competitor_ads(self, raw_ads: list[dict]) -> list[str]:
        """Processa e salva ads competitor nel database."""
        saved_ids = []
        for raw in raw_ads:
            try:
                ad = self._parse_meta_ad(raw)
                with get_db() as db:
                    # Check se esiste già (per aggiornare last_seen)
                    existing = db.query(CompetitorAd).filter(
                        CompetitorAd.meta_ad_id == ad.get("meta_ad_id")
                    ).first()

                    if existing:
                        existing.last_seen_at = datetime.utcnow()
                        days = (datetime.utcnow() - existing.first_seen_at).days
                        existing.active_days = days
                        if days > 14:
                            existing.is_probably_winner = True
                        saved_ids.append(existing.id)
                    else:
                        new_ad = CompetitorAd(**ad)
                        db.add(new_ad)
                        db.flush()
                        saved_ids.append(new_ad.id)
            except Exception as e:
                logger.error("save_competitor_ad_error", error=str(e))

        log_audit("save_competitor_ads", resource_type="competitor_ads", details={"count": len(saved_ids)})
        return saved_ids

    def identify_winners(self, min_active_days: int = 14) -> list[CompetitorAd]:
        """Classifica ads probabilmente vincenti (attivi da molto, più varianti)."""
        with get_db() as db:
            winners = db.query(CompetitorAd).filter(
                CompetitorAd.active_days >= min_active_days
            ).order_by(CompetitorAd.active_days.desc()).all()

            for w in winners:
                if not w.is_probably_winner:
                    w.is_probably_winner = True
                    winner_signals = []
                    if w.active_days >= 30:
                        winner_signals.append(f"Attivo da {w.active_days} giorni")
                    if w.variant_count > 2:
                        winner_signals.append(f"{w.variant_count} varianti trovate")
                    w.winner_signals = winner_signals

        return winners

    def extract_patterns(self, competitor_ads: list[CompetitorAd] = None) -> list[dict]:
        """
        Estrae pattern vincenti dagli ads competitor.
        Usa Claude per analisi semantica avanzata.
        """
        with get_db() as db:
            if competitor_ads is None:
                ads = db.query(CompetitorAd).filter(
                    CompetitorAd.is_probably_winner == True
                ).order_by(CompetitorAd.active_days.desc()).limit(30).all()
            else:
                ads = competitor_ads

            if not ads:
                logger.info("no_winner_ads_for_pattern_extraction")
                return []

            ads_text = "\n\n".join([
                f"AD {i+1} (attivo {a.active_days} giorni, agenzia: {a.competitor_name}):\n"
                f"Hook: {a.hook or 'N/A'}\n"
                f"Copy: {a.copy_text or 'N/A'}\n"
                f"Headline: {a.headline or 'N/A'}\n"
                f"CTA: {a.cta or 'N/A'}\n"
                f"Promessa: {a.main_promise or 'N/A'}"
                for i, a in enumerate(ads[:20])
            ])

        prompt = f"""
Analizza questi {len(ads)} ads immobiliari probabilmente vincenti di competitor a Milano.

{ads_text}

Identifica pattern ricorrenti ed efficaci. NON copiare: estrai la struttura, non le parole.

Output JSON:
```json
{{
  "hook_patterns": [
    {{"pattern_name": "...", "description": "...", "frequency": N, "example": "...", "effectiveness": "alta|media"}}
  ],
  "promise_patterns": [
    {{"pattern_name": "...", "description": "...", "frequency": N, "example": "..."}}
  ],
  "narrative_structures": [
    {{"name": "...", "structure": "Problema → ... → Soluzione → CTA", "frequency": N}}
  ],
  "cta_patterns": [
    {{"cta_type": "...", "examples": ["..."], "conversion_hypothesis": "..."}}
  ],
  "offer_patterns": [
    {{"offer_type": "...", "frequency": N, "perceived_value": "alta|media"}}
  ],
  "language_patterns": {{
    "dominant_tone": "...",
    "key_words": ["..."],
    "avoided_words": ["..."],
    "sentence_structure": "..."
  }},
  "segment_patterns": {{
    "fast_seller": "pattern specifico per venditori urgenti",
    "max_price": "pattern per chi vuole massimizzare",
    "vacant_property": "pattern per immobili sfitti"
  }},
  "creative_insights": "3-4 insight chiave su cosa rende questi ads efficaci"
}}
```
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        patterns = self._extract_json(message.content[0].text)

        # Salva pattern nel DB
        self._save_patterns(patterns)
        log_audit("extract_patterns", resource_type="winning_pattern", details={"patterns_found": len(patterns)})
        return patterns

    def generate_inspired_copy(
        self,
        pattern_id: str,
        quartiere: str,
        seller_segment: str,
        offer_name: str,
    ) -> dict:
        """
        Genera copy originale ISPIRATO ai pattern, NON copiato.
        Produce: 5 copy ads, 3 hook alternativi, 2 script video,
                 2 concept immagine, 1 concept carosello, 1 landing hypothesis.
        """
        with get_db() as db:
            pattern = db.query(WinningPattern).filter(WinningPattern.id == pattern_id).first()
            if not pattern:
                return {}
            pattern_desc = f"{pattern.name}: {pattern.description}\nEsempio: {pattern.example}"

        prompt = f"""
Sei un copywriter creativo. Hai analizzato questo pattern efficace usato dai competitor:

PATTERN: {pattern_desc}

Il tuo compito: crea output ORIGINALI e MIGLIORI ispirati a questo pattern.
NON copiare parole o frasi. Usa la struttura come ispirazione per qualcosa di più efficace.

CONTESTO:
- Quartiere: {quartiere}
- Segmento: {seller_segment}
- Offerta: {offer_name}

Genera:
```json
{{
  "copy_ads": [
    {{"copy": "...", "hook": "...", "angle": "...", "predicted_score": 0-100}}
  ],
  "alternative_hooks": ["hook1", "hook2", "hook3"],
  "video_scripts": [
    {{"title": "...", "hook": "...", "body": "...", "cta": "...", "duration_sec": 30}}
  ],
  "image_concepts": [
    {{"description": "...", "text_overlay": "...", "mood": "..."}}
  ],
  "carousel_concept": {{
    "theme": "...",
    "slides": ["slide1", "slide2", "slide3", "slide4"]
  }},
  "landing_hypothesis": "Come dovrebbe essere strutturata la landing coerente con questi ads"
}}
```

Genera 5 copy_ads, 3 alternative_hooks, 2 video_scripts, 2 image_concepts.
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=5000,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._extract_json(message.content[0].text)

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _parse_meta_ad(self, raw: dict) -> dict:
        bodies = raw.get("ad_creative_bodies", [])
        titles = raw.get("ad_creative_link_titles", [])
        copy_text = bodies[0] if bodies else ""
        headline = titles[0] if titles else ""

        return {
            "meta_ad_id": raw.get("id", ""),
            "competitor_name": raw.get("page_name", ""),
            "advertiser_page": raw.get("page_name", ""),
            "copy_text": copy_text,
            "headline": headline,
            "cta": raw.get("ad_creative_link_captions", [""])[0] if raw.get("ad_creative_link_captions") else "",
            "main_promise": self._extract_promise(copy_text, headline),
            "hook": copy_text[:150] if copy_text else "",
            "first_seen_at": datetime.utcnow(),
            "last_seen_at": datetime.utcnow(),
            "active_days": 0,
        }

    def _extract_promise(self, copy_text: str, headline: str) -> str:
        text = f"{headline} {copy_text}"
        for phrase in ["gratuit", "scopri", "valut", "vend", "prezzo", "valore"]:
            if phrase in text.lower():
                start = text.lower().find(phrase)
                return text[max(0, start-10):start+80].strip()
        return (headline or copy_text)[:100]

    def _save_patterns(self, patterns: dict):
        if not patterns:
            return
        for pattern_type, pattern_list in patterns.items():
            if not isinstance(pattern_list, list):
                continue
            for p in pattern_list:
                if not isinstance(p, dict):
                    continue
                wp = WinningPattern(
                    pattern_type=pattern_type,
                    name=p.get("pattern_name", p.get("name", "Pattern")),
                    description=p.get("description", ""),
                    example=p.get("example", ""),
                    frequency_count=p.get("frequency", 1),
                    is_internal=False,
                )
                with get_db() as db:
                    db.add(wp)

    def _mock_competitor_ads(self) -> list[dict]:
        """Mock ads per testing senza credenziali Meta."""
        return [
            {
                "id": "mock_001",
                "page_name": "Tecnocasa Milano",
                "ad_creative_link_titles": ["Quanto vale la tua casa a Milano?"],
                "ad_creative_bodies": ["Scopri il valore reale del tuo immobile con una valutazione gratuita. I nostri esperti ti contattano entro 24 ore."],
            },
            {
                "id": "mock_002",
                "page_name": "RE/MAX Milano Centro",
                "ad_creative_link_titles": ["Vendi casa più velocemente"],
                "ad_creative_bodies": ["Hai una casa da vendere a Milano? Il nostro network di acquirenti qualificati è pronto. Contattaci oggi."],
            },
        ]

    def _extract_json(self, text: str) -> dict:
        patterns = [r"```json\s*([\s\S]*?)```", r"```\s*([\s\S]*?)```", r"(\{[\s\S]*\})"]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    continue
        return {}
