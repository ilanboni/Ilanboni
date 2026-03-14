"""Schema Input/Output per ads_copy_generator."""
from typing import List, Optional
from pydantic import BaseModel, Field
from marketing_ai.config.constants import AudienceType, OfferType


class AdsCopyRequest(BaseModel):
    audience_type: AudienceType
    offer_type: OfferType
    zona: str
    n_variants: int = Field(default=3, ge=1, le=10)
    tone: str = "professionale"         # professionale | urgente | empatico | diretto
    include_social_proof: bool = True
    property_avg_price_eur: Optional[int] = None
    competing_message: Optional[str] = None   # messaggio competitor da battere


class AdsCopyOutput(BaseModel):
    headline: str = Field(..., max_length=40)
    primary_text: str = Field(..., max_length=125)
    description: str = Field(default="", max_length=30)
    cta: str
    hook: str               # l'angolo psicologico usato
    unique_value_prop: str  # proposta di valore chiave


class AdsCopyBatch(BaseModel):
    """Output batch — N varianti per una richiesta."""
    request: AdsCopyRequest
    variants: List[AdsCopyOutput]
    generation_notes: Optional[str] = None
