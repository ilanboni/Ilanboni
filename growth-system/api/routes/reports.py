"""Reports routes."""
from fastapi import APIRouter, Query
from modules.reporting.reporter import Reporter

router = APIRouter()
reporter = Reporter()


@router.get("/dashboard")
def dashboard(period_days: int = Query(7, ge=1, le=90)):
    """Report completo per il dashboard."""
    return reporter.full_dashboard_report(period_days)


@router.get("/campaigns")
def campaigns_report(period_days: int = 7):
    return reporter.campaigns_summary(period_days)


@router.get("/leads")
def leads_report(period_days: int = 7):
    return reporter.leads_summary(period_days)


@router.get("/signals")
def signals_report():
    return reporter.signals_summary()


@router.get("/top-performers")
def top_performers(n: int = 5):
    return {"top_ads": reporter.top_performers(n)}


@router.get("/worst-performers")
def worst_performers(n: int = 5):
    return {"worst_ads": reporter.worst_performers(n)}


@router.get("/learning-log")
def learning_log(period_days: int = 30):
    return reporter.learning_log(period_days)
