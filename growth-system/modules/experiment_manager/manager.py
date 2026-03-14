"""
Experiment Manager
Gestisce ciclo di vita degli A/B test: creazione, monitoraggio, conclusione.
"""
from datetime import datetime
from database.connection import get_db
from database.models import Experiment, ExperimentVariant, ExperimentStatus
from modules.landing_optimizer.optimizer import LandingOptimizer
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("experiment_manager")
optimizer = LandingOptimizer()


EXAMPLE_EXPERIMENTS = [
    {
        "name": "Headline: Valutazione vs Perdita",
        "hypothesis": "Una headline che parla di perdita economica (loss aversion) converte meglio di una che parla di valutazione.",
        "element": "headline",
        "variant_a": "Scopri il valore reale del tuo appartamento a Brera",
        "variant_b": "Stai perdendo migliaia di euro: scopri il vero valore del tuo immobile a Brera",
        "metric": "conversion_rate",
        "segment": "max_price",
        "quartiere": "Brera",
    },
    {
        "name": "Form: 3 campi vs 5 campi",
        "hypothesis": "Un form con solo 3 campi (nome, telefono, email) converte meglio di uno con 5 campi.",
        "element": "form",
        "variant_a": {"fields": ["name", "phone", "email"]},
        "variant_b": {"fields": ["name", "phone", "email", "address", "message"]},
        "metric": "conversion_rate",
        "segment": "all",
        "quartiere": "all",
    },
    {
        "name": "CTA: Richiedi vs Scopri",
        "hypothesis": "'Scopri il valore' è meno impegnativo di 'Richiedi valutazione' e genera più click.",
        "element": "cta",
        "variant_a": "Richiedi la valutazione gratuita",
        "variant_b": "Scopri quanto vale la tua casa",
        "metric": "conversion_rate",
        "segment": "all",
        "quartiere": "all",
    },
    {
        "name": "Prova sociale: posizione",
        "hypothesis": "Le recensioni posizionate SOPRA il form aumentano il tasso di conversione.",
        "element": "social_proof_position",
        "variant_a": "testimonials_below_form",
        "variant_b": "testimonials_above_form",
        "metric": "conversion_rate",
        "segment": "all",
        "quartiere": "all",
    },
]


class ExperimentManager:

    def create_example_experiments(self, landing_id: str) -> list[str]:
        """Crea esperimenti di esempio sulla landing specificata."""
        experiment_ids = []
        for exp_def in EXAMPLE_EXPERIMENTS[:2]:  # Crea i primi 2
            exp_id = optimizer.create_ab_test(
                landing_id=landing_id,
                element=exp_def["element"],
                hypothesis=exp_def["hypothesis"],
                variant_a_change=str(exp_def["variant_a"]),
                variant_b_change=str(exp_def["variant_b"]),
            )
            experiment_ids.append(exp_id)
        return experiment_ids

    def run_evaluation_cycle(self) -> list[dict]:
        """Valuta tutti gli esperimenti in corso."""
        with get_db() as db:
            running = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.RUNNING
            ).all()
            exp_ids = [e.id for e in running]

        results = []
        for exp_id in exp_ids:
            result = optimizer.evaluate_experiment(exp_id)
            results.append({"experiment_id": exp_id, **result})
            logger.info("experiment_evaluated", experiment_id=exp_id, result=result.get("status"))

        return results

    def get_running_experiments(self) -> list[dict]:
        with get_db() as db:
            exps = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.RUNNING
            ).all()
            return [
                {
                    "id": e.id,
                    "name": e.name,
                    "hypothesis": e.hypothesis,
                    "element_type": e.element_type,
                    "metric_target": e.metric_target,
                    "started_at": e.started_at.isoformat() if e.started_at else None,
                }
                for e in exps
            ]

    def get_concluded_experiments(self) -> list[dict]:
        with get_db() as db:
            exps = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.CONCLUDED
            ).order_by(Experiment.concluded_at.desc()).all()
            return [
                {
                    "id": e.id,
                    "name": e.name,
                    "winner_variant_id": e.winner_variant_id,
                    "conclusion_notes": e.conclusion_notes,
                    "concluded_at": e.concluded_at.isoformat() if e.concluded_at else None,
                }
                for e in exps
            ]
