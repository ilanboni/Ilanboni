"""
Ads Copy Generator
Genera copy per Meta Ads orientati ai proprietari venditori di Milano.
Usa Claude AI per la generazione.
"""
import json
from typing import Optional
import anthropic
from config.settings import settings
from config.milan_zones import get_zone_info
from config.seller_segments import get_segment_info
from database.connection import get_db
from database.models import Ad, Campaign, WinningPattern, SellerSegment, AdFormat
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("ads_copy_generator")
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


AD_COPY_SYSTEM_PROMPT = """
Sei un esperto copywriter specializzato in marketing immobiliare a Milano.
Scrivi copy per Meta Ads rivolti a proprietari che vogliono vendere casa.

Regole inderogabili:
- Rispetta le policy Meta Housing: nessuna discriminazione demografica
- Non usare claim falsi o non verificabili (es: "il miglior prezzo garantito" senza prove)
- Non usare urgency artificiale spinta (es: "OFFERTA SCADE STASERA" se non vera)
- Non menzionare caratteristiche protette (età, etnia, stato familiare come targeting)
- Scrivi in italiano naturale, non corporativo

Obiettivo primario: generare lead di proprietari che vogliono vendere casa a Milano.
"""


class AdsCopyGenerator:
    def __init__(self):
        self.client = client

    def generate_campaign_copy(
        self,
        quartiere: str,
        seller_segment: str,
        offer_name: str,
        creative_angle: str,
        pattern_examples: list[str] = None,
        winning_hooks: list[str] = None,
    ) -> dict:
        """
        Genera l'intero set di copy per una campagna.
        Returns: dict con hooks, primary_texts, headlines, scripts, concepts
        """
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = self._build_campaign_prompt(
            quartiere=quartiere,
            zone_info=zone_info,
            seller_segment=seller_segment,
            segment_info=segment_info,
            offer_name=offer_name,
            creative_angle=creative_angle,
            pattern_examples=pattern_examples or [],
            winning_hooks=winning_hooks or [],
        )

        logger.info("generating_campaign_copy", quartiere=quartiere, segment=seller_segment)

        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=8096,
            messages=[{"role": "user", "content": prompt}],
            system=AD_COPY_SYSTEM_PROMPT,
        )

        raw_output = message.content[0].text
        parsed = self._parse_campaign_output(raw_output)

        log_audit(
            "generate_campaign_copy",
            resource_type="campaign_copy",
            details={"quartiere": quartiere, "segment": seller_segment, "angle": creative_angle},
        )
        return parsed

    def generate_ad_variants(
        self,
        hook: str,
        quartiere: str,
        seller_segment: str,
        offer_name: str,
        n_variants: int = 5,
    ) -> list[dict]:
        """Genera N varianti di un singolo ad a partire da un hook."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Dato questo hook:
"{hook}"

Quartiere: {quartiere} ({zone_info.get('tier','medio')}, prezzo medio €{zone_info.get('avg_price_sqm', 5000)}/mq)
Segmento proprietario: {segment_info.get('label', seller_segment)}
Problema principale del segmento: {segment_info.get('problem', '')}
Offerta: {offer_name}

Genera {n_variants} varianti di ad complete. Per ogni variante fornisci:

```json
{{
  "variants": [
    {{
      "variant_id": "A",
      "hook": "...",
      "primary_text_short": "...",
      "primary_text_long": "...",
      "headline": "...",
      "description": "...",
      "cta_text": "...",
      "strategic_hypothesis": "...",
      "target_implicit": "...",
      "predicted_score": 0-100,
      "policy_notes": "..."
    }}
  ]
}}
```

Varia: tono, lunghezza, angolo emotivo vs razionale, urgency vs education.
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
            system=AD_COPY_SYSTEM_PROMPT,
        )
        return self._extract_json(message.content[0].text).get("variants", [])

    def score_ad(self, hook: str, primary_text: str, headline: str, seller_segment: str, quartiere: str) -> dict:
        """Score pre-lancio: 0-100. Rileva problemi prima di spendere budget."""
        prompt = f"""
Valuta questo ad Meta per proprietari venditori di casa a Milano.

