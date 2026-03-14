"""
Pydantic models per Campagne, AdSet, Ad.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID

from marketing_ai.config.constants import (
    CampaignObjective, CampaignStatus, CreativeFormat, OfferType, AudienceType
)


class TargetingSpec(BaseModel):
    age_min: int = 40
    age_max: int = 75
    genders: List[int] = [1, 2]           # 1=M, 2=F, omit=all
    geo_locations: Dict[str, Any] = Field(default_factory=lambda: {
        "cities": [{"key": "Milano", "country": "IT"}],
        "location_types": ["home"],
    })
    interests: List[Dict] = Field(default_factory=list)
    behaviors: List[Dict] = Field(default_factory=list)
    custom_audiences: List[Dict] = Field(default_factory=list)
    excluded_custom_audiences: List[Dict] = Field(default_factory=list)
    publisher_platforms: List[str] = Field(default_factory=lambda: ["facebook", "instagram"])


class AdsCopyVariant(BaseModel):
    id: Optional[str] = None
    headline: str = Field(..., max_length=40)
    primary_text: str = Field(..., max_length=125)
    description: str = Field(default="", max_length=30)
    cta: str = Field(default="LEARN_MORE")  # Meta CTA codes
    landing_url: Optional[str] = None
    audience_type: Optional[AudienceType] = None
    offer_type: Optional[OfferType] = None
    zona: Optional[str] = None


class AdCreativeSpec(BaseModel):
    format: CreativeFormat
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    copy_variant_id: Optional[str] = None
    meta_creative_id: Optional[str] = None


class AdSetSpec(BaseModel):
    name: str
    targeting: TargetingSpec
    daily_budget_eur: float
    optimization_goal: str = "LEAD_GENERATION"
    billing_event: str = "IMPRESSIONS"
    bid_strategy: str = "LOWEST_COST_WITHOUT_CAP"


class CampaignSpec(BaseModel):
    """Schema completo per creare una campagna Meta end-to-end."""
    name: str
    objective: CampaignObjective
    offer_type: OfferType
    audience_type: AudienceType
    zona: str
    daily_budget_eur: float
    adsets: List[AdSetSpec] = Field(default_factory=list)
    copy_variants: List[AdsCopyVariant] = Field(default_factory=list)
    creative_specs: List[AdCreativeSpec] = Field(default_factory=list)
    landing_url: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class Campaign(BaseModel):
    """Rappresentazione di una campagna nel sistema."""
    id: Optional[UUID] = None
    meta_campaign_id: Optional[str] = None
    name: str
    status: CampaignStatus = CampaignStatus.DRAFT
    objective: CampaignObjective
    offer_type: OfferType
    audience_type: AudienceType
    zona: str
    daily_budget_eur: float
    total_spend_eur: float = 0.0
    impressions: int = 0
    clicks: int = 0
    leads: int = 0
    cost_per_lead: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    meta_data: Dict[str, Any] = Field(default_factory=dict)
