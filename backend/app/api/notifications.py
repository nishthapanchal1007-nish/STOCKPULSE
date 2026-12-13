from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import AuditLog, Notification, User
from app.schemas.analytics import AuditLogOut, NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications & Activity"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=30, ge=1, le=100),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    stmt = select(Notification).where(Notification.distributor_id == tenant_id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    return db.scalars(stmt.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)).all()


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.get(Notification, notification_id)
    if n is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    resolve_tenant_distributor_id(current_user, n.distributor_id)
    n.is_read = True
    db.commit()
    db.refresh(n)
    return n


@router.post("/read-all")
def mark_all_notifications_read(
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    items = db.scalars(
        select(Notification).where(Notification.distributor_id == tenant_id, Notification.is_read.is_(False))
    ).all()
    for item in items:
        item.is_read = True
    db.commit()
    return {"marked_read": len(items)}


@router.get("/activity", response_model=list[AuditLogOut])
def list_activity_logs(
    limit: int = Query(default=40, ge=1, le=100),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    return db.scalars(
        select(AuditLog)
        .where(AuditLog.distributor_id == tenant_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
    ).all()
