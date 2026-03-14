"""Schema per competitor_ad_analyzer."""
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime


class CompetitorAd(BaseModel):
    ad_id: str
    page_name: str
    page_id: str
    headline: str
    body_text: str
    cta_text: Optional[str] = None
    image_url: Optional[str] = None
    created_at: Optional[str] = None


class CompetitorInsights(BaseModel):
    top_messages: List[str]
    top_offers: List[str]
    market_tone: str
    gaps: List[str]
    differentiation_opportunities: List[str]
    recommendations: List[str]
    market_saturation_level: str


class CompetitorAnalysisReport(BaseModel):
    ads_analyzed: int
    insights: CompetitorInsights
    raw_ads: List[CompetitorAd] = []
    generated_at: datetime = None

    def __init__(self, **data):
        if "generated_at" not in data:
            data["generated_at"] = datetime.utcnow()
        super().__init__(**data)
