"""
Landing Page Generator
Genera landing page HTML complete, coerenti con l'ad, e le deploya su Replit.
"""
import json
import re
import uuid
import anthropic
import httpx
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from config.settings import settings
from config.milan_zones import get_zone_info
from config.seller_segments import get_segment_info
from database.connection import get_db
from database.models import LandingPage, LandingVariant, SellerSegment
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("landing_generator")
client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates" / "landing"


class LandingGenerator:
    def __init__(self):
        self.client = client
        self.jinja = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=select_autoescape(["html"]),
        )

    def generate_landing_content(
        self,
        quartiere: str,
        seller_segment: str,
        offer_name: str,
        creative_angle: str,  # valutazione | svendita | velocita | eredita
        ad_hook: str = "",
        ad_promise: str = "",
    ) -> dict:
        """Genera tutti i contenuti per una landing page con Claude AI."""
        zone_info = get_zone_info(quartiere)
        segment_info = get_segment_info(seller_segment)

        prompt = f"""
Sei un conversion rate optimizer esperto nel settore immobiliare italiano.
Crea il contenuto completo di una landing page per proprietari venditori a Milano.

CONTESTO AD (la landing deve essere coerente):
- Hook dell'ad: "{ad_hook}"
- Promessa dell'ad: "{ad_promise}"

LANDING PARAMETERS:
- Quartiere: {quartiere} | Tier: {zone_info.get('tier','medio')} | Prezzo: €{zone_info.get('avg_price_sqm',5000)}/mq
- Segmento proprietario: {segment_info.get('label', seller_segment)}
- Problema: {segment_info.get('problem', '')}
- Desiderio: {segment_info.get('desire', '')}
- Barriera: {segment_info.get('barrier', '')}
- Offerta: {offer_name}
- Angolo: {creative_angle}

Genera JSON completo per la landing:
```json
{{
  "meta": {{
    "page_title": "...",
    "meta_description": "...",
    "og_title": "...",
    "slug": "vendi-casa-{quartiere.lower().replace(' ', '-')}-..."
  }},
  "hero": {{
    "headline": "Headline principale (max 12 parole, deve rispecchiare l'ad)",
    "subheadline": "Sottotitolo con la promessa (max 25 parole)",
    "hero_cta": "Testo bottone CTA principale",
    "hero_supporting_text": "Testo sotto al bottone (rassicurazione)"
  }},
  "problem_section": {{
    "title": "Titolo sezione problema",
    "intro": "Paragrafo introduttivo sul problema",
    "pain_points": [
      {{"icon": "emoji", "title": "...", "description": "..."}}
    ]
  }},
  "solution_section": {{
    "title": "Titolo sezione soluzione",
    "description": "Come l'agenzia risolve il problema",
    "steps": [
      {{"step": 1, "title": "...", "description": "..."}}
    ]
  }},
  "market_section": {{
    "title": "Il mercato di {quartiere} oggi",
    "intro": "...",
    "data_points": [
      {{"label": "Prezzo medio/mq", "value": "€{zone_info.get('avg_price_sqm',5000)}", "note": "..."}},
      {{"label": "Immobili venduti (stima)", "value": "...", "note": "..."}},
      {{"label": "Tempo medio di vendita", "value": "... giorni", "note": "..."}}
    ],
    "insight": "Insight chiave sul mercato locale"
  }},
  "offer_section": {{
    "title": "Cosa ottieni gratuitamente",
    "offer_name": "{offer_name}",
    "items": ["Item 1", "Item 2", "Item 3"],
    "value_statement": "Questo servizio vale normalmente €X, oggi è gratuito perché..."
  }},
  "social_proof": {{
    "title": "Cosa dicono i proprietari che hanno venduto con noi",
    "testimonials": [
      {{"name": "Mario R.", "location": "{quartiere}", "text": "...", "result": "Venduto in X giorni a €Y"}}
    ],
    "stats": [
      {{"label": "Proprietari aiutati", "value": "200+"}},
      {{"label": "Giorni medi per vendere", "value": "45"}},
      {{"label": "% al prezzo richiesto", "value": "94%"}}
    ]
  }},
  "downsell_section": {{
    "title": "Cosa succede se vendi senza supporto professionale",
    "risks": [
      "Rischio 1: vendere sotto prezzo di mercato",
      "Rischio 2: perdersi in burocrazia e trattative",
      "Rischio 3: ..."
    ]
  }},
  "faq": [
    {{"question": "...", "answer": "..."}},
    {{"question": "...", "answer": "..."}},
    {{"question": "...", "answer": "..."}},
    {{"question": "...", "answer": "..."}},
    {{"question": "...", "answer": "..."}}
  ],
  "form": {{
    "title": "Richiedi la tua {offer_name} gratuita",
    "subtitle": "Risponderemo entro 24 ore",
    "fields": [
      {{"name": "name", "label": "Nome e Cognome", "type": "text", "required": true}},
      {{"name": "phone", "label": "Numero di telefono", "type": "tel", "required": true}},
      {{"name": "email", "label": "Email", "type": "email", "required": true}},
      {{"name": "address", "label": "Indirizzo immobile (opzionale)", "type": "text", "required": false}},
      {{"name": "message", "label": "Note aggiuntive (opzionale)", "type": "textarea", "required": false}}
    ],
    "submit_text": "...",
    "privacy_text": "I tuoi dati sono al sicuro. Non condivideremo mai le tue informazioni.",
    "thank_you_message": "Grazie! Ti contatteremo entro 24 ore."
  }},
  "trust_elements": [
    {{"type": "badge", "text": "Agenzia autorizzata"}},
    {{"type": "stat", "text": "Operativi a Milano dal 2010"}},
    {{"type": "guarantee", "text": "Valutazione gratuita senza impegno"}}
  ],
  "footer_cta": {{
    "headline": "...",
    "cta": "..."
  }}
}}
```
"""
        message = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=8096,
            messages=[{"role": "user", "content": prompt}],
        )
        content = self._extract_json(message.content[0].text)
        logger.info("landing_content_generated", quartiere=quartiere, angle=creative_angle)
        return content

    def build_html(self, content: dict, variant_label: str = "A") -> str:
        """Renderizza il contenuto in HTML usando il template Jinja2."""
        try:
            template = self.jinja.get_template("landing_base.html")
            html = template.render(
                page=content,
                variant=variant_label,
                replit_url=settings.REPLIT_BASE_URL,
            )
            return html
        except Exception as e:
            logger.error("template_render_failed", error=str(e))
            return self._fallback_html(content)

    def save_landing_to_db(
        self,
        content: dict,
        quartiere: str,
        seller_segment: str,
        offer_id: str,
        creative_angle: str,
    ) -> str:
        """Salva la landing page nel database."""
        slug = content.get("meta", {}).get("slug", f"landing-{uuid.uuid4().hex[:8]}")
        landing = LandingPage(
            name=content.get("hero", {}).get("headline", "Landing"),
            slug=slug,
            quartiere=quartiere,
            seller_segment=seller_segment,
            offer_id=offer_id,
            creative_angle=creative_angle,
            headline=content.get("hero", {}).get("headline"),
            subheadline=content.get("hero", {}).get("subheadline"),
            hero_promise=content.get("offer_section", {}).get("value_statement"),
            problem_section=json.dumps(content.get("problem_section", {})),
            solution_section=json.dumps(content.get("solution_section", {})),
            social_proof=content.get("social_proof"),
            faq=content.get("faq"),
            cta_text=content.get("hero", {}).get("hero_cta"),
            form_fields=content.get("form", {}).get("fields"),
        )
        with get_db() as db:
            db.add(landing)
            db.flush()
            landing_id = landing.id
        log_audit("create_landing", "landing_page", landing_id, slug)
        return landing_id

    def deploy_to_replit(self, html_content: str, slug: str) -> str:
        """
        Deploy landing page to Replit.
        TODO: Implementare con le API Replit reali.
        Replit non ha ancora API pubbliche per deploy programmatico di file.
        Opzioni: 1) Replit Deployments API (beta), 2) GitHub Actions → Replit deploy
        """
        if not settings.replit_configured:
            logger.warning("replit_not_configured", action="deploy_skipped")
            return f"{settings.REPLIT_BASE_URL}/{slug}"

        # TODO: Integrare con Replit Deployments API quando disponibile
        # Attualmente: salva su filesystem locale, poi sincronizza manualmente o via git
        output_path = TEMPLATES_DIR.parent.parent / "deployed_landings" / f"{slug}.html"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html_content, encoding="utf-8")
        logger.info("landing_saved_locally", path=str(output_path))

        deployed_url = f"{settings.REPLIT_BASE_URL}/{slug}"
        log_audit("deploy_landing", "landing_page", slug, details={"url": deployed_url})
        return deployed_url

    def create_full_landing(
        self,
        quartiere: str,
        seller_segment: str,
        offer_id: str,
        offer_name: str,
        creative_angle: str,
        ad_hook: str = "",
        ad_promise: str = "",
        deploy: bool = True,
    ) -> dict:
        """Pipeline completa: genera → salva → deploya → ritorna info."""
        content = self.generate_landing_content(
            quartiere=quartiere,
            seller_segment=seller_segment,
            offer_name=offer_name,
            creative_angle=creative_angle,
            ad_hook=ad_hook,
            ad_promise=ad_promise,
        )
        landing_id = self.save_landing_to_db(content, quartiere, seller_segment, offer_id, creative_angle)
        html = self.build_html(content)
        slug = content.get("meta", {}).get("slug", f"lp-{landing_id[:8]}")
        url = self.deploy_to_replit(html, slug) if deploy else f"{settings.REPLIT_BASE_URL}/{slug}"

        with get_db() as db:
            lp = db.query(LandingPage).filter(LandingPage.id == landing_id).first()
            if lp:
                lp.replit_url = url

        return {"landing_id": landing_id, "url": url, "slug": slug, "content": content}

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

    def _fallback_html(self, content: dict) -> str:
        hero = content.get("hero", {})
        return f"""<!DOCTYPE html>
<html lang="it">
<head><meta charset="UTF-8"><title>{hero.get('headline','Vendi Casa a Milano')}</title></head>
<body>
<h1>{hero.get('headline','')}</h1>
<p>{hero.get('subheadline','')}</p>
<a href="#form">{hero.get('hero_cta','Contattaci')}</a>
</body>
</html>"""
