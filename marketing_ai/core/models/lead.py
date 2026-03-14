"""
Pydantic models per Lead.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID

from marketing_ai.config.constants import LeadStatus, OfferType, PropertyType


class Lead(BaseModel):
    id: Optional[UUID] = None
    # Dati contatto
    first_name: str
    last_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    # Proprietà
    property_type: Optional[PropertyType] = None
    property_address: Optional[str] = None
    property_zona: Optional[str] = None
    estimated_sqm: Optional[int] = None
    estimated_rooms: Optional[int] = None
    # Intenzione
    selling_timeframe: Optional[str] = None  # "immediato", "3-6 mesi", "6-12 mesi", "solo curiosità"
    current_status: Optional[str] = None    # "proprietario", "co-proprietario"
    # Tracciamento campagna
    source_campaign_id: Optional[UUID] = None
    source_meta_campaign_id: Optional[str] = None
    source_adset_id: Optional[str] = None
    source_ad_id: Optional[str] = None
    offer_type: Optional[OfferType] = None
    landing_url: Optional[str] = None
    utm_source: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_content: Optional[str] = None
    # Status CRM
    status: LeadStatus = LeadStatus.NEW
    lead_score: Optional[int] = None        # 0-100
    assigned_agent: Optional[str] = None
    notes: Optional[str] = None
    # Metadata
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_contacted_at: Optional[datetime] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class LeadFormSubmission(BaseModel):
    """Payload raw dal form della landing page."""
    first_name: str
    phone: str
    email: Optional[str] = None
    property_zona: Optional[str] = None
    selling_timeframe: Optional[str] = None
    utm_source: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_content: Optional[str] = None
    meta_lead_id: Optional[str] = None     # Se via Meta Lead Ads native form
    page_url: str
    submitted_at: datetime = Field(default_factory=datetime.utcnow)
