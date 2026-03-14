"""Decision engine routes."""
from fastapi import APIRouter
from modules.decision_engine.engine import DecisionEngine
from utils.audit import apply_decision, revert_decision

router = APIRouter()
engine = DecisionEngine()


@router.post("/run-cycle")
def run_optimization_cycle():
    """Esegui manualmente un ciclo di ottimizzazione."""
    actions = engine.run_optimization_cycle()
    return {"actions": actions, "count": len(actions)}


@router.get("/pending")
def get_pending_decisions():
    """Lista decisioni in attesa di approvazione (Suggest Mode)."""
    return {"decisions": engine.get_pending_decisions()}


@router.post("/{decision_id}/apply")
def apply(decision_id: str):
    """Approva e applica una decisione suggerita."""
    success = apply_decision(decision_id)
    return {"success": success, "decision_id": decision_id}


@router.post("/{decision_id}/revert")
def revert(decision_id: str, reason: str = ""):
    """Annulla una decisione applicata."""
    success = revert_decision(decision_id, reason)
    return {"success": success, "decision_id": decision_id}
