"""
Growth Scheduler
Orchestratore di tutti i cicli automatici del sistema.
Usa APScheduler per eseguire job a intervalli configurabili.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
from config.settings import settings
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("scheduler")


class GrowthScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler(timezone="Europe/Rome")
        self._registered = False

    def start(self):
        """Avvia lo scheduler con tutti i job configurati."""
        if not self._registered:
            self._register_jobs()
            self._registered = True
        self.scheduler.start()
        logger.info("scheduler_started", mode=settings.OPERATION_MODE)

    def stop(self):
        self.scheduler.shutdown(wait=False)
        logger.info("scheduler_stopped")

    def _register_jobs(self):
        # ---- Raccolta analytics Meta (ogni 30 min)
        self.scheduler.add_job(
            func=self._job_collect_analytics,
            trigger=IntervalTrigger(minutes=settings.ANALYTICS_PULL_INTERVAL_MINUTES),
            id="collect_analytics",
            name="Collect Meta Analytics",
            replace_existing=True,
            misfire_grace_time=300,
        )

        # ---- Ciclo di ottimizzazione (ogni N minuti configurabili)
        self.scheduler.add_job(
            func=self._job_optimization_cycle,
            trigger=IntervalTrigger(minutes=settings.SCHEDULER_INTERVAL_MINUTES),
            id="optimization_cycle",
            name="Decision Engine Optimization Cycle",
            replace_existing=True,
            misfire_grace_time=300,
        )

        # ---- Analisi competitor (ogni 24h)
        self.scheduler.add_job(
            func=self._job_competitor_scan,
            trigger=IntervalTrigger(hours=settings.COMPETITOR_SCAN_INTERVAL_HOURS),
            id="competitor_scan",
            name="Competitor Ad Library Scan",
            replace_existing=True,
        )

        # ---- Scansione segnali vendita (ogni 48h)
        self.scheduler.add_job(
            func=self._job_signal_scan,
            trigger=IntervalTrigger(hours=settings.SIGNAL_SCAN_INTERVAL_HOURS),
            id="signal_scan",
            name="Imminent Sale Signal Scan",
            replace_existing=True,
        )

        # ---- Report giornaliero (ore 08:00 Milano)
        self.scheduler.add_job(
            func=self._job_daily_report,
            trigger=CronTrigger(hour=8, minute=0, timezone="Europe/Rome"),
            id="daily_report",
            name="Daily Performance Report",
            replace_existing=True,
        )

        # ---- Valutazione esperimenti A/B (ogni ora)
        self.scheduler.add_job(
            func=self._job_evaluate_experiments,
            trigger=IntervalTrigger(hours=1),
            id="evaluate_experiments",
            name="Evaluate A/B Experiments",
            replace_existing=True,
        )

        logger.info("scheduler_jobs_registered", job_count=len(self.scheduler.get_jobs()))

    # -----------------------------------------------------------------------
    # Job functions
    # -----------------------------------------------------------------------

    def _job_collect_analytics(self):
        try:
            from modules.analytics_collector.collector import AnalyticsCollector
            collector = AnalyticsCollector()
            collector.collect_all_campaigns()
            collector.collect_all_ads()
            log_audit("job_collect_analytics", details={"status": "completed"})
        except Exception as e:
            logger.error("job_collect_analytics_error", error=str(e))

    def _job_optimization_cycle(self):
        try:
            from modules.decision_engine.engine import DecisionEngine
            engine = DecisionEngine()
            actions = engine.run_optimization_cycle()
            log_audit("job_optimization_cycle", details={"actions": len(actions)})
        except Exception as e:
            logger.error("job_optimization_cycle_error", error=str(e))

    def _job_competitor_scan(self):
        try:
            from modules.competitor_ad_analyzer.analyzer import CompetitorAdAnalyzer
            analyzer = CompetitorAdAnalyzer()
            raw_ads = analyzer.fetch_from_meta_ad_library()
            saved_ids = analyzer.save_competitor_ads(raw_ads)
            analyzer.identify_winners()
            log_audit("job_competitor_scan", details={"ads_found": len(saved_ids)})
        except Exception as e:
            logger.error("job_competitor_scan_error", error=str(e))

    def _job_signal_scan(self):
        try:
            from modules.imminent_sale_signal_analyzer.analyzer import ImminentSaleSignalAnalyzer
            analyzer = ImminentSaleSignalAnalyzer()
            result = analyzer.run_full_scan()
            log_audit("job_signal_scan", details=result)

            # Se ci sono zone con molti segnali, suggerisci campagne
            from config.settings import settings
            for zone, data in result.get("by_zone", {}).items():
                if data.get("signals_found", 0) >= 3:
                    logger.info("high_signal_zone", zone=zone, signals=data["signals_found"])
                    # TODO: trigger campaign suggestion per questa zona
        except Exception as e:
            logger.error("job_signal_scan_error", error=str(e))

    def _job_daily_report(self):
        try:
            from modules.analytics_collector.collector import AnalyticsCollector
            from utils.audit import notify_slack
            import asyncio
            collector = AnalyticsCollector()
            report = collector.generate_performance_report(period_days=1)
            summary = report.get("summary", {})
            msg = (
                f"📊 Report giornaliero Growth System\n"
                f"Lead: {summary.get('total_leads', 0)} | "
                f"CPL: €{summary.get('avg_cpl', 0):.2f} | "
                f"CTR medio: {summary.get('overall_ctr', 0):.2f}% | "
                f"Spesa: €{summary.get('total_spend', 0):.2f}"
            )
            asyncio.run(notify_slack(msg, "info"))
            log_audit("job_daily_report", details=summary)
        except Exception as e:
            logger.error("job_daily_report_error", error=str(e))

    def _job_evaluate_experiments(self):
        try:
            from modules.experiment_manager.manager import ExperimentManager
            mgr = ExperimentManager()
            results = mgr.run_evaluation_cycle()
            concluded = [r for r in results if r.get("status") == "significant"]
            if concluded:
                log_audit("experiments_concluded", details={"count": len(concluded)})
        except Exception as e:
            logger.error("job_evaluate_experiments_error", error=str(e))

    def get_status(self) -> dict:
        """Restituisce lo stato di tutti i job."""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            })
        return {
            "running": self.scheduler.running,
            "mode": settings.OPERATION_MODE,
            "jobs": jobs,
        }
