"""
Analizza ads dei competitor immobiliari via Meta Ad Library.
Estrae insight: messaggi chiave, offerte, angoli creativi, budget stimato.
"""
import logging
from typing import List, Optional
from pydantic import BaseModel

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.api_clients.claude_client import ClaudeClient
from marketing_ai.core.api_clients.meta_ads_client import MetaAdsClient
from marketing_ai.modules.competitor_ad_analyzer.schemas import (
    CompetitorAd, CompetitorInsights, CompetitorAnalysisReport
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sei un esperto analista di marketing immobiliare.
Analizza gli annunci dei competitor immobiliari a Milano e identifica:
1. Messaggi chiave e angoli psicologici usati
2. Offerte e lead magnet (valutazioni gratuite, report, ecc.)
3. Call-to-action principali
4. Punti di debolezza (cosa manca, cosa è inefficace)
5. Opportunità di differenziazione per il nostro cliente
Sii diretto e specifico. Niente generalità.
"""

ANALYSIS_PROMPT = """Analizza questi {n_ads} annunci di competitor immobiliari a Milano.

ANNUNCI:
{ads_text}

Identifica:
- I 3 messaggi più usati dai competitor
- Le offerte/lead magnet prevalenti
- I gap: cosa NON stanno comunicando che potrebbe essere un vantaggio competitivo
- Raccomandazioni concrete per differenziarsi
- Tone of voice dominante nel mercato
"""


class CompetitorAnalysisOutput(BaseModel):
    top_messages: List[str]
    top_offers: List[str]
    market_tone: str
    gaps: List[str]
    differentiation_opportunities: List[str]
    recommendations: List[str]
    market_saturation_level: str   # bassa / media / alta


class CompetitorAdAnalyzer(BaseModule):
    """
    Scarica annunci competitor da Meta Ad Library.
    Analizza con Claude per estrarre intelligence competitiva.
    Pubblica evento: marketing.competitor.insights_ready
    """

    def __init__(self, db, event_bus, settings, meta_client: MetaAdsClient):
        super().__init__(db, event_bus, settings)
        self.meta = meta_client
        self.claude = ClaudeClient(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.CLAUDE_MODEL,
        )

    async def run_analysis(self, keywords: Optional[List[str]] = None) -> CompetitorAnalysisReport:
        from marketing_ai.config.constants import COMPETITOR_KEYWORDS
        search_keywords = keywords or COMPETITOR_KEYWORDS

        self.log_execution("competitor_analysis", {"keywords": search_keywords})

        # 1. Scarica annunci da Meta Ad Library per ogni keyword
        all_ads: List[CompetitorAd] = []
        for kw in search_keywords:
            raw_ads = await self.meta.search_ad_library(search_terms=kw, country="IT", limit=30)
            for raw in raw_ads:
                ad = self._parse_raw_ad(raw)
                if ad and ad.page_name not in [self.settings.AGENCY_NAME]:  # escludiamo noi stessi
                    all_ads.append(ad)

        # Deduplicazione per ad_id
        seen = set()
        unique_ads = []
        for ad in all_ads:
            if ad.ad_id not in seen:
                seen.add(ad.ad_id)
                unique_ads.append(ad)

        logger.info(f"Trovati {len(unique_ads)} annunci competitor unici")

        # 2. Analisi con Claude
        ads_text = "\n\n---\n\n".join([
            f"COMPETITOR: {ad.page_name}\n"
            f"Titolo: {ad.headline}\n"
            f"Testo: {ad.body_text}\n"
            f"CTA: {ad.cta_text or 'N/A'}"
            for ad in unique_ads[:50]  # max 50 per context window
        ])

        insights = await self.claude.generate_structured(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=ANALYSIS_PROMPT.format(
                n_ads=len(unique_ads),
                ads_text=ads_text,
            ),
            output_schema=CompetitorAnalysisOutput,
        )

        report = CompetitorAnalysisReport(
            ads_analyzed=len(unique_ads),
            insights=CompetitorInsights(
                top_messages=insights.top_messages,
                top_offers=insights.top_offers,
                market_tone=insights.market_tone,
                gaps=insights.gaps,
                differentiation_opportunities=insights.differentiation_opportunities,
                recommendations=insights.recommendations,
                market_saturation_level=insights.market_saturation_level,
            ),
            raw_ads=unique_ads,
        )

        await self._persist_report(report)
        self.emit("marketing.competitor.insights_ready", {
            "ads_analyzed": report.ads_analyzed,
            "gaps_found": len(insights.gaps),
            "opportunities": len(insights.differentiation_opportunities),
        })

        return report

    def _parse_raw_ad(self, raw: dict) -> Optional[CompetitorAd]:
        try:
            bodies = raw.get("ad_creative_bodies", [])
            titles = raw.get("ad_creative_link_titles", [])
            return CompetitorAd(
                ad_id=str(raw["id"]),
                page_name=raw.get("page_name", ""),
                page_id=str(raw.get("page_id", "")),
                headline=titles[0] if titles else "",
                body_text=bodies[0] if bodies else "",
                cta_text=raw.get("ad_creative_link_captions", [""])[0],
                created_at=raw.get("ad_creation_time"),
            )
        except Exception as e:
            logger.warning(f"Errore parsing ad {raw.get('id')}: {e}")
            return None

    async def _persist_report(self, report: CompetitorAnalysisReport) -> None:
        async with self.db.session() as session:
            await session.execute(
                """
                INSERT INTO competitor_analysis_reports
                    (ads_analyzed, insights_json, created_at)
                VALUES (:n, :insights::jsonb, NOW())
                """,
                {
                    "n": report.ads_analyzed,
                    "insights": report.insights.model_dump_json(),
                }
            )
