"""
Audit trail – every system action is logged to DB and optionally to Slack.
"""
from datetime import datetime
from typing import Any, Optional
import httpx
from database.connection import get_db
from database.models import AuditTrail, DecisionLog, OperationMode
from config.settings import settings
from utils.logger import get_logger

logger = get_logger("audit")


def log_audit(
    action: str,
    resource_type: str = None,
    resource_id: str = None,
    resource_name: str = None,
    details: dict = None,
    user: str = "system",
    session_id: str = None,
):
    """Write an audit entry to the database."""
    entry = AuditTrail(
        user=user,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        resource_name=resource_name,
        details=details or {},
        session_id=session_id,
    )
    with get_db() as db:
        db.add(entry)
    logger.info("audit", action=action, resource_type=resource_type, resource_id=resource_id)


def log_decision(
    mode: str,
    action_type: str,
    entity_type: str,
    entity_id: str,
    entity_name: str,
    hypothesis: str,
    reasoning: str,
    old_value: Any = None,
    new_value: Any = None,
    applied: bool = False,
    triggered_by: str = "scheduler",
) -> str:
    """
    Log a decision made by the decision engine.
    Returns the decision ID for future reference (apply / revert).
    """
    entry = DecisionLog(
        mode=mode,
        action_type=action_type,
        entity_type=entity_type,
        entity_id=entity_id,
        entity_name=entity_name,
        hypothesis=hypothesis,
        reasoning=reasoning,
        old_value=old_value if isinstance(old_value, (dict, list, None.__class__)) else {"value": old_value},
        new_value=new_value if isinstance(new_value, (dict, list, None.__class__)) else {"value": new_value},
        applied=applied,
        applied_at=datetime.utcnow() if applied else None,
        triggered_by=triggered_by,
    )
    with get_db() as db:
        db.add(entry)
        db.flush()
        decision_id = entry.id

    logger.info(
        "decision_logged",
        mode=mode,
        action_type=action_type,
        entity_name=entity_name,
        applied=applied,
        decision_id=decision_id,
    )
    return decision_id


def apply_decision(decision_id: str) -> bool:
    """Mark a SUGGEST-mode decision as applied."""
    with get_db() as db:
        dec = db.query(DecisionLog).filter(DecisionLog.id == decision_id).first()
        if not dec:
            logger.warning("decision_not_found", decision_id=decision_id)
            return False
        dec.applied = True
        dec.applied_at = datetime.utcnow()
    log_audit("decision_applied", "decision", decision_id)
    return True


def revert_decision(decision_id: str, reason: str = "") -> bool:
    """Mark a decision as reverted."""
    with get_db() as db:
        dec = db.query(DecisionLog).filter(DecisionLog.id == decision_id).first()
        if not dec:
            return False
        dec.reverted = True
        dec.reverted_at = datetime.utcnow()
        dec.revert_reason = reason
    log_audit("decision_reverted", "decision", decision_id, details={"reason": reason})
    return True


async def notify_slack(message: str, level: str = "info"):
    """Send a notification to Slack (optional)."""
    if not settings.SLACK_WEBHOOK_URL:
        return
    emoji = {"info": "ℹ️", "warning": "⚠️", "success": "✅", "error": "❌"}.get(level, "💡")
    payload = {"text": f"{emoji} *Growth System* – {message}", "channel": settings.SLACK_CHANNEL}
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(settings.SLACK_WEBHOOK_URL, json=payload)
    except Exception as e:
        logger.warning("slack_notification_failed", error=str(e))
