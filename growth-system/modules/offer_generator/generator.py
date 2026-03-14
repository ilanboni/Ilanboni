"""
Offer Generator
Genera offerte e lead magnet per proprietari venditori di Milano.
"""
import json
import anthropic
from config.settings import settings
from config.milan_zones import get_zone_info
from config.seller_segments import get_segment_info
from database.connection import get_db
from database.models import Offer, SellerSegment
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("offer_generator")
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

OFFER_TYPES = [
    "valutazione_gratuita",
    "report_prezzi_zona",
    "analisi_mercato",
    "consulenza_vendita",
    "piano_vendita_rapida",
    "checklist_errori",
    "guida_evitare_svendita",
    "report_comparativo",
]

OFFER_SYSTEM_PROMPT = """
Sei un esperto di marketing immobiliare che crea offerte irresistibili per proprietari che vogliono vendere casa a Milano.
Le offerte devono essere percepite come ad alto valore, specifiche, credibili e gratuite.
Evita offerte generiche. Ogni offerta deve essere associata a un quartiere o segmento specifico.
"""


class OfferGenerator:
    def __init__(self):
        self.client = client

    def generate_offers_for_campaign(
        self,
        quartiere: str,
        seller_segment: str,
        n_offers: int = 5,
    ) -> list[dict]:
        """Genera N offerte per una combinazione quartiere+segmento."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Genera {n_offers} offerte/lead magnet originali per proprietari venditori a Milano.

Quartiere: {quartiere} (tier: {zone_info.get('tier','medio')}, ~€{zone_info.get('avg_price_sqm',5000)}/mq)
Segmento: {segment_info.get('label', seller_segment)}
Problema: {segment_info.get('problem', '')}
Desiderio: {segment_info.get('desire', '')}

Tipi di offerta da considerare: {', '.join(OFFER_TYPES)}

Per ogni offerta fornisci JSON:
```json
{{
  "offers": [
    {{
      "type": "tipo_offerta",
      "title": "Titolo accattivante dell'offerta",
      "main_promise": "Promessa principale in una frase",
      "perceived_value": "es: Alto - risparmio di €5.000-20.000",
      "content_outline": [
        "Elemento 1 incluso",
        "Elemento 2 incluso",
        "Elemento 3 incluso"
      ],
      "cta_text": "Testo del bottone CTA",
      "landing_angle": "valutazione | svendita | velocita | eredita | ecc",
      "seller_segment": "{seller_segment}",
      "quartiere": "{quartiere}",
      "strategic_rationale": "Perché questa offerta funziona per questo segmento",
      "qualification_power": 0-10,
      "lead_quality_expected": "alta | media | bassa",
      "upsell_path": "Cosa vende dopo l'offerta"
    }}
  ]
}}
```

Crea offerte specifiche per {quartiere}: cita il quartiere nel titolo dove rilevante.
Le offerte più efficaci sono quelle con alto valore percepito e bassa barriera all'entrata.
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
            system=OFFER_SYSTEM_PROMPT,
        )
        result = self._extract_json(message.content[0].text).get("offers", [])
        log_audit("generate_offers", resource_type="offer", details={"quartiere": quartiere, "segment": seller_segment, "count": len(result)})
        return result

    def save_offer(self, offer_data: dict) -> str:
        """Save an offer to the database and return its ID."""
        offer = Offer(
            name=offer_data.get("title", ""),
            type=offer_data.get("type", ""),
            title=offer_data.get("title", ""),
            main_promise=offer_data.get("main_promise", ""),
            perceived_value=offer_data.get("perceived_value", ""),
            content_outline=offer_data.get("content_outline", []),
            cta_text=offer_data.get("cta_text", ""),
            seller_segment=offer_data.get("seller_segment"),
            quartiere=offer_data.get("quartiere"),
        )
        with get_db() as db:
            db.add(offer)
            db.flush()
            offer_id = offer.id
        logger.info("offer_saved", offer_id=offer_id, title=offer.title)
        return offer_id

    def generate_lead_magnet_content(self, offer_type: str, quartiere: str, seller_segment: str) -> dict:
        """Genera il contenuto effettivo del lead magnet (PDF/guida/report)."""
        zone_info = get_zone_info(quartiere)

        prompt = f"""
Genera il contenuto completo di un lead magnet per proprietari venditori a Milano.

Tipo: {offer_type}
Quartiere: {quartiere}
Prezzo medio zona: €{zone_info.get('avg_price_sqm', 5000)}/mq
Segmento: {seller_segment}

Genera un documento strutturato con:
1. Titolo definitivo
2. Introduzione (3-4 paragrafi persuasivi)
3. Sezioni principali (4-6 sezioni con contenuto reale)
4. Dati e insights locali (usa dati plausibili per {quartiere})
5. Checklist o action steps
6. CTA finale

Il contenuto deve essere:
- Specifico per {quartiere}, non generico Milano
- Credibile e professionale
- Con dati concreti (anche stimati, ma realistici)
- Orientato al venditore, non all'acquirente

Output JSON:
```json
{{
  "title": "...",
  "subtitle": "...",
  "intro": "...",
  "sections": [
    {{"title": "...", "content": "...", "data_points": ["dato1", "dato2"]}}
  ],
  "checklist": ["item1", "item2"],
  "cta": "...",
  "estimated_read_time": "X minuti"
}}
```
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=6000,
            messages=[{"role": "user", "content": prompt}],
            system=OFFER_SYSTEM_PROMPT,
        )
        return self._extract_json(message.content[0].text)

    def _extract_json(self, text: str) -> dict | list:
        import re
        patterns = [r"```json\s*([\s\S]*?)```", r"```\s*([\s\S]*?)```", r"(\{[\s\S]*\})", r"(\[[\s\S]*\])"]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    continue
        return {}
