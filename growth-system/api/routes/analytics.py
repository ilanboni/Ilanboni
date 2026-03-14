"""Analytics routes."""
from fastapi import APIRouter, Query
from modules.analytics_collector.collector import AnalyticsCollector

router = APIRouter()
collector = AnalyticsCollector()


@router.post("/collect/campaigns")
def collect_campaigns(date_preset: str = "last_7d"):
    collector.collect_all_campaigns(date_preset)
    return {"status": "collected"}


@router.post("/collect/ads")
def collect_ads(date_preset: str = "last_7d"):
    collector.collect_all_ads(date_preset)
    return {"status": "collected"}


@router.get("/diagnose/{campaign_id}")
def diagnose_campaign(campaign_id: str):
    return collector.diagnose_campaign(campaign_id)


@router.get("/performance-report")
def performance_report(period_days: int = Query(7, ge=1, le=90)):
    return collector.generate_performance_report(period_days)
