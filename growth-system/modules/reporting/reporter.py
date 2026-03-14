"""
Reporter
Genera report dettagliati: performance, lead quality, diagnosi, learning log.
"""
from datetime import datetime, timedelta
from database.connection import get_db
from database.models import (
    Campaign, Ad, Lead, SaleSignal, WinningPattern,
    DecisionLog, AuditTrail, Experiment, LeadStatus, LeadQuality
)
from config.settings import settings
from utils.logger import get_logger

logger = get_logger("reporter")


class Reporter:

    def full_dashboard_report(self, period_days: int = 7) -> dict:
        """Report completo: tutte le metriche in un'unica chiamata."""
        return {
            "period_days": period_days,
            "generated_at": datetime.utcnow().isoformat(),
            "campaigns": self.campaigns_summary(period_days),
            "leads": self.leads_summary(period_days),
            "signals": self.signals_summary(),
            "experiments": self.experiments_summary(),
            "decisions": self.decisions_summary(period_days),
            "top_performers": self.top_performers(),
            "worst_performers": self.worst_performers(),
            "learning_log": self.learning_log(period_days),
        }

    def campaigns_summary(self, period_days: int = 7) -> dict:
        with get_db() as db:
            campaigns = db.query(Campaign).filter(Campaign.status == "active").all()
            total_spend = sum(c.total_spent or 0 for c in campaigns)
            total_leads = sum(c.leads_count or 0 for c in campaigns)
            total_impressions = sum(c.impressions or 0 for c in campaigns)
            avg_cpl = total_spend / total_leads if total_leads else 0
            avg_ctr = sum(c.ctr or 0 for c in campaigns) / len(campaigns) if campaigns else 0

            by_quartiere = {}
            by_segment = {}
            for c in campaigns:
                q = c.quartiere or "unknown"
                s = str(c.seller_segment) if c.seller_segment else "unknown"
                by_quartiere.setdefault(q, {"spend": 0, "leads": 0})
                by_quartiere[q]["spend"] += c.total_spent or 0
                by_quartiere[q]["leads"] += c.leads_count or 0
                by_segment.setdefault(s, {"spend": 0, "leads": 0})
                by_segment[s]["spend"] += c.total_spent or 0
                by_segment[s]["leads"] += c.leads_count or 0

        return {
            "active_count": len(campaigns),
            "total_spend": round(total_spend, 2),
            "total_leads": total_leads,
            "total_impressions": total_impressions,
            "avg_cpl": round(avg_cpl, 2),
            "avg_ctr": round(avg_ctr, 2),
            "by_quartiere": by_quartiere,
            "by_segment": by_segment,
        }

    def leads_summary(self, period_days: int = 7) -> dict:
        cutoff = datetime.utcnow() - timedelta(days=period_days)
        with get_db() as db:
            leads = db.query(Lead).filter(Lead.created_at >= cutoff).all()

        total = len(leads)
        hot = sum(1 for l in leads if l.quality == LeadQuality.HOT)
        warm = sum(1 for l in leads if l.quality == LeadQuality.WARM)
        cold = sum(1 for l in leads if l.quality == LeadQuality.COLD)
        signal_derived = sum(1 for l in leads if l.is_signal_derived)
        avg_score = sum(l.lead_score or 0 for l in leads) / total if total else 0

        by_status = {}
        by_quartiere = {}
        by_segment = {}
        for l in leads:
            status = str(l.status) if l.status else "unknown"
            q = l.quartiere or "unknown"
            s = str(l.seller_segment) if l.seller_segment else "unknown"
            by_status[status] = by_status.get(status, 0) + 1
            by_quartiere[q] = by_quartiere.get(q, 0) + 1
            by_segment[s] = by_segment.get(s, 0) + 1

        return {
            "total": total,
            "hot": hot,
            "warm": warm,
            "cold": cold,
            "signal_derived": signal_derived,
            "avg_score": round(avg_score, 1),
            "by_status": by_status,
            "by_quartiere": dict(sorted(by_quartiere.items(), key=lambda x: x[1], reverse=True)),
            "by_segment": dict(sorted(by_segment.items(), key=lambda x: x[1], reverse=True)),
        }

    def signals_summary(self) -> dict:
        with get_db() as db:
            signals = db.query(SaleSignal).filter(SaleSignal.is_active == True).all()
        total = len(signals)
        high_prob = sum(1 for s in signals if s.probability_score >= 0.7)
        contacted = sum(1 for s in signals if s.contacted)
        by_type = {}
        by_zone = {}
        for s in signals:
            by_type[s.signal_type] = by_type.get(s.signal_type, 0) + 1
            by_zone[s.quartiere] = by_zone.get(s.quartiere, 0) + 1
        return {
            "total": total,
            "high_probability": high_prob,
            "contacted": contacted,
            "untouched": total - contacted,
            "by_type": by_type,
            "by_zone": dict(sorted(by_zone.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def experiments_summary(self) -> dict:
        with get_db() as db:
            from database.models import ExperimentStatus
            all_exp = db.query(Experiment).all()
            running = sum(1 for e in all_exp if e.status == ExperimentStatus.RUNNING)
            concluded = sum(1 for e in all_exp if e.status == ExperimentStatus.CONCLUDED)
            winners = [e for e in all_exp if e.winner_variant_id and e.status == ExperimentStatus.CONCLUDED]
        return {
            "total": len(all_exp),
            "running": running,
            "concluded": concluded,
            "winners_found": len(winners),
            "recent_winners": [{"name": e.name, "notes": e.conclusion_notes} for e in winners[-3:]],
        }

    def decisions_summary(self, period_days: int = 7) -> dict:
        cutoff = datetime.utcnow() - timedelta(days=period_days)
        with get_db() as db:
            decisions = db.query(DecisionLog).filter(DecisionLog.created_at >= cutoff).all()
        total = len(decisions)
        applied = sum(1 for d in decisions if d.applied)
        reverted = sum(1 for d in decisions if d.reverted)
        pending = sum(1 for d in decisions if not d.applied and not d.reverted)
        by_action = {}
        for d in decisions:
            by_action[d.action_type] = by_action.get(d.action_type, 0) + 1
        return {
            "total": total,
            "applied": applied,
            "reverted": reverted,
            "pending": pending,
            "by_action": by_action,
        }

    def top_performers(self, n: int = 5) -> list[dict]:
        """Top N ads per CTR."""
        with get_db() as db:
            ads = db.query(Ad).filter(
                Ad.status == "active",
                Ad.ctr.isnot(None),
                Ad.impressions >= 500,
            ).order_by(Ad.ctr.desc()).limit(n).all()
            return [
                {
                    "id": a.id,
                    "name": a.name,
                    "hook": a.hook,
                    "ctr": a.ctr,
                    "cpl": a.cpl,
                    "leads": a.leads_count,
                    "quartiere": a.quartiere,
                    "segment": str(a.seller_segment) if a.seller_segment else None,
                }
                for a in ads
            ]

    def worst_performers(self, n: int = 5) -> list[dict]:
        """Bottom N ads per CTR (candidati alla pausa)."""
        with get_db() as db:
            ads = db.query(Ad).filter(
                Ad.status == "active",
                Ad.ctr.isnot(None),
                Ad.impressions >= settings.AUTO_MIN_IMPRESSIONS_TO_ACT,
            ).order_by(Ad.ctr.asc()).limit(n).all()
            return [{"id": a.id, "name": a.name, "ctr": a.ctr, "impressions": a.impressions} for a in ads]

    def learning_log(self, period_days: int = 30) -> dict:
        """
        Log di apprendimento: pattern interni identificati dalle performance reali.
        Usato per migliorare le prossime campagne.
        """
        with get_db() as db:
            # Top hooks interni
            top_ads = db.query(Ad).filter(
                Ad.ctr >= 2.0,
                Ad.impressions >= 1000,
            ).order_by(Ad.ctr.desc()).limit(10).all()

            # Pattern vincenti interni
            internal_patterns = db.query(WinningPattern).filter(
                WinningPattern.is_internal == True
            ).order_by(WinningPattern.frequency_count.desc()).limit(10).all()

        return {
            "top_hooks": [{"hook": a.hook, "ctr": a.ctr, "segment": str(a.seller_segment)} for a in top_ads if a.hook],
            "top_creative_angles": self._get_top_angles(top_ads),
            "internal_patterns_count": len(internal_patterns),
            "learning_note": "Il sistema usa questi pattern per generare automaticamente le nuove campagne.",
        }

    def _get_top_angles(self, ads: list) -> list[dict]:
        angle_perf = {}
        for a in ads:
            angle = a.creative_angle or "unknown"
            if angle not in angle_perf:
                angle_perf[angle] = {"ctr_sum": 0, "count": 0}
            angle_perf[angle]["ctr_sum"] += a.ctr or 0
            angle_perf[angle]["count"] += 1
        return sorted(
            [{"angle": k, "avg_ctr": v["ctr_sum"] / v["count"]} for k, v in angle_perf.items() if v["count"] > 0],
            key=lambda x: x["avg_ctr"],
            reverse=True,
        )
