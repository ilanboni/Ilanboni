"""Landing page routes."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from modules.landing_generator.generator import LandingGenerator
from modules.landing_optimizer.optimizer import LandingOptimizer
from database.connection import get_db
from database.models import LandingPage

router = APIRouter()
landing_gen = LandingGenerator()
optimizer = LandingOptimizer()


class CreateLandingRequest(BaseModel):
    quartiere: str
    seller_segment: str
    offer_id: str
    offer_name: str
    creative_angle: str  # valutazione | svendita | velocita | eredita
    ad_hook: Optional[str] = ""
    ad_promise: Optional[str] = ""
    deploy: bool = True


class ABTestRequest(BaseModel):
    landing_id: str
    element: str  # headline | cta | form | social_proof
    hypothesis: str
    variant_a_change: str
    variant_b_change: str
    variant_a_content: Optional[dict] = None
    variant_b_content: Optional[dict] = None


@router.post("/create")
def create_landing(req: CreateLandingRequest):
    """Crea una landing page completa e la deploya su Replit."""
    result = landing_gen.create_full_landing(
        quartiere=req.quartiere,
        seller_segment=req.seller_segment,
        offer_id=req.offer_id,
        offer_name=req.offer_name,
        creative_angle=req.creative_angle,
        ad_hook=req.ad_hook,
        ad_promise=req.ad_promise,
        deploy=req.deploy,
    )
    return result


@router.get("/")
def list_landings(status: Optional[str] = "active", limit: int = 20):
    """Lista landing pages."""
    with get_db() as db:
        q = db.query(LandingPage)
        if status:
            q = q.filter(LandingPage.status == status)
        pages = q.order_by(LandingPage.created_at.desc()).limit(limit).all()
        return [
            {
                "id": p.id,
                "name": p.name,
                "slug": p.slug,
                "url": p.replit_url,
                "quartiere": p.quartiere,
                "creative_angle": p.creative_angle,
                "visits": p.visits,
                "conversion_rate": p.conversion_rate,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in pages
        ]


@router.get("/{landing_id}/analyze")
def analyze_landing(landing_id: str):
    """Analizza performance e suggerisce ottimizzazioni."""
    return {"landing_id": landing_id, "suggestions": optimizer.analyze_and_suggest(landing_id)}


@router.post("/{landing_id}/ab-test")
def create_ab_test(landing_id: str, req: ABTestRequest):
    """Crea un A/B test sulla landing."""
    exp_id = optimizer.create_ab_test(
        landing_id=landing_id,
        element=req.element,
        hypothesis=req.hypothesis,
        variant_a_change=req.variant_a_change,
        variant_b_change=req.variant_b_change,
        variant_a_content=req.variant_a_content,
        variant_b_content=req.variant_b_content,
    )
    return {"experiment_id": exp_id}


@router.post("/{landing_variant_id}/visit")
def record_visit(landing_variant_id: str):
    """Traccia una visita alla landing (chiamato dal JS della landing)."""
    optimizer.record_visit(landing_variant_id)
    return {"ok": True}


@router.post("/{landing_variant_id}/convert")
def record_conversion(landing_variant_id: str):
    """Traccia una conversione (form submit)."""
    optimizer.record_conversion(landing_variant_id)
    return {"ok": True}
