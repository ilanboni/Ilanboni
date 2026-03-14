"""Campaign management routes."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from modules.campaign_generator.generator import CampaignGenerator
from modules.ads_copy_generator.generator import AdsCopyGenerator
from modules.offer_generator.generator import OfferGenerator
from config.milan_zones import MILAN_ZONES
from config.seller_segments import SELLER_SEGMENTS

router = APIRouter()
camp_gen = CampaignGenerator()
copy_gen = AdsCopyGenerator()
offer_gen = OfferGenerator()


class GenerateCampaignRequest(BaseModel):
    quartiere: str
    seller_segment: str
    budget: float = 15.0
    creative_angle: Optional[str] = None
    pattern_id: Optional[str] = None


class GenerateCopyRequest(BaseModel):
    quartiere: str
    seller_segment: str
    offer_name: str
    creative_angle: str
    n_hooks: int = 10


class ScoreAdRequest(BaseModel):
    hook: str
    primary_text: str
    headline: str
    seller_segment: str
    quartiere: str


@router.post("/generate")
def generate_campaign(req: GenerateCampaignRequest):
    """Genera una campagna completa (copy, offerta, landing, pubblici)."""
    if req.quartiere not in MILAN_ZONES:
        raise HTTPException(400, f"Quartiere '{req.quartiere}' non riconosciuto. Usa uno di: {list(MILAN_ZONES.keys())[:5]}...")
    if req.seller_segment not in SELLER_SEGMENTS:
        raise HTTPException(400, f"Segmento '{req.seller_segment}' non valido. Usa: {list(SELLER_SEGMENTS.keys())[:5]}...")

    result = camp_gen.generate_campaign_for_quartiere(
        quartiere=req.quartiere,
        seller_segment=req.seller_segment,
        budget=req.budget,
    )
    return result


@router.post("/generate/multi-zone")
def generate_multi_zone(zones: List[str], segment: str = "max_price", budget_per_zone: float = 10.0):
    """Genera campagne per più quartieri in batch."""
    unknown = [z for z in zones if z not in MILAN_ZONES]
    if unknown:
        raise HTTPException(400, f"Quartieri non riconosciuti: {unknown}")
    return camp_gen.generate_multi_zone_campaigns(zones, segment, budget_per_zone)


@router.post("/copy/generate")
def generate_copy(req: GenerateCopyRequest):
    """Genera solo il pacchetto copy per una campagna."""
    return copy_gen.generate_campaign_copy(
        quartiere=req.quartiere,
        seller_segment=req.seller_segment,
        offer_name=req.offer_name,
        creative_angle=req.creative_angle,
    )


@router.post("/copy/hooks")
def generate_hooks(quartiere: str, seller_segment: str, n: int = 10):
    """Genera N hook per fermare lo scroll."""
    return {"hooks": copy_gen.generate_hooks_batch(quartiere, seller_segment, n)}


@router.post("/copy/score")
def score_ad(req: ScoreAdRequest):
    """Valuta un ad prima del lancio (score 0-100)."""
    return copy_gen.score_ad(req.hook, req.primary_text, req.headline, req.seller_segment, req.quartiere)


@router.post("/copy/video-scripts")
def generate_video_scripts(quartiere: str, seller_segment: str, offer_name: str, n: int = 3):
    """Genera script video UGC/avatar."""
    return {"scripts": copy_gen.generate_video_scripts(quartiere, seller_segment, offer_name, n)}


@router.post("/offers/generate")
def generate_offers(quartiere: str, seller_segment: str, n: int = 5):
    """Genera offerte e lead magnet per una combinazione quartiere+segmento."""
    return {"offers": offer_gen.generate_offers_for_campaign(quartiere, seller_segment, n)}


@router.get("/zones")
def list_zones():
    """Lista tutti i quartieri supportati."""
    return {k: {"tier": v["tier"], "macro": v["macro"], "avg_price_sqm": v.get("avg_price_sqm")} for k, v in MILAN_ZONES.items()}


@router.get("/segments")
def list_segments():
    """Lista tutti i segmenti venditori."""
    return {k: {"label": v["label"], "problem": v["problem"], "cta": v["cta"]} for k, v in SELLER_SEGMENTS.items()}
