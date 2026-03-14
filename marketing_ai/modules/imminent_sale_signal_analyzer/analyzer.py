"""
Analizza segnali di vendita imminente per zone di Milano.
Fonti: ricerche Google, portali immobiliari, social signals, dati demografici.
"""
import logging
from typing import List, Optional
from pydantic import BaseModel

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.api_clients.claude_client import ClaudeClient
from marketing_ai.modules.imminent_sale_signal_analyzer.schemas import (
    SaleSignal, HighIntentOwner, SignalAnalysisResult
)
from marketing_ai.config.constants import SaleSignalType, MILAN_ZONES

logger = logging.getLogger(__name__)


class ZoneSignalSummary(BaseModel):
    zona: str
    signal_count: int
    signal_types: List[str]
    intent_score: float          # 0-100
    recommended_audience_size: int
    targeting_rationale: str


class SignalAnalysisOutput(BaseModel):
    zone_summaries: List[ZoneSignalSummary]
    top_priority_zones: List[str]
    recommended_actions: List[str]
    total_high_intent_signals: int


class ImminentSaleSignalAnalyzer(BaseModule):
    """
    Analizza segnali che indicano proprietari vicini alla decisione di vendere.

    Segnali tracciati:
    - Picchi di ricerca "valutazione casa [zona]" su Google Trends
    - Annunci di affitto postati (segnale di proprietari che testano il mercato)
    - Dati demografici: zone con alta % di over-65 proprietari
    - Stagionalità (primavera/autunno = picco mercato)
    - Zone con recenti grandi opere infrastrutturali (M4, ecc.)

    Pubblica evento: marketing.signal.high_intent_detected
    """

    def __init__(self, db, event_bus, settings):
        super().__init__(db, event_bus, settings)
        self.claude = ClaudeClient(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.CLAUDE_MODEL,
        )

    async def analyze_all_zones(self) -> SignalAnalysisResult:
        self.log_execution("analyze_all_zones")

        signals = await self._collect_all_signals()
        result = await self._analyze_signals_with_ai(signals)

        await self._persist_results(result)
        self.emit("marketing.signal.high_intent_detected", {
            "total_signals": result.total_signals,
            "top_zones": result.top_priority_zones,
            "high_intent_owners": result.high_intent_owners_count,
        })

        return result

    async def _collect_all_signals(self) -> List[SaleSignal]:
        """Raccoglie segnali da tutte le fonti disponibili."""
        signals = []

        # Segnale 1: stagionalità (sempre presente)
        from datetime import date
        month = date.today().month
        if month in [3, 4, 5, 9, 10]:  # primavera e autunno
            signals.append(SaleSignal(
                signal_type=SaleSignalType.SOCIAL_TRASLOCO,
                zona="Milano",
                strength=0.7,
                description=f"Stagione alta mercato immobiliare (mese {month})",
                source="calendario",
            ))

        # Segnale 2: dati demografici per zona (hardcoded per ora, poi da DB)
        high_boomer_zones = ["Centro Storico", "Brera", "Città Studi", "Corvetto", "Niguarda"]
        for zona in high_boomer_zones:
            signals.append(SaleSignal(
                signal_type=SaleSignalType.CATASTO_IPOTECA,
                zona=zona,
                strength=0.6,
                description=f"Alta concentrazione proprietari over-65 a {zona}",
                source="dati_demografici",
            ))

        # Segnale 3: portali immobiliari (placeholder — integrare con Apify scraper)
        # In produzione: scraper annunci immobiliare.it / idealista per misurare
        # listing velocity e prezzo medio per zona

        return signals

    async def _analyze_signals_with_ai(self, signals: List[SaleSignal]) -> SignalAnalysisResult:
        """Usa Claude per interpretare i segnali e produrre raccomandazioni."""
        signals_text = "\n".join([
            f"- Zona: {s.zona} | Tipo: {s.signal_type} | Forza: {s.strength:.0%} | {s.description}"
            for s in signals
        ])

        class AIOutput(BaseModel):
            top_priority_zones: List[str]
            zone_scores: List[dict]
            recommendations: List[str]
            high_intent_owners_estimate: int

        result = await self.claude.generate_structured(
            system_prompt="""Sei un analista del mercato immobiliare milanese.
            Interpreta i segnali di vendita imminente e identifica dove concentrare gli sforzi di marketing.""",
            user_prompt=f"""Analizza questi segnali di vendita imminente per zone di Milano:

{signals_text}

Determina:
1. Zone prioritarie dove i proprietari sono più vicini a vendere
2. Score di intent per zona (0-100)
3. Stima proprietari high-intent per zona
4. Raccomandazioni campagne (quale offerta usare in quale zona)
""",
            output_schema=AIOutput,
        )

        return SignalAnalysisResult(
            total_signals=len(signals),
            top_priority_zones=result.top_priority_zones,
            high_intent_owners_count=result.high_intent_owners_estimate,
            zone_scores={z["zona"]: z.get("score", 50) for z in result.zone_scores if "zona" in z},
            recommendations=result.recommendations,
            raw_signals=signals,
        )

    async def _persist_results(self, result: SignalAnalysisResult) -> None:
        async with self.db.session() as session:
            await session.execute(
                """
                INSERT INTO signal_analysis_results
                    (total_signals, top_zones, high_intent_estimate, zone_scores_json, created_at)
                VALUES (:total, :zones, :estimate, :scores::jsonb, NOW())
                """,
                {
                    "total": result.total_signals,
                    "zones": result.top_priority_zones,
                    "estimate": result.high_intent_owners_count,
                    "scores": str(result.zone_scores),
                }
            )
