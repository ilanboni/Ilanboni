"""
Landing Optimizer
Analizza performance landing, propone/applica modifiche, gestisce A/B test.
"""
from datetime import datetime
from typing import Optional
from database.connection import get_db
from database.models import (
    LandingPage, LandingVariant, Experiment, ExperimentVariant,
    ExperimentStatus, OperationMode, DecisionLog
)
from config.settings import settings
from utils.logger import get_logger
from utils.audit import log_decision, log_audit

logger = get_logger("landing_optimizer")

# Soglie di ottimizzazione
MIN_VISITS_TO_OPTIMIZE = 200
LOW_CONVERSION_THRESHOLD = 0.02   # < 2% → landing ha problemi
GOOD_CONVERSION_THRESHOLD = 0.05  # > 5% → landing buona


class LandingOptimizer:

    def analyze_and_suggest(self, landing_id: str) -> list[dict]:
        """
        Analizza una landing page e restituisce lista di suggerimenti.
        NON applica nulla – solo Suggest Mode.
        """
        suggestions = []
        with get_db() as db:
            lp = db.query(LandingPage).filter(LandingPage.id == landing_id).first()
            if not lp:
                return suggestions

            visits = lp.visits or 0
            submits = lp.form_submits or 0
            conv_rate = lp.conversion_rate or (submits / visits if visits > 0 else 0)
            form_starts = lp.form_starts or 0

            if visits < MIN_VISITS_TO_OPTIMIZE:
                suggestions.append({
                    "type": "info",
                    "message": f"Dati insufficienti: {visits} visite (min {MIN_VISITS_TO_OPTIMIZE})",
                    "action": "wait",
                })
                return suggestions

            # Diagnosi conversion rate
            if conv_rate < LOW_CONVERSION_THRESHOLD:
                suggestions.extend(self._diagnose_low_conversion(lp, form_starts, visits, submits, conv_rate))

            # Diagnosi form abandonment
            form_start_rate = form_starts / visits if visits > 0 else 0
            form_completion_rate = submits / form_starts if form_starts > 0 else 0
            if form_start_rate > 0.1 and form_completion_rate < 0.5:
                suggestions.append({
                    "type": "test",
                    "element": "form",
                    "hypothesis": "Form troppo lungo o complesso causa abbandono",
                    "action": "reduce_form_fields",
                    "current": f"{form_completion_rate:.0%} completion",
                    "target": "> 70% completion",
                })

        return suggestions

    def _diagnose_low_conversion(self, lp, form_starts, visits, submits, conv_rate) -> list[dict]:
        suggestions = []
        form_start_rate = form_starts / visits if visits > 0 else 0

        if form_start_rate < 0.05:
            # Nessuno arriva al form → problema di fiducia o messaggio
            suggestions.append({
                "type": "test",
                "element": "headline",
                "hypothesis": "La headline non è abbastanza convincente o non è coerente con l'ad",
                "action": "ab_test_headline",
                "priority": "high",
            })
            suggestions.append({
                "type": "test",
                "element": "hero_cta",
                "hypothesis": "La CTA principale non è visibile o abbastanza persuasiva",
                "action": "ab_test_cta",
                "priority": "high",
            })
        else:
            # Arrivano al form ma non completano → problema del form
            suggestions.append({
                "type": "test",
                "element": "form",
                "hypothesis": "Il form chiede troppi dati o la promessa non giustifica i dati richiesti",
                "action": "reduce_form_to_name_phone",
                "priority": "high",
            })

        if conv_rate < 0.01:
            suggestions.append({
                "type": "test",
                "element": "social_proof",
                "hypothesis": "Mancanza di prova sociale blocca la conversione",
                "action": "add_testimonials_above_fold",
                "priority": "medium",
            })

        return suggestions

    def create_ab_test(
        self,
        landing_id: str,
        element: str,
        hypothesis: str,
        variant_a_change: str,
        variant_b_change: str,
        variant_a_content: dict = None,
        variant_b_content: dict = None,
        metric_target: str = "conversion_rate",
    ) -> str:
        """Crea un esperimento A/B sulla landing."""
        with get_db() as db:
            lp = db.query(LandingPage).filter(LandingPage.id == landing_id).first()
            if not lp:
                raise ValueError(f"Landing {landing_id} not found")

            # Create experiment
            exp = Experiment(
                name=f"AB/{lp.slug}/{element}/{datetime.utcnow().strftime('%Y%m%d')}",
                description=f"Test {element} su {lp.name}",
                hypothesis=hypothesis,
                element_type=element,
                metric_target=metric_target,
                status=ExperimentStatus.DRAFT,
            )
            db.add(exp)
            db.flush()

            # Variant A (control)
            var_a = LandingVariant(
                landing_page_id=landing_id,
                variant_label="A",
                name=f"{lp.name} – Variante A (controllo)",
                status="active",
                changed_element=element,
                change_description=variant_a_change,
                hypothesis=hypothesis,
                headline_override=variant_a_content.get("headline") if variant_a_content else None,
                cta_override=variant_a_content.get("cta") if variant_a_content else None,
                form_fields_override=variant_a_content.get("form_fields") if variant_a_content else None,
            )
            db.add(var_a)
            db.flush()

            # Variant B (challenger)
            var_b = LandingVariant(
                landing_page_id=landing_id,
                variant_label="B",
                name=f"{lp.name} – Variante B",
                status="active",
                changed_element=element,
                change_description=variant_b_change,
                hypothesis=hypothesis,
                headline_override=variant_b_content.get("headline") if variant_b_content else None,
                cta_override=variant_b_content.get("cta") if variant_b_content else None,
                form_fields_override=variant_b_content.get("form_fields") if variant_b_content else None,
            )
            db.add(var_b)
            db.flush()

            # Link variants to experiment
            ev_a = ExperimentVariant(experiment_id=exp.id, landing_variant_id=var_a.id, label="A", is_control=True)
            ev_b = ExperimentVariant(experiment_id=exp.id, landing_variant_id=var_b.id, label="B", is_control=False)
            db.add(ev_a)
            db.add(ev_b)
            exp_id = exp.id

        log_audit("create_ab_test", "experiment", exp_id, details={"element": element, "hypothesis": hypothesis})
        logger.info("ab_test_created", experiment_id=exp_id, element=element)
        return exp_id

    def start_experiment(self, experiment_id: str):
        with get_db() as db:
            exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
            if exp and exp.status == ExperimentStatus.DRAFT:
                exp.status = ExperimentStatus.RUNNING
                exp.started_at = datetime.utcnow()
        log_audit("start_experiment", "experiment", experiment_id)

    def evaluate_experiment(self, experiment_id: str) -> dict:
        """
        Valuta se un esperimento ha raggiunto significatività statistica.
        Usa test chi-quadro semplificato.
        """
        from scipy import stats
        with get_db() as db:
            exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
            if not exp or exp.status != ExperimentStatus.RUNNING:
                return {"status": "not_running"}

            variants = db.query(ExperimentVariant).filter(ExperimentVariant.experiment_id == experiment_id).all()
            if len(variants) < 2:
                return {"status": "insufficient_variants"}

            v_a = next((v for v in variants if v.is_control), None)
            v_b = next((v for v in variants if not v.is_control), None)

            if not v_a or not v_b:
                return {"status": "variants_missing"}

            # Chi-square test
            obs_a = [v_a.conversions or 0, (v_a.impressions or 0) - (v_a.conversions or 0)]
            obs_b = [v_b.conversions or 0, (v_b.impressions or 0) - (v_b.conversions or 0)]

            if sum(obs_a) < 50 or sum(obs_b) < 50:
                return {
                    "status": "insufficient_data",
                    "variant_a_conversions": obs_a[0],
                    "variant_b_conversions": obs_b[0],
                }

            try:
                chi2, p_value, _, _ = stats.chi2_contingency([obs_a, obs_b])
                is_significant = p_value < (1 - exp.confidence_threshold)
            except Exception:
                p_value = 1.0
                is_significant = False

            conv_a = v_a.conversions / v_a.impressions if v_a.impressions else 0
            conv_b = v_b.conversions / v_b.impressions if v_b.impressions else 0
            lift = ((conv_b - conv_a) / conv_a * 100) if conv_a > 0 else 0

            result = {
                "status": "significant" if is_significant else "running",
                "p_value": round(p_value, 4),
                "confidence": round((1 - p_value) * 100, 1),
                "variant_a_conv_rate": round(conv_a * 100, 2),
                "variant_b_conv_rate": round(conv_b * 100, 2),
                "lift_pct": round(lift, 1),
                "winner": "B" if (is_significant and conv_b > conv_a) else ("A" if is_significant else "none"),
                "recommendation": self._get_recommendation(is_significant, lift, v_a, v_b),
            }

            if is_significant:
                winner_id = v_b.id if conv_b > conv_a else v_a.id
                exp.winner_variant_id = winner_id
                exp.conclusion_notes = f"Winner: {'B' if conv_b > conv_a else 'A'} | Lift: {lift:.1f}% | p={p_value:.4f}"
                exp.status = ExperimentStatus.CONCLUDED
                exp.concluded_at = datetime.utcnow()

                decision_id = log_decision(
                    mode=settings.OPERATION_MODE,
                    action_type="conclude_ab_test",
                    entity_type="experiment",
                    entity_id=experiment_id,
                    entity_name=exp.name,
                    hypothesis=exp.hypothesis,
                    reasoning=exp.conclusion_notes,
                    old_value={"variant": "A", "conv_rate": conv_a},
                    new_value={"variant": "B" if conv_b > conv_a else "A", "conv_rate": max(conv_a, conv_b)},
                    applied=False,
                )
                result["decision_id"] = decision_id

        return result

    def _get_recommendation(self, is_significant: bool, lift: float, v_a, v_b) -> str:
        if not is_significant:
            return "Continua il test: dati insufficienti per concludere."
        if lift > 10:
            return f"Applica Variante B: miglioramento del {lift:.1f}%."
        elif lift > 0:
            return f"Variante B leggermente migliore (+{lift:.1f}%). Valuta se applicare."
        else:
            return f"Mantieni Variante A: Variante B peggiora del {abs(lift):.1f}%."

    def record_visit(self, landing_variant_id: str):
        with get_db() as db:
            v = db.query(LandingVariant).filter(LandingVariant.id == landing_variant_id).first()
            if v:
                v.visits = (v.visits or 0) + 1
            # Also update parent
            if v and v.landing_page_id:
                lp = db.query(LandingPage).filter(LandingPage.id == v.landing_page_id).first()
                if lp:
                    lp.visits = (lp.visits or 0) + 1

    def record_conversion(self, landing_variant_id: str):
        with get_db() as db:
            v = db.query(LandingVariant).filter(LandingVariant.id == landing_variant_id).first()
            if v:
                v.form_submits = (v.form_submits or 0) + 1
                v.conversion_rate = v.form_submits / v.visits if v.visits else 0
            if v and v.landing_page_id:
                lp = db.query(LandingPage).filter(LandingPage.id == v.landing_page_id).first()
                if lp:
                    lp.form_submits = (lp.form_submits or 0) + 1
                    lp.conversion_rate = lp.form_submits / lp.visits if lp.visits else 0