HOOK: {hook}
TESTO: {primary_text}
HEADLINE: {headline}
SEGMENTO: {seller_segment}
QUARTIERE: {quartiere}

Analizza e restituisci JSON:
```json
{{
  "overall_score": 0-100,
  "hook_strength": 0-100,
  "promise_clarity": 0-100,
  "segment_alignment": 0-100,
  "policy_compliance": 0-100,
  "issues": ["lista problemi"],
  "suggestions": ["lista miglioramenti"],
  "predicted_ctr_range": "es: 1.5-2.5%",
  "recommend_launch": true/false
}}
```
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            system=AD_COPY_SYSTEM_PROMPT,
        )
        return self._extract_json(message.content[0].text)

    def generate_hooks_batch(self, quartiere: str, seller_segment: str, n: int = 10) -> list[str]:
        """Genera N hook per fermale lo scroll."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Genera {n} hook originali e ad alta probabilità di attenzione per Meta Ads.

Contesto:
- Quartiere: {quartiere} (zona {zone_info.get('macro', '')}, tier {zone_info.get('tier', 'medio')})
- Segmento proprietario: {segment_info.get('label', seller_segment)}
- Problema: {segment_info.get('problem', '')}
- Desiderio: {segment_info.get('desire', '')}

Tipologie da includere (varia il mix):
- Errore comune dei proprietari
- Dato sorprendente sul mercato di {quartiere}
- Domanda provocatoria
- Affermazione controintuitiva
- Perdita economica
- Urgenza implicita
- Confronto/sfida alle agenzie

Ogni hook max 150 caratteri. Nessun hook uguale agli altri.
Rispetta policy Meta Housing: no discriminazione, no claim falsi.

Output: lista JSON ["hook1", "hook2", ...]
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
            system=AD_COPY_SYSTEM_PROMPT,
        )
        return self._extract_json(message.content[0].text) or []

    def generate_video_scripts(self, quartiere: str, seller_segment: str, offer_name: str, n: int = 3) -> list[dict]:
        """Genera script video UGC e avatar."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Genera {n} script video per Meta/Instagram Reels. Target: proprietari che vogliono vendere casa.

Contesto:
- Quartiere: {quartiere}
- Segmento: {segment_info.get('label', seller_segment)}
- Offerta: {offer_name}

Struttura ogni script:
- HOOK (0-3 sec): frase che ferma lo scroll
- PROBLEMA (3-10 sec): identificazione problema del proprietario
- SOLUZIONE (10-25 sec): come l'agenzia risolve
- PROVA (25-35 sec): dato, testimonianza, risultato
- CTA (35-40 sec): azione da compiere

Per ogni script:
```json
{{
  "script_id": "S1",
  "format": "ugc | avatar | talking_head",
  "duration_sec": 40,
  "hook_text": "...",
  "hook_visual": "...",
  "body": "testo completo parlato",
  "captions_key_lines": ["riga 1", "riga 2"],
  "cta": "...",
  "visual_notes": "...",
  "tone": "..."
}}
```

Output JSON: {{"scripts": [...]}}
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
            system=AD_COPY_SYSTEM_PROMPT,
        )
        return self._extract_json(message.content[0].text).get("scripts", [])

    def generate_image_concepts(self, quartiere: str, seller_segment: str, n: int = 3) -> list[dict]:
        """Genera concept creativi per immagini statiche e caroselli."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Genera {n} concept creativi per immagini statiche Meta Ads.
Target: proprietari che vogliono vendere casa a {quartiere}.
Segmento: {segment_info.get('label', seller_segment)}

Per ogni concept:
```json
{{
  "concept_id": "I1",
  "format": "static | carousel",
  "visual_description": "descrizione dettagliata dell'immagine",
  "overlay_text": "testo sovrapposto all'immagine",
  "color_palette": "es: bianco, blu navy, oro",
  "mood": "es: professionale, urgente, rassicurante",
  "hook_visual": "elemento visivo che ferma lo scroll",
  "cta_visual": "bottone o elemento CTA visivo",
  "carousel_slides": null oppure ["slide1", "slide2", ...]
}}
```

Output JSON: {{"concepts": [...]}}
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=3000,
            messages=[{"role": "user", "content": prompt}],
            system=AD_COPY_SYSTEM_PROMPT,
        )
        return self._extract_json(message.content[0].text).get("concepts", [])

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    def _build_campaign_prompt(self, quartiere, zone_info, seller_segment, segment_info,
                                offer_name, creative_angle, pattern_examples, winning_hooks) -> str:
        patterns_section = ""
        if pattern_examples:
            patterns_section = f"\nPattern competitor efficaci (usa come ISPIRAZIONE, non copiare):\n" + "\n".join(f"- {p}" for p in pattern_examples)

        hooks_section = ""
        if winning_hooks:
            hooks_section = f"\nHook vincenti interni:\n" + "\n".join(f"- {h}" for h in winning_hooks)

        return f"""
