"""
Calcolo significatività statistica per A/B test (test Z su proporzioni).
"""
import math
from typing import Optional, Tuple

from marketing_ai.core.models.experiment import Experiment, ExperimentResult


class StatisticalEngine:
    """
    Test Z a due code su proporzioni (tasso di conversione = leads/impressioni).
    Uso standard nel marketing digitale.
    """

    def evaluate(self, exp: Experiment) -> ExperimentResult:
        if len(exp.variants) < 2:
            return ExperimentResult(
                experiment_id=exp.id,
                has_winner=False,
                recommendation="Esperimento ha meno di 2 varianti",
            )

        # Controlla volume minimo
        for v in exp.variants:
            if v.impressions < exp.min_impressions_per_variant:
                return ExperimentResult(
                    experiment_id=exp.id,
                    has_winner=False,
                    recommendation=f"Volume insufficiente: {v.name} ha {v.impressions} impressioni (min {exp.min_impressions_per_variant})",
                )

        # Trova miglior e peggior variante per CPL
        control = exp.variants[0]
        variants_by_cpl = sorted(
            [v for v in exp.variants if v.leads > 0],
            key=lambda v: v.cpl or float("inf")
        )

        if not variants_by_cpl:
            return ExperimentResult(
                experiment_id=exp.id,
                has_winner=False,
                recommendation="Nessuna variante ha ancora lead",
            )

        best = variants_by_cpl[0]
        second = variants_by_cpl[1] if len(variants_by_cpl) > 1 else None

        if not second:
            return ExperimentResult(
                experiment_id=exp.id,
                has_winner=False,
                recommendation="Solo una variante ha lead",
            )

        # Test Z su conversion rate (leads/impressioni)
        cr_best = best.leads / best.impressions
        cr_second = second.leads / second.impressions

        if cr_best == cr_second:
            return ExperimentResult(
                experiment_id=exp.id,
                has_winner=False,
                recommendation="Tassi di conversione identici",
            )

        z_score, p_value = self._z_test(
            n1=best.impressions, c1=best.leads,
            n2=second.impressions, c2=second.leads,
        )

        confidence = 1 - p_value
        has_winner = confidence >= exp.significance_threshold

        improvement_pct = None
        if second.cpl and best.cpl:
            improvement_pct = ((second.cpl - best.cpl) / second.cpl) * 100

        return ExperimentResult(
            experiment_id=exp.id,
            has_winner=has_winner,
            winner_variant_id=best.id if has_winner else None,
            confidence=confidence if has_winner else None,
            improvement_pct=improvement_pct,
            recommendation=(
                f"Vincitore: {best.name} con {confidence:.1%} confidenza. "
                f"CPL €{best.cpl:.2f} vs €{second.cpl:.2f} (-{improvement_pct:.1f}%)"
                if has_winner else
                f"Nessun vincitore con {confidence:.1%} confidenza (soglia: {exp.significance_threshold:.0%}). "
                f"Continua il test."
            ),
            statistical_summary={
                "z_score": z_score,
                "p_value": p_value,
                "confidence": confidence,
                "best_variant": best.name,
                "best_cpl": best.cpl,
                "variants": [{"name": v.name, "leads": v.leads, "cpl": v.cpl} for v in exp.variants],
            }
        )

    def _z_test(self, n1: int, c1: int, n2: int, c2: int) -> Tuple[float, float]:
        """Test Z per differenza di proporzioni."""
        p1 = c1 / n1
        p2 = c2 / n2
        p_pool = (c1 + c2) / (n1 + n2)
        se = math.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
        if se == 0:
            return 0.0, 1.0
        z = (p1 - p2) / se
        # Approssimazione p-value (distribuzione normale standard)
        p_value = 2 * (1 - self._normal_cdf(abs(z)))
        return z, p_value

    def _normal_cdf(self, z: float) -> float:
        """CDF della distribuzione normale standard (approssimazione Abramowitz & Stegun)."""
        t = 1.0 / (1.0 + 0.2316419 * abs(z))
        d = 0.3989423 * math.exp(-z * z / 2)
        p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.7814779 + t * (-1.8212560 + t * 1.3302744))))
        return 1 - p if z > 0 else p
