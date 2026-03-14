"""Schema per decision_engine."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from enum import Enum


class ActionType(str, Enum):
    PAUSE_CAMPAIGN = "pause_campaign"
    ACTIVATE_CAMPAIGN = "activate_campaign"
    SCALE_BUDGET = "scale_budget"
    CREATE_CAMPAIGN = "create_campaign"
    START_AB_TEST = "start_ab_test"
    REFRESH_CREATIVE = "refresh_creative"
    EXPAND_AUDIENCE = "expand_audience"
    NARROW_AUDIENCE = "narrow_audience"
    CREATE_LANDING = "create_landing"
    REFRESH_COPY = "refresh_copy"


class Priority(int, Enum):
    HIGH = 1
    MEDIUM = 2
    LOW = 3


class DecisionAction(BaseModel):
    action_type: ActionType
    target_id: Optional[str] = None          # campaign_id, adset_id, ecc.
    target_name: Optional[str] = None
    priority: Priority
    reason: str
    expected_outcome: str
    budget_change_pct: Optional[float] = None
    auto_execute: bool = False               # True = eseguito automaticamente
    params: Dict[str, Any] = {}


class DecisionReport(BaseModel):
    actions: List[DecisionAction]
    market_assessment: str
    budget_recommendation_eur: float
    top_priority_zona: str
    top_priority_audience: str
    reasoning: str
    context_summary: Dict[str, Any] = {}
