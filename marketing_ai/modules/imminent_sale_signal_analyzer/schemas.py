"""Schema per imminent_sale_signal_analyzer."""
from typing import List, Dict, Optional
from pydantic import BaseModel
from marketing_ai.config.constants import SaleSignalType


class SaleSignal(BaseModel):
    signal_type: SaleSignalType
    zona: str
    strength: float          # 0.0 - 1.0
    description: str
    source: str
    metadata: dict = {}


class HighIntentOwner(BaseModel):
    zona: str
    signal_types: List[SaleSignalType]
    combined_score: float    # 0-100
    recommended_audience: str
    recommended_offer: str


class SignalAnalysisResult(BaseModel):
    total_signals: int
    top_priority_zones: List[str]
    high_intent_owners_count: int
    zone_scores: Dict[str, float]
    recommendations: List[str]
    raw_signals: List[SaleSignal] = []
