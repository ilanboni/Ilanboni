"""
Pydantic models per A/B Test e Experiments.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID
from enum import Enum


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    CONCLUDED = "concluded"
    WINNER_SELECTED = "winner_selected"


class ExperimentType(str, Enum):
    ADS_COPY = "ads_copy"
    CREATIVE = "creative"
    AUDIENCE = "audience"
    OFFER = "offer"
    LANDING_PAGE = "landing_page"
    BUDGET_SPLIT = "budget_split"


class ExperimentVariant(BaseModel):
    id: str
    name: str
    description: str
    meta_ad_id: Optional[str] = None
    meta_adset_id: Optional[str] = None
    budget_split_pct: float = 50.0      # % del budget totale
    # Metriche accumulate
    impressions: int = 0
    clicks: int = 0
    leads: int = 0
    spend_eur: float = 0.0
    ctr: float = 0.0
    cpl: Optional[float] = None
    # Dati del variant (copy, creative, ecc.)
    variant_data: Dict[str, Any] = Field(default_factory=dict)


class Experiment(BaseModel):
    id: Optional[UUID] = None
    name: str
    experiment_type: ExperimentType
    hypothesis: str                     # "Headline con zona converte meglio"
    campaign_id: UUID
    status: ExperimentStatus = ExperimentStatus.DRAFT
    variants: List[ExperimentVariant] = Field(default_factory=list)
    winner_variant_id: Optional[str] = None
    winner_confidence: Optional[float] = None   # es. 0.97 = 97%
    primary_metric: str = "cpl"         # metrica da ottimizzare
    min_impressions_per_variant: int = 1000
    significance_threshold: float = 0.95
    started_at: Optional[datetime] = None
    concluded_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    notes: Optional[str] = None
    decision_rationale: Optional[str] = None    # Spiegazione AI del vincitore


class ExperimentResult(BaseModel):
    """Output del statistical_engine."""
    experiment_id: UUID
    has_winner: bool
    winner_variant_id: Optional[str] = None
    confidence: Optional[float] = None
    improvement_pct: Optional[float] = None     # % miglioramento vs controllo
    recommendation: str
    statistical_summary: Dict[str, Any] = Field(default_factory=dict)