Crea una campagna Meta Ads completa per proprietari venditori a Milano.

CONTESTO QUARTIERE: {quartiere}
- Macro-zona: {zone_info.get('macro', 'Milano')}
- Tier: {zone_info.get('tier', 'medio')}
- Prezzo medio: €{zone_info.get('avg_price_sqm', 5000)}/mq
- Profilo venditore: {zone_info.get('seller_profile', '')}
- Tono suggerito: {zone_info.get('tone', 'professionale')}

SEGMENTO PROPRIETARIO: {segment_info.get('label', seller_segment)}
- Problema: {segment_info.get('problem', '')}
- Desiderio: {segment_info.get('desire', '')}
- Barriera: {segment_info.get('barrier', '')}
- Promessa: {segment_info.get('promise', '')}
- Tono: {segment_info.get('tone', '')}
- CTA: {segment_info.get('cta', '')}

OFFERTA: {offer_name}
ANGOLO CREATIVO: {creative_angle}
{patterns_section}
{hooks_section}

Genera un pacchetto campagna completo in formato JSON:
```json
{{
  "campaign_overview": {{
    "strategic_hypothesis": "...",
    "target_description": "...",
    "creative_angle": "...",
    "primary_metric": "..."
  }},
  "hooks": ["hook1", "hook2", "hook3", "hook4", "hook5"],
  "headlines": ["h1", "h2", "h3", "h4", "h5"],
  "primary_texts_short": ["testo breve 1", "testo breve 2", "testo breve 3"],
  "primary_texts_long": ["testo lungo 1", "testo lungo 2"],
  "cta_options": ["CTA1", "CTA2", "CTA3"],
  "creative_angles": [
    {{"angle": "nome angolo", "description": "...", "copy_example": "..."}},
    {{"angle": "nome angolo", "description": "...", "copy_example": "..."}},
    {{"angle": "nome angolo", "description": "...", "copy_example": "..."}}
  ],
  "ads": [
    {{
      "ad_name": "...",
      "hook": "...",
      "primary_text": "...",
      "headline": "...",
      "description": "...",
      "cta": "...",
      "predicted_score": 0-100,
      "strategic_hypothesis": "...",
      "target_implicit": "...",
      "format": "single_image | carousel | video"
    }}
  ],
  "video_scripts": [
    {{
      "script_id": "S1",
      "hook_text": "...",
      "body": "...",
      "cta": "...",
      "duration_sec": 40
    }}
  ],
  "image_concepts": [
    {{
      "concept_id": "I1",
      "visual_description": "...",
      "overlay_text": "...",
      "mood": "..."
    }}
  ],
  "carousel_concept": {{
    "slides": ["slide 1", "slide 2", "slide 3", "slide 4"],
    "narrative": "..."
  }}
}}
```

Genera almeno 10 ads, 5 hooks, 5 headlines, 3 primary_texts_short, 2 primary_texts_long.
"""

    def _parse_campaign_output(self, raw: str) -> dict:
        data = self._extract_json(raw)
        if not data:
            logger.warning("campaign_copy_parse_failed", raw_len=len(raw))
            return {"raw": raw, "error": "parse_failed"}
        return data

    def _extract_json(self, text: str) -> dict | list:
        """Extract first JSON block from text."""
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
