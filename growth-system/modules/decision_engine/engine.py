"""
Decision Engine
Il cervello del sistema: analizza dati, decide azioni, le logga e opzionalmente le applica.

SUGGEST MODE: propone azioni → operatore approva → sistema applica
AUTO MODE:    applica automaticamente solo azioni sicure e reversibili
              con soglie configurabili
"""
from datetime import datetime
from typing import Optional
from database.connection import get_db
from database.models import Campaign, Ad, AdSet, DecisionLog, OperationMode
from config.settings import settings
from modules.analytics_collector.collector import AnalyticsCollector
from modules.ads_copy_generator.generator import AdsCopyGenerator
from utils.logger import get_logger
from utils.audit import log_decision, log_audit, notify_slack

logger = get_logger("decision_engine")
analytics = AnalyticsCollector()
copy_gen = AdsCopyGenerator()

# Azioni considerate sicure per Auto Mode
SAFE_AUTO_ACTIONS = {
    "pause_low_ctr_ad",
    "pause_high_cpl_ad",
    "increase_winner_budget_small",
    "generate_new_copy_variant",
    "create_ab_test",
}

# Azioni che richiedono sempre approvazione manuale
MANUAL_ONLY_ACTIONS = {
    "pause_campaign",
    "increase_budget_large",
    "change_targeting",
    "launch_new_campaign",
    "delete_entity",
}


