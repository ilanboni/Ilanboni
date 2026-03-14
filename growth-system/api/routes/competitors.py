"""Competitor analysis routes."""
from fastapi import APIRouter
from typing import Optional
from modules.competitor_ad_analyzer.analyzer import CompetitorAdAnalyzer
from database.connection import get_db
from database.models import CompetitorAd, WinningPattern

router = APIRouter()
analyzer = CompetitorAdAnalyzer()


@router.post("/scan")
def scan_competitors(keywords: Optional[list[str]] = None, limit: int = 50):
    """Scansiona Meta Ad Library per ads competitor."""
    raw_ads = analyzer.fetch_from_meta_ad_library(keywords, limit)
    saved_ids = analyzer.save_competitor_ads(raw_ads)
    return {"fetched": len(raw_ads), "saved": len(saved_ids)}


@router.post("/identify-winners")
def identify_winners(min_active_days: int = 14):
    """Classifica ads probabilmente vincenti."""
    winners = analyzer.identify_winners(min_active_days)
    return {"winners_count": len(winners), "winners": [{"id": w.id, "name": w.competitor_name, "days": w.active_days} for w in winners[:10]]}


@router.post("/extract-patterns")
def extract_patterns():
    """Estrai pattern creativi dagli ads vincenti."""
    patterns = analyzer.extract_patterns()
    return {"patterns": patterns}


@router.post("/generate-inspired-copy")
def generate_inspired_copy(pattern_id: str, quartiere: str, seller_segment: str, offer_name: str):
    """Genera copy originale ispirato a un pattern competitor."""
    return analyzer.generate_inspired_copy(pattern_id, quartiere, seller_segment, offer_name)


@router.get("/ads")
def list_competitor_ads(is_winner: bool = False, limit: int = 50):
    with get_db() as db:
        q = db.query(CompetitorAd)
        if is_winner:
            q = q.filter(CompetitorAd.is_probably_winner == True)
        ads = q.order_by(CompetitorAd.active_days.desc()).limit(limit).all()
        return [{"id": a.id, "competitor": a.competitor_name, "headline": a.headline, "days": a.active_days, "winner": a.is_probably_winner} for a in ads]


@router.get("/patterns")
def list_patterns(limit: int = 30):
    with get_db() as db:
        patterns = db.query(WinningPattern).order_by(WinningPattern.frequency_count.desc()).limit(limit).all()
        return [{"id": p.id, "type": p.pattern_type, "name": p.name, "description": p.description, "frequency": p.frequency_count} for p in patterns]
