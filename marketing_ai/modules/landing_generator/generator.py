"""
Generatore di landing pages HTML — deploy automatico su Replit.
"""
import logging
from pathlib import Path
from typing import Optional
from jinja2 import Environment, FileSystemLoader
import httpx

from marketing_ai.core.base_module import BaseModule
from marketing_ai.modules.landing_generator.schemas import LandingRequest, LandingResult

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "templates"


class LandingGenerator(BaseModule):
    """
    Genera landing pages HTML ottimizzate per conversione.
    - Personalizzata per zona, offerta e audience
    - Form lead integrato con webhook al lead_manager
    - Deploy automatico su Replit
    - Pixel Meta preconfigurato
    Pubblica evento: marketing.landing.deployed
    """

    def __init__(self, db, event_bus, settings):
        super().__init__(db, event_bus, settings)
        self.jinja = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
        self._http = httpx.AsyncClient(timeout=30.0)

    async def generate_and_deploy(self, request: "LandingRequest") -> "LandingResult":
        self.log_execution("generate_landing", {
            "offer_type": request.offer_type,
            "zona": request.zona,
        })

        # 1. Scegli template in base all'offerta
        template_name = self._pick_template(request.offer_type)
        template = self.jinja.get_template(template_name)

        # 2. Render HTML
        html = template.render(
            agency_name=self.settings.AGENCY_NAME,
            agency_phone=self.settings.AGENCY_PHONE,
            zona=request.zona,
            offer_type=request.offer_type,
            headline=request.headline,
            subheadline=request.subheadline,
            benefits=request.benefits,
            social_proof=request.social_proof,
            meta_pixel_id=self.settings.META_PIXEL_ID,
            webhook_url=request.webhook_url,
            utm_params=request.utm_params,
            primary_color=request.primary_color or "#1a3c5e",
        )

        # 3. Deploy su Replit (o salva localmente in dev)
        landing_url = await self._deploy_to_replit(html, request.slug)

        # 4. Persisti nel DB
        landing_id = await self._persist_landing(request, landing_url)

        result = LandingResult(
            landing_id=landing_id,
            url=landing_url,
            slug=request.slug,
            offer_type=request.offer_type,
            zona=request.zona,
        )

        self.emit("marketing.landing.deployed", {
            "landing_id": landing_id,
            "url": landing_url,
            "offer_type": request.offer_type,
            "zona": request.zona,
        })

        return result

    def _pick_template(self, offer_type: str) -> str:
        mapping = {
            "valutazione_gratuita": "valutazione.html",
            "report_zona": "report_zona.html",
            "stima_veloce": "valutazione.html",
            "consulenza_vendita": "valutazione.html",
            "guida_vendita": "report_zona.html",
            "confronto_prezzi": "report_zona.html",
        }
        return mapping.get(offer_type, "valutazione.html")

    async def _deploy_to_replit(self, html: str, slug: str) -> str:
        """Deploya l'HTML su Replit e ritorna URL pubblico."""
        if not self.settings.REPLIT_API_TOKEN:
            # In dev: salva localmente
            out_path = Path(f"/tmp/landings/{slug}.html")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(html)
            return f"http://localhost:8080/landings/{slug}"

        resp = await self._http.post(
            f"{self.settings.REPLIT_BASE_URL}/repls",
            headers={"Authorization": f"Bearer {self.settings.REPLIT_API_TOKEN}"},
            json={
                "title": f"landing-{slug}",
                "language": "html",
                "files": {"index.html": html},
                "isPublic": True,
            }
        )
        resp.raise_for_status()
        data = resp.json()
        return data["url"]

    async def _persist_landing(self, request: "LandingRequest", url: str) -> str:
        async with self.db.session() as session:
            result = await session.execute(
                """
                INSERT INTO landing_pages
                    (slug, offer_type, zona, audience_type, url, headline, is_active)
                VALUES
                    (:slug, :offer_type, :zona, :audience_type, :url, :headline, true)
                RETURNING id
                """,
                {
                    "slug": request.slug,
                    "offer_type": request.offer_type,
                    "zona": request.zona,
                    "audience_type": request.audience_type,
                    "url": url,
                    "headline": request.headline,
                }
            )
            return str(result.scalar())