class DecisionEngine:
    """
    Regole chiare per ogni decisione:
    1. Pausa ad → CTR < soglia AND impressioni > minimo
    2. Pausa ad → CPL > 2x media AND lead > minimo
    3. Aumenta budget vincitore → CPL < 0.8x media AND lead > soglia → max +20%
    4. Genera nuovi copy → Ad attivo > 14 giorni senza miglioramento
    5. Lancia campagna zona segnale → n segnali > soglia in quartiere specifico
    """

    def run_optimization_cycle(self) -> list[dict]:
        """
        Ciclo principale di ottimizzazione.
        Chiamato dallo scheduler ogni N minuti.
        Ritorna lista di azioni prese o suggerite.
        """
        actions = []
        logger.info("optimization_cycle_start", mode=settings.OPERATION_MODE)

        with get_db() as db:
            active_campaigns = db.query(Campaign).filter(Campaign.status == "active").all()
            campaign_ids = [c.id for c in active_campaigns]

        for campaign_id in campaign_ids:
            diagnosis = analytics.diagnose_campaign(campaign_id)
            campaign_actions = self._process_campaign_diagnosis(campaign_id, diagnosis)
            actions.extend(campaign_actions)

        # Check ads individuali
        ad_actions = self._check_individual_ads()
        actions.extend(ad_actions)

        logger.info("optimization_cycle_complete", actions_count=len(actions), mode=settings.OPERATION_MODE)
        return actions

    def _process_campaign_diagnosis(self, campaign_id: str, diagnosis: dict) -> list[dict]:
        actions = []
        if diagnosis.get("status") == "insufficient_data":
            return actions

        for issue in diagnosis.get("issues", []):
            action = self._decide_action_for_issue(campaign_id, issue, diagnosis)
            if action:
                actions.append(action)
        return actions

    def _decide_action_for_issue(self, campaign_id: str, issue: dict, diagnosis: dict) -> Optional[dict]:
        issue_type = issue.get("issue")
        metrics = diagnosis.get("metrics", {})

        if issue_type == "ctr_low":
            return self._handle_low_ctr(campaign_id, issue, metrics)

        elif issue_type == "ad_landing_mismatch":
            return self._handle_landing_mismatch(campaign_id, issue, metrics)

        elif issue_type == "cpl_high":
            return self._handle_high_cpl(campaign_id, issue, metrics)

        elif issue_type == "low_quality_leads_suspected":
            return self._handle_low_quality_leads(campaign_id, issue, metrics)

        return None

    def _handle_low_ctr(self, campaign_id: str, issue: dict, metrics: dict) -> dict:
        """CTR basso → genera nuovi hook e copy variants."""
        action_type = "generate_new_copy_variant"
        hypothesis = f"CTR {metrics.get('ctr', 0):.2f}% < {settings.AUTO_PAUSE_CTR_THRESHOLD}%: il creativo non performa. Generare varianti con hook diversi."
        reasoning = "Un CTR basso indica che l'ad non ferma lo scroll. La soluzione non è pausare ma testare un nuovo angolo creativo."

        decision_id = log_decision(
            mode=settings.OPERATION_MODE,
            action_type=action_type,
            entity_type="campaign",
            entity_id=campaign_id,
            entity_name=f"Campaign {campaign_id[:8]}",
            hypothesis=hypothesis,
            reasoning=reasoning,
            old_value={"ctr": metrics.get("ctr", 0)},
            new_value={"action": "generate_variants", "n_variants": 3},
            applied=False,
            triggered_by="optimization_cycle",
        )

        if settings.is_auto_mode and action_type in SAFE_AUTO_ACTIONS:
            self._apply_generate_copy_variants(campaign_id, n=3)
            return {"decision_id": decision_id, "applied": True, "action": action_type}

        return {"decision_id": decision_id, "applied": False, "action": action_type, "mode": "suggest"}

    def _handle_landing_mismatch(self, campaign_id: str, issue: dict, metrics: dict) -> dict:
        """CTR alto ma conv bassa → crea AB test landing."""
        hypothesis = "CTR buono ma conversione bassa: mismatch tra promessa dell'ad e contenuto della landing."
        reasoning = "Priorità: testare headline della landing per allinearla all'ad."

        decision_id = log_decision(
            mode=settings.OPERATION_MODE,
            action_type="create_ab_test",
            entity_type="campaign",
            entity_id=campaign_id,
            entity_name=f"Campaign {campaign_id[:8]}",
            hypothesis=hypothesis,
            reasoning=reasoning,
            applied=False,
            triggered_by="optimization_cycle",
        )
        return {"decision_id": decision_id, "applied": False, "action": "create_ab_test_landing", "priority": "high"}

    def _handle_high_cpl(self, campaign_id: str, issue: dict, metrics: dict) -> dict:
        """CPL troppo alto → suggerisce ottimizzazione targeting o offerta."""
        hypothesis = f"CPL €{metrics.get('cpl', 0):.2f} troppo alto rispetto alla reference. Verificare CPM e qualità del pubblico."
        reasoning = "CPL alto può dipendere da: pubblico troppo ristretto (CPM alto), copy poco convincente, offerta poco attrattiva."

        decision_id = log_decision(
            mode=settings.OPERATION_MODE,
            action_type="optimize_targeting",
            entity_type="campaign",
            entity_id=campaign_id,
            entity_name=f"Campaign {campaign_id[:8]}",
            hypothesis=hypothesis,
            reasoning=reasoning,
            old_value={"cpl": metrics.get("cpl", 0)},
            applied=False,
            triggered_by="optimization_cycle",
        )
        return {"decision_id": decision_id, "applied": False, "action": "suggest_targeting_change"}

    def _handle_low_quality_leads(self, campaign_id: str, issue: dict, metrics: dict) -> dict:
        """Lead economici ma qualità sospetta → aggiunge domanda qualificante."""
        hypothesis = "Lead molto economici spesso indicano targeting troppo broad o offerta troppo generica."
        reasoning = "Aggiungere una domanda qualificante nel form filtra chi non è proprietario."

        decision_id = log_decision(
            mode=settings.OPERATION_MODE,
            action_type="add_qualifying_question",
            entity_type="campaign",
            entity_id=campaign_id,
            entity_name=f"Campaign {campaign_id[:8]}",
            hypothesis=hypothesis,
            reasoning=reasoning,
            new_value={"add_field": "Sei proprietario dell'immobile? Sì/No"},
            applied=False,
            triggered_by="optimization_cycle",
        )
        return {"decision_id": decision_id, "applied": False, "action": "suggest_form_change"}

    def _check_individual_ads(self) -> list[dict]:
        """Controlla ogni ad individualmente per pausa o boost."""
        actions = []
        with get_db() as db:
            ads = db.query(Ad).filter(
                Ad.status == "active",
                Ad.impressions >= settings.AUTO_MIN_IMPRESSIONS_TO_ACT,
            ).all()

            for ad in ads:
                ctr = ad.ctr or 0
                cpl = ad.cpl or 0
                leads = ad.leads_count or 0

                # PAUSA: CTR basso
                if ctr < settings.AUTO_PAUSE_CTR_THRESHOLD and ad.impressions > settings.AUTO_MIN_IMPRESSIONS_TO_ACT:
                    action = self._decide_pause_ad(ad, reason="low_ctr", value=ctr)
                    if action:
                        actions.append(action)

                # PAUSA: CPL troppo alto
                elif cpl > 0 and leads > settings.AUTO_BUDGET_INCREASE_MIN_LEADS:
                    avg_cpl = self._get_avg_cpl()
                    if cpl > avg_cpl * settings.AUTO_PAUSE_CPL_MULTIPLIER:
                        action = self._decide_pause_ad(ad, reason="high_cpl", value=cpl)
                        if action:
                            actions.append(action)

                # BOOST: ad vincente
                elif leads >= settings.AUTO_BUDGET_INCREASE_MIN_LEADS and ctr > 2.5:
                    action = self._decide_boost_campaign(ad)
                    if action:
                        actions.append(action)

        return actions

    def _decide_pause_ad(self, ad: Ad, reason: str, value: float) -> Optional[dict]:
        hypothesis = f"Ad '{ad.name}' ha {reason}={value:.2f}. Soglia superata. Candidato alla pausa."
        reasoning = f"Con {ad.impressions} impressioni e {reason}={value:.2f} l'ad sta consumando budget senza risultati."

        decision_id = log_decision(
            mode=settings.OPERATION_MODE,
            action_type="pause_low_ctr_ad" if reason == "low_ctr" else "pause_high_cpl_ad",
            entity_type="ad",
            entity_id=ad.id,
            entity_name=ad.name or ad.id[:16],
            hypothesis=hypothesis,
            reasoning=reasoning,
            old_value={"status": "active", reason: value},
            new_value={"status": "paused"},
            applied=False,
            triggered_by="optimization_cycle",
        )

        action_type = "pause_low_ctr_ad" if reason == "low_ctr" else "pause_high_cpl_ad"
        if settings.is_auto_mode and action_type in SAFE_AUTO_ACTIONS:
            self._apply_pause_ad(ad.id)
            return {"decision_id": decision_id, "applied": True, "action": f"paused_ad_{ad.id[:8]}"}

        return {"decision_id": decision_id, "applied": False, "action": f"suggest_pause_ad_{ad.id[:8]}"}

    def _decide_boost_campaign(self, ad: Ad) -> Optional[dict]:
        """Aumenta budget campagna vincente del max consentito."""
        if not ad.campaign:
            return None

        campaign = ad.campaign
        if not campaign.daily_budget:
            return None

        increase_pct = min(settings.AUTO_BUDGET_INCREASE_MAX_PCT, 20)
        new_budget = campaign.daily_budget * (1 + increase_pct / 100)

        hypothesis = f"Campagna '{campaign.name}' ha un ad vincente con CTR {ad.ctr:.2f}%. Aumentare budget del {increase_pct}%."
        reasoning = f"Ad {ad.id[:8]} ha {ad.leads_count} lead con CTR buono. È il momento di scalare con incremento conservativo."

        decision_id = log_decision(
            mode=settings.OPERATION_MODE,
            action_type="increase_winner_budget_small",
            entity_type="campaign",
            entity_id=campaign.id,
            entity_name=campaign.name,
            hypothesis=hypothesis,
            reasoning=reasoning,
            old_value={"daily_budget": campaign.daily_budget},
            new_value={"daily_budget": round(new_budget, 2), "increase_pct": increase_pct},
            applied=False,
            triggered_by="optimization_cycle",
        )

        if settings.is_auto_mode and "increase_winner_budget_small" in SAFE_AUTO_ACTIONS:
            self._apply_budget_increase(campaign.id, new_budget)
            return {"decision_id": decision_id, "applied": True, "action": "budget_increased"}

        return {"decision_id": decision_id, "applied": False, "action": "suggest_budget_increase"}

    # -----------------------------------------------------------------------
    # Apply functions (auto mode)
    # -----------------------------------------------------------------------

    def _apply_pause_ad(self, ad_id: str):
        """Pausa un ad nel DB. TODO: chiamare Meta API per pausare anche lì."""
        with get_db() as db:
            ad = db.query(Ad).filter(Ad.id == ad_id).first()
            if ad:
                ad.status = "paused"
        logger.info("ad_paused_auto", ad_id=ad_id)
        # TODO: self._call_meta_pause_ad(ad.meta_ad_id)

    def _apply_budget_increase(self, campaign_id: str, new_budget: float):
        """Aumenta il budget nel DB. TODO: chiamare Meta API."""
        with get_db() as db:
            c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
            if c:
                c.daily_budget = new_budget
        logger.info("budget_increased_auto", campaign_id=campaign_id, new_budget=new_budget)
        # TODO: self._call_meta_update_budget(c.meta_campaign_id, new_budget)

    def _apply_generate_copy_variants(self, campaign_id: str, n: int = 3):
        """Genera nuovi copy variants per una campagna."""
        with get_db() as db:
            c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
            if not c:
                return
            quartiere = c.quartiere or "Milano"
            segment = c.seller_segment or "unknown"

        hooks = copy_gen.generate_hooks_batch(quartiere, segment, n=n)
        logger.info("copy_variants_generated_auto", campaign_id=campaign_id, hooks_count=len(hooks))
        # TODO: Salvare come draft ads per revisione

    def _get_avg_cpl(self) -> float:
        """Calcola CPL medio dalle campagne attive."""
        with get_db() as db:
            campaigns = db.query(Campaign).filter(
                Campaign.status == "active",
                Campaign.cpl.isnot(None),
                Campaign.cpl > 0,
            ).all()
        if not campaigns:
            return 50.0  # Default reference
        return sum(c.cpl for c in campaigns) / len(campaigns)

    def get_pending_decisions(self, limit: int = 20) -> list[dict]:
        """Restituisce decisioni in attesa di approvazione (Suggest Mode)."""
        with get_db() as db:
            decisions = db.query(DecisionLog).filter(
                DecisionLog.applied == False,
                DecisionLog.reverted == False,
            ).order_by(DecisionLog.created_at.desc()).limit(limit).all()

            return [
                {
                    "id": d.id,
                    "action_type": d.action_type,
                    "entity_type": d.entity_type,
                    "entity_name": d.entity_name,
                    "hypothesis": d.hypothesis,
                    "reasoning": d.reasoning,
                    "old_value": d.old_value,
                    "new_value": d.new_value,
                    "created_at": d.created_at.isoformat(),
                    "mode": d.mode,
                }
                for d in decisions
            ]
