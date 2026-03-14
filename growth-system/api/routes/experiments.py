"""A/B Experiment routes."""
from fastapi import APIRouter
from modules.experiment_manager.manager import ExperimentManager
from modules.landing_optimizer.optimizer import LandingOptimizer

router = APIRouter()
exp_mgr = ExperimentManager()
optimizer = LandingOptimizer()


@router.post("/evaluate-all")
def evaluate_all():
    """Valuta tutti gli esperimenti in corso."""
    results = exp_mgr.run_evaluation_cycle()
    return {"evaluated": len(results), "results": results}


@router.get("/running")
def running_experiments():
    return {"experiments": exp_mgr.get_running_experiments()}


@router.get("/concluded")
def concluded_experiments():
    return {"experiments": exp_mgr.get_concluded_experiments()}


@router.post("/{experiment_id}/start")
def start_experiment(experiment_id: str):
    optimizer.start_experiment(experiment_id)
    return {"started": True, "experiment_id": experiment_id}


@router.get("/{experiment_id}/evaluate")
def evaluate_experiment(experiment_id: str):
    return optimizer.evaluate_experiment(experiment_id)
