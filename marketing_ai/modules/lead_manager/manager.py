"""
Gestisce la pipeline dei lead: cattura, scoring, notifica, CRM.
"""
import logging
from datetime import datetime
from typing import Optional

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.models.lead import Lead, LeadFormSubmission
from marketing_ai.config.constants import LeadStatus
from marketing_ai.modules.lead_manager.qualifier import LeadQualifier
from marketing_ai.modules.lead_manager.notifier import LeadNotifier

logger = logging.getLogger(__name__)


class LeadManager(BaseModule):
    """
    Gestisce il ciclo di vita dei lead:
    1. Riceve submission dal webhook landing page
    2. Qualifica e assegna score
    3. Salva nel DB
    4. Notifica agente via WhatsApp
    5. Pubblica evento per CRM follow-up
    """

    def __init__(self, db, event_bus, settings):
        super().__init__(db, event_bus, settings)
        self.qualifier = LeadQualifier()
        self.notifier = LeadNotifier(settings)

    async def process_submission(self, submission: LeadFormSubmission) -> Lead:
        """Entry point: processa una nuova submission dalla landing page."""
        self.log_execution("process_submission", {"phone": submission.phone[:6] + "****"})

        # 1. Converti in Lead
        lead = Lead(
            first_name=submission.first_name,
            phone=submission.phone,
            email=submission.email,
            property_zona=submission.property_zona,
            selling_timeframe=submission.selling_timeframe,
            utm_source=submission.utm_source,
            utm_campaign=submission.utm_campaign,
            utm_content=submission.utm_content,
            landing_url=submission.page_url,
            status=LeadStatus.NEW,
            created_at=datetime.utcnow(),
        )

        # 2. Scoring
        lead.lead_score = self.qualifier.score(lead)

        # 3. Salva nel DB
        lead_id = await self._persist_lead(lead)
        lead.id = lead_id

        # 4. Notifica agente
        await self.notifier.notify_new_lead(lead)

        # 5. Evento
        self.emit("marketing.lead.captured", {
            "lead_id": str(lead_id),
            "zona": lead.property_zona,
            "score": lead.lead_score,
            "utm_campaign": lead.utm_campaign,
        })

        if lead.lead_score and lead.lead_score >= 70:
            self.emit("marketing.lead.qualified", {
                "lead_id": str(lead_id),
                "score": lead.lead_score,
            })

        return lead

    async def update_status(self, lead_id: str, new_status: LeadStatus,
                             notes: Optional[str] = None) -> None:
        async with self.db.session() as session:
            await session.execute(
                """
                UPDATE leads SET
                    status = :status,
                    notes = COALESCE(:notes, notes),
                    updated_at = NOW()
                WHERE id = :id
                """,
                {"status": new_status, "notes": notes, "id": lead_id}
            )

    async def _persist_lead(self, lead: Lead) -> str:
        async with self.db.session() as session:
            result = await session.execute(
                """
                INSERT INTO leads
                    (first_name, last_name, phone, email, property_zona,
                     selling_timeframe, utm_source, utm_campaign, utm_content,
                     landing_url, status, lead_score, created_at)
                VALUES
                    (:first_name, :last_name, :phone, :email, :property_zona,
                     :selling_timeframe, :utm_source, :utm_campaign, :utm_content,
                     :landing_url, :status, :lead_score, :created_at)
                RETURNING id
                """,
                {
                    "first_name": lead.first_name,
                    "last_name": lead.last_name,
                    "phone": lead.phone,
                    "email": str(lead.email) if lead.email else None,
                    "property_zona": lead.property_zona,
                    "selling_timeframe": lead.selling_timeframe,
                    "utm_source": lead.utm_source,
                    "utm_campaign": lead.utm_campaign,
                    "utm_content": lead.utm_content,
                    "landing_url": lead.landing_url,
                    "status": lead.status,
                    "lead_score": lead.lead_score,
                    "created_at": lead.created_at,
                }
            )
            return result.scalar()
