from typing import Any

<<<<<<< HEAD
from fastapi.encoders import jsonable_encoder
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from sqlalchemy.orm import Session

from app.database.models import AuditLog, Notification


def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str | int,
    distributor_id: int | None = None,
    user_id: int | None = None,
    user_email: str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AuditLog:
<<<<<<< HEAD
    encoded_details = jsonable_encoder(details) if details is not None else None
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    entry = AuditLog(
        distributor_id=distributor_id,
        user_id=user_id,
        user_email=user_email,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
<<<<<<< HEAD
        details_json=encoded_details,
=======
        details_json=details,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


def create_notification(
    db: Session,
    *,
    distributor_id: int,
    category: str,
    title: str,
    message: str,
    severity: str = "info",
    user_id: int | None = None,
    related_entity_type: str | None = None,
    related_entity_id: str | int | None = None,
) -> Notification:
    notif = Notification(
        distributor_id=distributor_id,
        user_id=user_id,
        category=category,
        title=title,
        message=message,
        severity=severity,
        related_entity_type=related_entity_type,
        related_entity_id=str(related_entity_id) if related_entity_id is not None else None,
    )
    db.add(notif)
    return notif
