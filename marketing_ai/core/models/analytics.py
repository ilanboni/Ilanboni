"""
Pydantic models per Analytics e Metriche.
"""
from datetime import date, datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID


class CampaignMetrics(BaseModel):
    """Snapshot giornaliero delle metriche di una campagna."""
    id: Optional[UUID] = None
    campaign_id: UUID
    meta_campaign_id: str
    snapshot_date: date
    # Volume
    impressions: int = 0
    reach: int = 0
    frequency: float = 0.0
    clicks: int = 0
    unique_clicks: int = 0
    # Costi
    spend_eur: float = 0.0
    cpm: float = 0.0        # cost per 1000 impressions
    cpc: float = 0.0        # cost per click
    ctr: float = 0.0        # click-through rate %
    # Conversioni
    leads: int = 0
    cost_per_lead: Optional[float] = None
    landing_page_views: int = 0
    # Video (se applicabile)
    video_views_3s: int = 0
    video_views_thruplay: int = 0
    # Qualità
    relevance_score: Optional[float] = None
    quality_ranking: Optional[str] = None
    engagement_ranking: Optional[str] = None
    # Raw Meta response
    raw_data: Dict[str, Any] = Field(default_factory=dict)
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class LandingPageEvent(BaseModel):
    """Evento da landing page (pageview, scroll, form_start, form_submit)."""
    id: Optional[UUID] = None
    landing_id: str
    event_type: str         # pageview | scroll_50 | form_start | form_submit
    session_id: str
    campaign_id: Optional[str] = None
    utm_source: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_content: Optional[str] = None
    device_type: Optional[str] = None
    country: Optional[str] = None
    occurred_at: datetime = Field(default_factory=datetime.utcnow)


class PerformanceSummary(BaseModel):
    """Riepilogo performance aggregato per il decision_engine."""
    period_start: date
    period_end: date
    total_spend_eur: float
    total_impressions: int
    total_clicks: int
    total_leads: int
    avg_cpl: float          # cost per lead
    avg_ctr: float
    avg_cpm: float
    best_campaign_id: Optional[UUID] = None
    worst_campaign_id: Optional[UUID] = None
    best_zona: Optional[str] = None
    best_audience_type: Optional[str] = None
    best_offer_type: Optional[str] = None
