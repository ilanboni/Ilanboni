"""
Entry point del sistema AI Marketing Automation.
Inizializza tutti i moduli, registra i job e avvia il loop.
"""
import asyncio
import logging
import signal
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

from marketing_ai.config.settings import settings
from marketing_ai.core.database import Database
from marketing_ai.core.event_bus import event_bus
from marketing_ai.core.api_clients.meta_ads_client import MetaAdsClient
from marketing_ai.modules.ads_copy_generator.generator import AdsCopyGenerator
from marketing_ai.modules.landing_generator.generator import LandingGenerator
from marketing_ai.modules.competitor_ad_analyzer.analyzer import CompetitorAdAnalyzer
from marketing_ai.modules.imminent_sale_signal_analyzer.analyzer import ImminentSaleSignalAnalyzer
from marketing_ai.modules.analytics_collector.collector import AnalyticsCollector
from marketing_ai.modules.decision_engine.engine import DecisionEngine
from marketing_ai.modules.lead_manager.manager import LeadManager
from marketing_ai.modules.campaign_generator.generator import CampaignGenerator
from marketing_ai.modules.experiment_manager.manager import ExperimentManager
from marketing_ai.modules.scheduler.jobs import register_all_jobs

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s"
)
logger = logging.getLogger("main")


async def build_app() -> dict:
    """Costruisce e inizializza tutti i componenti del sistema."""

    # ── Database ─────────────────────────────────────────────────────────────
    db = Database(settings.DATABASE_URL)
    await db.create_tables()

    # ── API Clients ──────────────────────────────────────────────────────────
    meta_client = MetaAdsClient(
        app_id=settings.META_APP_ID,
        app_secret=settings.META_APP_SECRET,
        access_token=settings.META_ACCESS_TOKEN,
        ad_account_id=settings.META_AD_ACCOUNT_ID,
        api_version=settings.META_API_VERSION,
    )

    # ── Moduli ───────────────────────────────────────────────────────────────
    modules = {
        "ads_copy_generator":             AdsCopyGenerator(db, event_bus, settings),
        "landing_generator":              LandingGenerator(db, event_bus, settings),
        "competitor_ad_analyzer":         CompetitorAdAnalyzer(db, event_bus, settings, meta_client),
        "imminent_sale_signal_analyzer":  ImminentSaleSignalAnalyzer(db, event_bus, settings),
        "analytics_collector":            AnalyticsCollector(db, event_bus, settings, meta_client),
        "decision_engine":                DecisionEngine(db, event_bus, settings),
        "lead_manager":                   LeadManager(db, event_bus, settings),
        "campaign_generator":             CampaignGenerator(db, event_bus, settings, meta_client),
        "experiment_manager":             ExperimentManager(db, event_bus, settings),
    }

    # Inizializza tutti i moduli
    for name, module in modules.items():
        await module.initialize()
        logger.info(f"  ✓ {name}")

    return {"db": db, "meta_client": meta_client, "modules": modules}


async def main():
    logger.info("=" * 60)
    logger.info("AI Real Estate Marketing Automation — avvio sistema")
    logger.info("=" * 60)

    app = await build_app()
    modules = app["modules"]

    # ── Scheduler ────────────────────────────────────────────────────────────
    jobstores = {
        "default": SQLAlchemyJobStore(url=settings.DATABASE_URL.replace("postgresql+asyncpg", "postgresql"))
    }
    scheduler = AsyncIOScheduler(jobstores=jobstores, timezone="Europe/Rome")
    register_all_jobs(scheduler, modules)
    scheduler.start()
    logger.info(f"Scheduler avviato con {len(scheduler.get_jobs())} job")

    # ── Event Bus ────────────────────────────────────────────────────────────
    asyncio.create_task(event_bus.start())

    # ── Graceful shutdown ────────────────────────────────────────────────────
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def handle_shutdown():
        logger.info("Segnale shutdown ricevuto")
        stop_event.set()

    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, handle_shutdown)

    logger.info("Sistema operativo. In attesa di eventi...")
    await stop_event.wait()

    # Cleanup
    scheduler.shutdown(wait=False)
    await event_bus.stop()
    await app["meta_client"].close()
    await app["db"].dispose()
    logger.info("Sistema fermato correttamente.")


if __name__ == "__main__":
    asyncio.run(main())
