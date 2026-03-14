"""
Definizione di tutti i job schedulati del sistema.
Usa APScheduler con backend PostgreSQL per persistenza.
"""
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

logger = logging.getLogger(__name__)


def register_all_jobs(scheduler: AsyncIOScheduler, modules: dict) -> None:
    """
    Registra tutti i job schedulati.
    modules = dict con istanze di tutti i moduli.
    """

    # ── Raccolta analytics (ogni ora) ─────────────────────────────────────────
    scheduler.add_job(
        modules["analytics_collector"].collect_all,
        trigger="interval",
        minutes=60,
        id="analytics_collect",
        name="Collect Meta Ads Analytics",
        replace_existing=True,
        misfire_grace_time=300,
    )

    # ── Decision Engine (ogni 90 minuti) ─────────────────────────────────────
    scheduler.add_job(
        modules["decision_engine"].run,
        trigger="interval",
        minutes=90,
        id="decision_engine_run",
        name="Run Decision Engine",
        replace_existing=True,
        misfire_grace_time=600,
    )

    # ── Valutazione esperimenti (ogni 2 ore) ──────────────────────────────────
    scheduler.add_job(
        modules["experiment_manager"].evaluate_all_running,
        trigger="interval",
        hours=2,
        id="experiment_evaluate",
        name="Evaluate Running Experiments",
        replace_existing=True,
    )

    # ── Analisi competitor (giornaliero alle 06:00) ───────────────────────────
    scheduler.add_job(
        modules["competitor_ad_analyzer"].run_analysis,
        trigger="cron",
        hour=6,
        minute=0,
        id="competitor_analysis_daily",
        name="Daily Competitor Ad Analysis",
        replace_existing=True,
    )

    # ── Analisi segnali vendita (settimanale lunedì 07:00) ────────────────────
    scheduler.add_job(
        modules["imminent_sale_signal_analyzer"].analyze_all_zones,
        trigger="cron",
        day_of_week="mon",
        hour=7,
        minute=0,
        id="signal_analysis_weekly",
        name="Weekly Sale Signal Analysis",
        replace_existing=True,
    )

    # ── Report giornaliero (alle 08:00) ───────────────────────────────────────
    scheduler.add_job(
        modules["reporting"].generate_daily_report,
        trigger="cron",
        hour=8,
        minute=0,
        id="daily_report",
        name="Daily Performance Report",
        replace_existing=True,
    )

    # ── Report settimanale (lunedì 09:00) ─────────────────────────────────────
    scheduler.add_job(
        modules["reporting"].generate_weekly_report,
        trigger="cron",
        day_of_week="mon",
        hour=9,
        minute=0,
        id="weekly_report",
        name="Weekly Performance Report",
        replace_existing=True,
    )

    logger.info(f"Registered {len(scheduler.get_jobs())} scheduled jobs")
