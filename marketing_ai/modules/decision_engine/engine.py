"""
Decision Engine — cervello del sistema.
Legge analytics, esperimenti e segnali → produce azioni raccomandate.
"""
import logging
from typing import List
from pydantic import BaseModel

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.api_clients.claude_client import ClaudeClient
from marketing_ai.modules.decision_engine.schemas import (
    DecisionAction, DecisionReport, ActionType
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sei un esperto media buyer e growth marketer per il settore immobiliare.
Analizza le performance delle campagne Meta e fornisci decisioni operative concrete.

Principi:
- Se CPL > €80, pausa e riorganizza
- Se CTR < 0.5%, problema di copy/creative, non di targeting
- Se CPL scende costantemente, scala budget del 20% ogni 3 giorni
- Non cambiare più di una variabile alla volta in un A/B test
- Frequency > 3.5 = saturazione audience, espandi o cambia creative
- Se un test ha < 1000 impressioni, NON è statisticamente significativo
Sii diretto. Ogni raccomandazione deve avere: cosa fare, perché, priorità (1-3).
"""


class AIDecisionOutput(BaseModel):
    actions: List[DecisionAction]
    market_assessment: str
    budget_recommendation_eur: float
    top_priority_zona: str
    top_priority_audience: str
    reasoning: str


class DecisionEngine(BaseModule):
    """
    Ciclo decisionale principale.
    Legge:
    - Ultimi 7 giorni di metriche
    - Esperimenti in corso
    - Segnali zona
    - Intelligence competitor
    Produce azioni concrete per campaign_generator e experiment_manager.
    Pubblica evento: marketing.decision.action_recommended
    """

    def __init__(self, db, event_bus, settings):
        super().__init__(db, event_bus, settings)
        self.claude = ClaudeClient(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.CLAUDE_MODEL,
        )

    async def run(self) -> DecisionReport:
        self.log_execution("decision_cycle")

        # 1. Raccogli contesto
        context = await self._gather_context()

        # 2. Analisi AI
        decision = await self.claude.generate_structured(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=self._build_prompt(context),
            output_schema=AIDecisionOutput,
        )

        report = DecisionReport(
            actions=decision.actions,
            market_assessment=decision.market_assessment,
            budget_recommendation_eur=decision.budget_recommendation_eur,
            top_priority_zona=decision.top_priority_zona,
            top_priority_audience=decision.top_priority_audience,
            reasoning=decision.reasoning,
            context_summary=context,
        )

        await self._persist_report(report)
        await self._execute_automatic_actions(report.actions)

        self.emit("marketing.decision.action_recommended", {
            "n_actions": len(report.actions),
            "top_zona": report.top_priority_zona,
            "budget_rec": report.budget_recommendation_eur,
        })

        return report

    async def _gather_context(self) -> dict:
        async with self.db.session() as session:
            # Metriche 7 giorni
            metrics = await session.execute("""
                SELECT
                    c.name, c.zona, c.audience_type, c.offer_type,
                    SUM(m.spend_eur) as total_spend,
                    SUM(m.impressions) as total_impressions,
                    SUM(m.clicks) as total_clicks,
                    SUM(m.leads) as total_leads,
                    AVG(m.ctr) as avg_ctr,
                    AVG(m.cpm) as avg_cpm,
                    AVG(m.frequency) as avg_frequency,
                    CASE WHEN SUM(m.leads) > 0
                         THEN SUM(m.spend_eur) / SUM(m.leads)
                         ELSE NULL END as cpl
                FROM campaigns c
                JOIN campaign_metrics m ON c.id = m.campaign_id
                WHERE m.snapshot_date >= NOW() - INTERVAL '7 days'
                  AND c.status = 'ACTIVE'
                GROUP BY c.id, c.name, c.zona, c.audience_type, c.offer_type
                ORDER BY cpl ASC NULLS LAST
            """)

            # Esperimenti in corso
            experiments = await session.execute("""
                SELECT name, experiment_type, status, started_at
                FROM experiments
                WHERE status = 'running'
            """)

            # Ultimo report competitor
            competitor = await session.execute("""
                SELECT insights_json
                FROM competitor_analysis_reports
                ORDER BY created_at DESC
                LIMIT 1
            """)

            # Segnali zona
            signals = await session.execute("""
                SELECT top_zones, high_intent_estimate
                FROM signal_analysis_results
                ORDER BY created_at DESC
                LIMIT 1
            """)

            return {
                "metrics": [dict(r) for r in metrics.fetchall()],
                "experiments": [dict(r) for r in experiments.fetchall()],
                "competitor_insights": dict(competitor.fetchone() or {}),
                "signals": dict(signals.fetchone() or {}),
            }

    def _build_prompt(self, context: dict) -> str:
        metrics_text = "\n".join([
            f"- {m['name']} ({m['zona']}, {m['audience_type']}): "
            f"Spend €{m.get('total_spend', 0):.0f}, "
            f"Leads {m.get('total_leads', 0)}, "
            f"CPL €{m.get('cpl', 'N/A')}, "
            f"CTR {m.get('avg_ctr', 0):.2f}%, "
            f"Freq {m.get('avg_frequency', 0):.1f}"
            for m in context["metrics"]
        ]) or "Nessuna campagna attiva"

        experiments_text = ", ".join([
            e["name"] for e in context["experiments"]
        ]) or "Nessun esperimento in corso"

        return f"""PERFORMANCE ULTIMI 7 GIORNI:
{metrics_text}

ESPERIMENTI ATTIVI:
{experiments_text}

ZONE PRIORITARIE (segnali):
{context.get("signals", {}).get("top_zones", "N/D")}

Fornisci:
1. Azioni immediate per ogni campagna (pausa/scala/ottimizza)
2. Nuovi esperimenti da lanciare
3. Zone/audience su cui concentrare budget
4. Budget totale raccomandato
"""

    async def _execute_automatic_actions(self, actions: List[DecisionAction]) -> None:
        """Esegue automaticamente azioni a basso rischio (solo pause e budget minori)."""
        for action in actions:
            if action.action_type == ActionType.PAUSE_CAMPAIGN and action.auto_execute:
                logger.info(f"Auto-pausing campaign: {action.target_id}")
                # Qui chiamerebbe campaign_generator.pause_campaign()
            elif action.action_type == ActionType.SCALE_BUDGET and action.auto_execute:
                if action.budget_change_pct and abs(action.budget_change_pct) <= 20:
                    logger.info(f"Auto-scaling budget {action.budget_change_pct}%: {action.target_id}")

    async def _persist_report(self, report: DecisionReport) -> None:
        async with self.db.session() as session:
            await session.execute(
                """
                INSERT INTO decision_reports
                    (n_actions, top_zona, top_audience, budget_rec, reasoning, created_at)
                VALUES (:n, :zona, :audience, :budget, :reason, NOW())
                """,
                {
                    "n": len(report.actions),
                    "zona": report.top_priority_zona,
                    "audience": report.top_priority_audience,
                    "budget": report.budget_recommendation_eur,
                    "reason": report.reasoning,
                }
            )
