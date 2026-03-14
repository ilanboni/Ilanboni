"""
Gestisce A/B test: creazione, monitoraggio, selezione vincitore.
"""
import logging
from typing import List, Optional
from datetime import datetime

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.models.experiment import (
    Experiment, ExperimentVariant, ExperimentResult, ExperimentStatus
)
from marketing_ai.modules.experiment_manager.statistical_engine import StatisticalEngine

logger = logging.getLogger(__name__)


class ExperimentManager(BaseModule):
    """
    Lifecycle A/B test:
    1. Crea esperimento da DecisionAction
    2. Monitora varianti
    3. Calcola significatività statistica
    4. Seleziona vincitore e notifica decision_engine
    """

    def __init__(self, db, event_bus, settings):
        super().__init__(db, event_bus, settings)
        self.stats = StatisticalEngine()

    async def create_experiment(self, experiment: Experiment) -> Experiment:
        self.log_execution("create_experiment", {"name": experiment.name})
        experiment.status = ExperimentStatus.RUNNING
        experiment.started_at = datetime.utcnow()
        exp_id = await self._persist_experiment(experiment)
        experiment.id = exp_id
        self.emit("marketing.experiment.started", {
            "experiment_id": str(exp_id),
            "name": experiment.name,
            "type": experiment.experiment_type,
        })
        return experiment

    async def evaluate_all_running(self) -> List[ExperimentResult]:
        """Valuta tutti gli esperimenti in corso e conclude quelli con vincitore."""
        experiments = await self._get_running_experiments()
        results = []
        for exp in experiments:
            result = await self._evaluate(exp)
            if result.has_winner:
                await self._conclude_experiment(exp, result)
                self.emit("marketing.experiment.winner_selected", {
                    "experiment_id": str(exp.id),
                    "winner_variant": result.winner_variant_id,
                    "confidence": result.confidence,
                    "improvement_pct": result.improvement_pct,
                })
            results.append(result)
        return results

    async def _evaluate(self, exp: Experiment) -> ExperimentResult:
        """Aggiorna metriche e calcola significatività."""
        await self._refresh_variant_metrics(exp)
        return self.stats.evaluate(exp)

    async def _refresh_variant_metrics(self, exp: Experiment) -> None:
        async with self.db.session() as session:
            for variant in exp.variants:
                if not variant.meta_adset_id:
                    continue
                row = await session.execute(
                    """
                    SELECT
                        SUM(impressions) as impr,
                        SUM(clicks) as clicks,
                        SUM(leads) as leads,
                        SUM(spend_eur) as spend
                    FROM campaign_metrics
                    WHERE meta_campaign_id = :id
                      AND snapshot_date >= :start
                    """,
                    {
                        "id": variant.meta_adset_id,
                        "start": exp.started_at.date(),
                    }
                )
                data = row.fetchone()
                if data:
                    variant.impressions = data.impr or 0
                    variant.clicks = data.clicks or 0
                    variant.leads = data.leads or 0
                    variant.spend_eur = float(data.spend or 0)
                    if variant.impressions > 0:
                        variant.ctr = variant.clicks / variant.impressions * 100
                    if variant.leads > 0:
                        variant.cpl = variant.spend_eur / variant.leads

    async def _conclude_experiment(self, exp: Experiment, result: ExperimentResult) -> None:
        async with self.db.session() as session:
            await session.execute(
                """
                UPDATE experiments SET
                    status = 'winner_selected',
                    winner_variant_id = :winner,
                    winner_confidence = :confidence,
                    concluded_at = NOW(),
                    decision_rationale = :rationale
                WHERE id = :id
                """,
                {
                    "winner": result.winner_variant_id,
                    "confidence": result.confidence,
                    "rationale": result.recommendation,
                    "id": str(exp.id),
                }
            )

    async def _persist_experiment(self, exp: Experiment) -> str:
        import json
        async with self.db.session() as session:
            result = await session.execute(
                """
                INSERT INTO experiments
                    (name, experiment_type, hypothesis, campaign_id, status,
                     primary_metric, min_impressions_per_variant,
                     significance_threshold, started_at, variants_json)
                VALUES
                    (:name, :type, :hyp, :cid, :status,
                     :metric, :min_impr, :sig, :started, :variants::jsonb)
                RETURNING id
                """,
                {
                    "name": exp.name,
                    "type": exp.experiment_type,
                    "hyp": exp.hypothesis,
                    "cid": str(exp.campaign_id),
                    "status": exp.status,
                    "metric": exp.primary_metric,
                    "min_impr": exp.min_impressions_per_variant,
                    "sig": exp.significance_threshold,
                    "started": exp.started_at,
                    "variants": json.dumps([v.model_dump() for v in exp.variants]),
                }
            )
            return result.scalar()

    async def _get_running_experiments(self) -> List[Experiment]:
        import json
        async with self.db.session() as session:
            rows = await session.execute(
                "SELECT * FROM experiments WHERE status = 'running'"
            )
            experiments = []
            for row in rows.fetchall():
                d = dict(row)
                variants_data = json.loads(d.pop("variants_json", "[]"))
                d["variants"] = [ExperimentVariant(**v) for v in variants_data]
                experiments.append(Experiment(**d))
            return experiments
