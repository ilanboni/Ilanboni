"""
Notifica agenti via WhatsApp (UltraMsg) e/o email per nuovi lead.
"""
import logging
from typing import Optional
import httpx

from marketing_ai.core.models.lead import Lead

logger = logging.getLogger(__name__)


class LeadNotifier:
    def __init__(self, settings):
        self.settings = settings
        self._http = httpx.AsyncClient(timeout=10.0)

    async def notify_new_lead(self, lead: Lead) -> None:
        message = self._format_message(lead)
        if self.settings.ULTRAMSG_TOKEN and self.settings.NOTIFICATION_WHATSAPP_NUMBER:
            await self._send_whatsapp(message)
        else:
            logger.info(f"[NOTIFIER] Lead nuovo (WhatsApp non configurato): {message[:100]}")

    def _format_message(self, lead: Lead) -> str:
        score_emoji = "🔥" if (lead.lead_score or 0) >= 70 else "⚡" if (lead.lead_score or 0) >= 40 else "📋"
        return (
            f"{score_emoji} *NUOVO LEAD* — Score {lead.lead_score}/100\n"
            f"Nome: {lead.first_name}\n"
            f"Telefono: {lead.phone}\n"
            f"Email: {lead.email or 'non fornita'}\n"
            f"Zona: {lead.property_zona or 'non specificata'}\n"
            f"Quando vende: {lead.selling_timeframe or 'non specificato'}\n"
            f"Campagna: {lead.utm_campaign or 'diretta'}\n"
            f"—\n"
            f"Risposta entro 1h per massimizzare conversione."
        )

    async def _send_whatsapp(self, message: str) -> None:
        try:
            resp = await self._http.post(
                f"https://api.ultramsg.com/{self.settings.ULTRAMSG_INSTANCE_ID}/messages/chat",
                data={
                    "token": self.settings.ULTRAMSG_TOKEN,
                    "to": self.settings.NOTIFICATION_WHATSAPP_NUMBER,
                    "body": message,
                }
            )
            resp.raise_for_status()
            logger.info("WhatsApp notification sent")
        except Exception as e:
            logger.error(f"WhatsApp notification failed: {e}")
