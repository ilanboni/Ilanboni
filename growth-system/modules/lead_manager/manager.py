"""
Lead Manager
Gestisce il ciclo di vita dei lead: acquisizione, scoring, classificazione, CRM sync.
"""
import json
import hmac
import hashlib
from datetime import datetime
from typing import Optional
import httpx
from database.connection import get_db
from database.models import Lead, LeadStatus, LeadQuality, SellerSegment
from config.settings import settings
from utils.logger import get_logger
from utils.audit import log_audit

logger = get_logger("lead_manager")

# Scoring weights per campo del form
LEAD_SCORE_WEIGHTS = {
    "has_phone": 20,
    "has_email": 15,
    "has_address": 25,          # Indirizzo immobile → alta intenzione
    "has_message": 10,           # Messaggio spontaneo → alta intenzione
    "is_signal_derived": 20,    # Derivato da segnale di vendita
    "quartiere_premium": 10,    # Zona premium → lead più alto valore
    "segment_fast_seller": 15,  # Urgenza → lead caldo
    "segment_heir": 12,
    "segment_vacant": 12,
}


class LeadManager:

    def create_lead_from_form(self, form_data: dict, attribution: dict = None) -> str:
        """
        Crea un lead da un form submission.
        attribution: UTM params, campaign_id, ad_id, etc.
        """
        attr = attribution or {}
        lead = Lead(
            name=form_data.get("name", ""),
            email=form_data.get("email", ""),
            phone=form_data.get("phone", ""),
            raw_form_data=form_data,

            # Attribution
            campaign_id=attr.get("campaign_id"),
            adset_id=attr.get("adset_id", ""),
            ad_id=attr.get("ad_id", ""),
            landing_variant_id=attr.get("landing_variant_id"),
            form_variant=attr.get("form_variant", "default"),
            offer_id=attr.get("offer_id"),

            # UTM
            utm_source=attr.get("utm_source", ""),
            utm_medium=attr.get("utm_medium", ""),
            utm_campaign=attr.get("utm_campaign", ""),
            utm_content=attr.get("utm_content", ""),
            utm_term=attr.get("utm_term", ""),

            # Context
            quartiere=attr.get("quartiere", ""),
            macro_zona=attr.get("macro_zona", ""),
            seller_segment=attr.get("seller_segment", SellerSegment.UNKNOWN),

            # Signal
            signal_source=attr.get("signal_source", ""),
            is_signal_derived=bool(attr.get("signal_source")),

            status=LeadStatus.NEW,
        )

        # Scoring
        score = self.score_lead(lead, form_data, attr)
        lead.lead_score = score
        lead.quality = self._score_to_quality(score)

        with get_db() as db:
            db.add(lead)
            db.flush()
            lead_id = lead.id

        log_audit("create_lead", "lead", lead_id, details={
            "score": score, "quality": lead.quality, "segment": lead.seller_segment
        })
        logger.info("lead_created", lead_id=lead_id, score=score, quality=lead.quality)

        # Async tasks (fire and forget)
        self._post_create_tasks(lead_id)
        return lead_id

    def score_lead(self, lead: Lead, form_data: dict, attr: dict) -> float:
        """Calcola lead score 0-100."""
        score = 0.0

        if lead.phone:
            score += LEAD_SCORE_WEIGHTS["has_phone"]
        if lead.email:
            score += LEAD_SCORE_WEIGHTS["has_email"]
        if form_data.get("address"):
            score += LEAD_SCORE_WEIGHTS["has_address"]
        if form_data.get("message") and len(form_data["message"]) > 20:
            score += LEAD_SCORE_WEIGHTS["has_message"]
        if lead.is_signal_derived:
            score += LEAD_SCORE_WEIGHTS["is_signal_derived"]

        # Segmento boost
        seg = attr.get("seller_segment", "")
        if seg == "fast_seller":
            score += LEAD_SCORE_WEIGHTS["segment_fast_seller"]
        elif seg in ("heir", "vacant_property"):
            score += LEAD_SCORE_WEIGHTS["segment_heir"]

        # Quartiere premium boost
        from config.milan_zones import get_zone_info
        zone_info = get_zone_info(lead.quartiere or "")
        if zone_info.get("tier") in ("premium", "alto"):
            score += LEAD_SCORE_WEIGHTS["quartiere_premium"]

        return min(100.0, score)

    def update_lead_status(self, lead_id: str, new_status: str, notes: str = ""):
        with get_db() as db:
            lead = db.query(Lead).filter(Lead.id == lead_id).first()
            if lead:
                old_status = lead.status
                lead.status = new_status
                if notes:
                    lead.notes = (lead.notes or "") + f"\n[{datetime.utcnow().isoformat()}] {notes}"
        log_audit("update_lead_status", "lead", lead_id, details={"old": old_status, "new": new_status})

    def get_leads_for_contact(
        self,
        min_score: float = 60,
        status: str = LeadStatus.NEW,
        limit: int = 20,
    ) -> list[Lead]:
        """Restituisce lead prioritizzati per il follow-up."""
        with get_db() as db:
            leads = db.query(Lead).filter(
                Lead.lead_score >= min_score,
                Lead.status == status,
            ).order_by(
                Lead.lead_score.desc(),
                Lead.created_at.asc(),
            ).limit(limit).all()
        return leads

    def send_to_crm(self, lead_id: str) -> bool:
        """
        Invia lead al CRM via webhook o API.
        Supporta HubSpot, Pipedrive, e webhook generico.
        """
        with get_db() as db:
            lead = db.query(Lead).filter(Lead.id == lead_id).first()
            if not lead:
                return False
            lead_data = self._lead_to_dict(lead)

        success = False

        if settings.HUBSPOT_API_KEY:
            success = self._send_to_hubspot(lead_data)
        elif settings.PIPEDRIVE_API_KEY:
            success = self._send_to_pipedrive(lead_data)
        elif settings.CRM_WEBHOOK_URL:
            success = self._send_via_webhook(lead_data)
        else:
            logger.warning("no_crm_configured", lead_id=lead_id)
            return False

        if success:
            with get_db() as db:
                lead = db.query(Lead).filter(Lead.id == lead_id).first()
                if lead:
                    lead.crm_synced_at = datetime.utcnow()
            log_audit("crm_sync", "lead", lead_id, details={"success": True})

        return success

    def _send_to_hubspot(self, lead_data: dict) -> bool:
        """
        TODO: Implementare con HubSpot Contacts API v3.
        https://developers.hubspot.com/docs/api/crm/contacts
        """
        url = "https://api.hubapi.com/crm/v3/objects/contacts"
        headers = {
            "Authorization": f"Bearer {settings.HUBSPOT_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "properties": {
                "firstname": lead_data.get("name", "").split()[0] if lead_data.get("name") else "",
                "lastname": " ".join(lead_data.get("name", "").split()[1:]),
                "email": lead_data.get("email", ""),
                "phone": lead_data.get("phone", ""),
                "hs_lead_status": "NEW",
                "city": "Milano",
                "notes_last_updated": f"Score: {lead_data.get('lead_score', 0)} | Segmento: {lead_data.get('seller_segment')} | Quartiere: {lead_data.get('quartiere')}",
            }
        }
        try:
            resp = httpx.post(url, headers=headers, json=payload, timeout=10)
            return resp.status_code in (200, 201)
        except Exception as e:
            logger.error("hubspot_send_error", error=str(e))
            return False

    def _send_to_pipedrive(self, lead_data: dict) -> bool:
        """
        TODO: Implementare con Pipedrive Leads API.
        https://developers.pipedrive.com/docs/api/v1/Leads
        """
        url = f"https://{settings.PIPEDRIVE_DOMAIN}.pipedrive.com/api/v1/leads"
        try:
            resp = httpx.post(url, params={"api_token": settings.PIPEDRIVE_API_KEY}, json={
                "title": f"{lead_data.get('name', 'Lead')} – {lead_data.get('quartiere', 'Milano')}",
                "person_id": None,  # TODO: create person first
            }, timeout=10)
            return resp.status_code == 201
        except Exception as e:
            logger.error("pipedrive_send_error", error=str(e))
            return False

    def _send_via_webhook(self, lead_data: dict) -> bool:
        """Invia lead via webhook generico con firma HMAC."""
        payload_str = json.dumps(lead_data)
        signature = hmac.new(
            settings.CRM_WEBHOOK_SECRET.encode(),
            payload_str.encode(),
            hashlib.sha256,
        ).hexdigest() if settings.CRM_WEBHOOK_SECRET else ""

        try:
            resp = httpx.post(
                settings.CRM_WEBHOOK_URL,
                content=payload_str,
                headers={
                    "Content-Type": "application/json",
                    "X-Signature": signature,
                    "X-Source": "growth-system",
                },
                timeout=10,
            )
            return resp.status_code in (200, 201, 202)
        except Exception as e:
            logger.error("webhook_send_error", error=str(e))
            return False

    def _post_create_tasks(self, lead_id: str):
        """Tasks eseguiti dopo la creazione del lead."""
        try:
            self.send_to_crm(lead_id)
        except Exception as e:
            logger.error("post_create_task_error", lead_id=lead_id, error=str(e))

    def _score_to_quality(self, score: float) -> str:
        if score >= 70:
            return LeadQuality.HOT
        elif score >= 45:
            return LeadQuality.WARM
        else:
            return LeadQuality.COLD

    def _lead_to_dict(self, lead: Lead) -> dict:
        return {
            "id": lead.id,
            "name": lead.name,
            "email": lead.email,
            "phone": lead.phone,
            "quartiere": lead.quartiere,
            "seller_segment": str(lead.seller_segment) if lead.seller_segment else None,
            "lead_score": lead.lead_score,
            "quality": str(lead.quality) if lead.quality else None,
            "utm_source": lead.utm_source,
            "utm_campaign": lead.utm_campaign,
            "utm_content": lead.utm_content,
            "offer_id": lead.offer_id,
            "is_signal_derived": lead.is_signal_derived,
            "signal_source": lead.signal_source,
            "created_at": lead.created_at.isoformat() if lead.created_at else None,
        }
