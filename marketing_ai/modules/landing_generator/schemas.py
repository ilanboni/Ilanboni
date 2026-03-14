"""Schema per landing_generator."""
from typing import List, Optional, Dict
from pydantic import BaseModel
from uuid import UUID


class LandingRequest(BaseModel):
    slug: str                       # URL slug: "valutazione-brera-gen-x"
    offer_type: str
    zona: str
    audience_type: str
    headline: str
    subheadline: str = ""
    benefits: List[str] = []
    social_proof: Optional[str] = None     # es. "47 case vendute a Brera nel 2024"
    webhook_url: str                        # endpoint lead_manager
    utm_params: Dict[str, str] = {}
    primary_color: Optional[str] = None


class LandingResult(BaseModel):
    landing_id: str
    url: str
    slug: str
    offer_type: str
    zona: str
