"""
Creative Brief Generator
Genera brief creativi strutturati per designer, videomaker e copywriter.
"""
import json
import anthropic
from config.settings import settings
from config.milan_zones import get_zone_info
from config.seller_segments import get_segment_info
from utils.logger import get_logger

logger = get_logger("creative_brief_generator")
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


class CreativeBriefGenerator:
    def __init__(self):
        self.client = client

    def generate_brief(
        self,
        quartiere: str,
        seller_segment: str,
        offer_name: str,
        creative_angle: str,
        format_type: str = "all",  # all | image | video | carousel
    ) -> dict:
        """Genera un brief creativo completo."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Crea un brief creativo completo per una campagna Meta Ads immobiliare.

CONTESTO:
- Quartiere: {quartiere} | Tier: {zone_info.get('tier', 'medio')} | Prezzo: €{zone_info.get('avg_price_sqm', 5000)}/mq
- Segmento: {segment_info.get('label', seller_segment)}
- Offerta: {offer_name}
- Angolo creativo: {creative_angle}
- Tono: {segment_info.get('tone', 'professionale')}
- Problema: {segment_info.get('problem', '')}
- Promessa: {segment_info.get('promise', '')}

Genera brief JSON:
```json
{{
  "brief_overview": {{
    "objective": "...",
    "target_audience": "...",
    "key_message": "...",
    "tone_of_voice": "...",
    "do": ["cosa fare"],
    "dont": ["cosa evitare"]
  }},
  "image_briefs": [
    {{
      "id": "IMG-01",
      "concept": "...",
      "visual_description": "...",
      "text_overlay": "...",
      "color_palette": "...",
      "mood": "...",
      "reference_style": "...",
      "production_notes": "...",
      "format": "1080x1080 | 1080x1920 | 1200x628"
    }}
  ],
  "video_briefs": [
    {{
      "id": "VID-01",
      "format": "reels | story | feed",
      "duration": "15s | 30s | 60s",
      "hook_visual": "cosa si vede nei primi 3 secondi",
      "hook_audio": "cosa si sente/legge nei primi 3 secondi",
      "storyboard": [
        {{"sec": "0-3", "visual": "...", "audio": "...", "text": "..."}},
        {{"sec": "3-10", "visual": "...", "audio": "...", "text": "..."}},
        {{"sec": "10-25", "visual": "...", "audio": "...", "text": "..."}},
        {{"sec": "25-35", "visual": "...", "audio": "...", "text": "..."}},
        {{"sec": "35-40", "visual": "...", "audio": "...", "text": "..."}}
      ],
      "cta_visual": "...",
      "production_notes": "...",
      "talent_notes": "ugc creator | voiceover | avatar"
    }}
  ],
  "carousel_brief": {{
    "id": "CAR-01",
    "narrative_arc": "...",
    "slides": [
      {{"slide": 1, "headline": "...", "visual": "...", "body": "..."}},
      {{"slide": 2, "headline": "...", "visual": "...", "body": "..."}},
      {{"slide": 3, "headline": "...", "visual": "...", "body": "..."}},
      {{"slide": 4, "headline": "...", "visual": "...", "body": "..."}},
      {{"slide": 5, "headline": "...", "visual": "...", "body": "..."}}
    ],
    "final_cta_slide": "..."
  }},
  "avatar_video_briefs": [
    {{
      "id": "AVT-01",
      "avatar_description": "...",
      "script": "...",
      "background": "...",
      "cta": "..."
    }}
  ]
}}
```
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=8096,
            messages=[{"role": "user", "content": prompt}],
        )
        result = self._extract_json(message.content[0].text)
        logger.info("brief_generated", quartiere=quartiere, segment=seller_segment, angle=creative_angle)
        return result

    def generate_audience_language_analysis(self, quartiere: str, seller_segment: str) -> dict:
        """Analizza il linguaggio e le leve psicologiche per quartiere/segmento."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Analizza il linguaggio e le leve psicologiche più efficaci per raggiungere proprietari venditori a {quartiere}.

Contesto:
- Quartiere: {quartiere} | Tier: {zone_info.get('tier', 'medio')}
- Profilo venditore: {zone_info.get('seller_profile', '')}
- Segmento: {segment_info.get('label', seller_segment)}
- Tono suggerito: {zone_info.get('tone', 'professionale')}

Analizza e fornisci:
```json
{{
  "linguistic_patterns": {{
    "preferred_vocabulary": ["parola1", "parola2"],
    "avoided_vocabulary": ["parola da evitare"],
    "sentence_length": "corta | media | lunga",
    "register": "formale | semi-formale | informale",
    "local_references": ["riferimento locale 1"]
  }},
  "psychological_levers": [
    {{"lever": "nome leva", "description": "...", "example_copy": "..."}}
  ],
  "dominant_fears": ["paura 1", "paura 2"],
  "dominant_desires": ["desiderio 1", "desiderio 2"],
  "trust_builders": ["elemento di fiducia 1"],
  "effective_promises": ["promessa 1", "promessa 2"],
  "ineffective_clichés": ["cliché da evitare"],
  "premium_vs_standard_differences": "Come cambia il tono tra zone premium e standard"
}}
```
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=3000,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._extract_json(message.content[0].text)

    def _extract_json(self, text: str) -> dict:
        import re
        patterns = [r"```json\s*([\s\S]*?)```", r"```\s*([\s\S]*?)```", r"(\{[\s\S]*\})"]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    continue
        return {}
