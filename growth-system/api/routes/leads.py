"""Lead management routes."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, EmailStr
from typing import Optional
from modules.lead_manager.manager import LeadManager
from database.connection import get_db
from database.models import Lead

router = APIRouter()
lead_mgr = LeadManager()


class LeadFormSubmit(BaseModel):
    name: str
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None
    message: Optional[str] = None
    # Attribution (hidden fields in the form)
    campaign_id: Optional[str] = None
    ad_id: Optional[str] = None
    landing_variant_id: Optional[str] = None
    offer_id: Optional[str] = None
    quartiere: Optional[str] = None
    seller_segment: Optional[str] = None
    signal_source: Optional[str] = None
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_content: Optional[str] = None


@router.post("/submit")
def submit_lead(form: LeadFormSubmit):
    """
    Endpoint per form submission dalla landing page.
    Chiamato via AJAX dalla landing Replit.
    """
    form_data = {
        "name": form.name,
        "phone": form.phone,
        "email": form.email,
        "address": form.address,
        "message": form.message,
    }
    attribution = {
        "campaign_id": form.campaign_id,
        "ad_id": form.ad_id,
        "landing_variant_id": form.landing_variant_id,
        "offer_id": form.offer_id,
        "quartiere": form.quartiere,
        "seller_segment": form.seller_segment,
        "signal_source": form.signal_source,
        "utm_source": form.utm_source,
        "utm_medium": form.utm_medium,
        "utm_campaign": form.utm_campaign,
        "utm_content": form.utm_content,
    }
    lead_id = lead_mgr.create_lead_from_form(form_data, attribution)
    return {"success": True, "lead_id": lead_id, "message": "Grazie! Ti contatteremo entro 24 ore."}


@router.get("/")
def list_leads(
    status: Optional[str] = None,
    min_score: float = Query(0, ge=0, le=100),
    quartiere: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
):
    """Lista lead con filtri."""
    with get_db() as db:
        q = db.query(Lead)
        if status:
            q = q.filter(Lead.status == status)
        if min_score > 0:
            q = q.filter(Lead.lead_score >= min_score)
        if quartiere:
            q = q.filter(Lead.quartiere == quartiere)
        leads = q.order_by(Lead.created_at.desc()).offset(offset).limit(limit).all()

        return [
            {
                "id": l.id,
                "name": l.name,
                "phone": l.phone,
                "email": l.email,
                "quartiere": l.quartiere,
                "seller_segment": str(l.seller_segment) if l.seller_segment else None,
                "lead_score": l.lead_score,
                "quality": str(l.quality) if l.quality else None,
                "status": str(l.status) if l.status else None,
                "is_signal_derived": l.is_signal_derived,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in leads
        ]


@router.get("/priority")
def priority_leads(min_score: float = 60):
    """Lead prioritizzati per follow-up immediato."""
    leads = lead_mgr.get_leads_for_contact(min_score=min_score)
    return [
        {
            "id": l.id,
            "name": l.name,
            "phone": l.phone,
            "email": l.email,
            "lead_score": l.lead_score,
            "quality": str(l.quality) if l.quality else None,
            "quartiere": l.quartiere,
            "seller_segment": str(l.seller_segment) if l.seller_segment else None,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in leads
    ]


@router.patch("/{lead_id}/status")
def update_status(lead_id: str, status: str, notes: Optional[str] = None):
    """Aggiorna stato di un lead."""
    lead_mgr.update_lead_status(lead_id, status, notes or "")
    return {"success": True}


@router.post("/{lead_id}/sync-crm")
def sync_to_crm(lead_id: str):
    """Invia manualmente un lead al CRM."""
    success = lead_mgr.send_to_crm(lead_id)
    return {"success": success}
