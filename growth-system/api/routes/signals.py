"""Sale signals routes."""
from fastapi import APIRouter, Query
from typing import Optional
from modules.imminent_sale_signal_analyzer.analyzer import ImminentSaleSignalAnalyzer
from database.connection import get_db
from database.models import SaleSignal

router = APIRouter()
analyzer = ImminentSaleSignalAnalyzer()


@router.post("/scan")
def run_scan(quartieri: Optional[list[str]] = None):
    """Esegui scansione segnali di vendita imminente."""
    result = analyzer.run_full_scan(quartieri)
    return result


@router.get("/high-priority")
def high_priority_signals(
    min_probability: float = Query(0.65, ge=0, le=1),
    min_urgency: float = Query(0.60, ge=0, le=1),
    quartiere: Optional[str] = None,
    limit: int = 50,
):
    """Recupera segnali ad alta priorità."""
    signals = analyzer.get_high_priority_signals(min_probability, min_urgency, quartiere, limit)
    return [
        {
            "id": s.id,
            "signal_type": s.signal_type,
            "property_address": s.property_address,
            "quartiere": s.quartiere,
            "probability_score": s.probability_score,
            "urgency_score": s.urgency_score,
            "reliability": str(s.reliability) if s.reliability else None,
            "source": s.source,
            "detected_at": s.detected_at.isoformat() if s.detected_at else None,
        }
        for s in signals
    ]


@router.get("/campaign-brief/{quartiere}")
def campaign_brief_from_signals(quartiere: str, min_probability: float = 0.65):
    """Genera brief campagna basato sui segnali attivi nel quartiere."""
    signals = analyzer.get_high_priority_signals(min_probability=min_probability, quartiere=quartiere)
    if not signals:
        return {"message": f"Nessun segnale sufficiente per {quartiere}", "signals_count": 0}
    brief = analyzer.generate_targeted_campaign_brief(signals, quartiere)
    return brief
