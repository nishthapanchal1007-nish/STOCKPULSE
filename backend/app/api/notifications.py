from fastapi import APIRouter, Depends, HTTPException, Query
<<<<<<< HEAD
from sqlalchemy import and_, exists, or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, resolve_tenant_distributor_id, resolve_warehouse_scope
from app.database.connection import get_db
from app.database.models import (
    AuditLog,
    Inventory,
    Notification,
    PurchaseOrder,
    Sale,
    SalesUpload,
    StockTransferRequest,
    User,
)
=======
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import AuditLog, Notification, User
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from app.schemas.analytics import AuditLogOut, NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications & Activity"])


<<<<<<< HEAD
def _warehouse_entity_refs(
    db: Session,
    *,
    tenant_id: int,
    current_user: User,
    scoped_warehouse_id: int,
) -> tuple[list[str], list[str], list[str], list[str]]:
    inv_ids = [
        str(x)
        for x in db.scalars(
            select(Inventory.id).where(
                Inventory.distributor_id == tenant_id,
                Inventory.warehouse_id == scoped_warehouse_id,
            )
        ).all()
    ]
    transfer_codes = list(
        db.scalars(
            select(StockTransferRequest.transfer_code).where(
                or_(
                    StockTransferRequest.source_distributor_id == tenant_id,
                    StockTransferRequest.destination_distributor_id == tenant_id,
                ),
                or_(
                    StockTransferRequest.source_warehouse_id == scoped_warehouse_id,
                    StockTransferRequest.destination_warehouse_id == scoped_warehouse_id,
                ),
            )
        ).all()
    )
    po_codes = list(
        db.scalars(
            select(PurchaseOrder.po_code).where(
                PurchaseOrder.distributor_id == tenant_id,
                PurchaseOrder.warehouse_id == scoped_warehouse_id,
            )
        ).all()
    )
    has_assigned_sale = exists(
        select(Sale.id).where(
            Sale.upload_id == SalesUpload.id,
            Sale.warehouse_id == scoped_warehouse_id,
        )
    )
    has_other_sale = exists(
        select(Sale.id).where(
            Sale.upload_id == SalesUpload.id,
            Sale.warehouse_id != scoped_warehouse_id,
        )
    )
    upload_ids = [
        str(x)
        for x in db.scalars(
            select(SalesUpload.id).where(
                SalesUpload.distributor_id == tenant_id,
                or_(
                    SalesUpload.uploaded_by_user_id == current_user.id,
                    and_(has_assigned_sale, ~has_other_sale),
                ),
            )
        ).all()
    ]
    return inv_ids, transfer_codes, upload_ids, po_codes


def _notification_scope_clause(
    db: Session,
    *,
    tenant_id: int,
    current_user: User,
    scoped_warehouse_id: int,
):
    inv_ids, transfer_codes, upload_ids, po_codes = _warehouse_entity_refs(
        db,
        tenant_id=tenant_id,
        current_user=current_user,
        scoped_warehouse_id=scoped_warehouse_id,
    )
    clauses = [Notification.user_id == current_user.id]
    if inv_ids:
        clauses.append(
            and_(
                Notification.related_entity_type == "inventory",
                Notification.related_entity_id.in_(inv_ids),
            )
        )
    if transfer_codes:
        clauses.append(
            and_(
                Notification.related_entity_type == "transfer",
                Notification.related_entity_id.in_(transfer_codes),
            )
        )
    if po_codes:
        clauses.append(
            and_(
                Notification.related_entity_type == "purchase_order",
                Notification.related_entity_id.in_(po_codes),
            )
        )
    if upload_ids:
        clauses.append(
            and_(
                Notification.related_entity_type == "sales_upload",
                Notification.related_entity_id.in_(upload_ids),
            )
        )
    return or_(*clauses)


def _audit_scope_clause(
    db: Session,
    *,
    tenant_id: int,
    current_user: User,
    scoped_warehouse_id: int,
):
    inv_ids, transfer_codes, upload_ids, po_codes = _warehouse_entity_refs(
        db,
        tenant_id=tenant_id,
        current_user=current_user,
        scoped_warehouse_id=scoped_warehouse_id,
    )
    clauses = [
        and_(
            AuditLog.user_id == current_user.id,
            AuditLog.entity_type.in_(["user", "simulation", "sales_upload"]),
        ),
        and_(
            AuditLog.entity_type == "warehouse",
            AuditLog.entity_id == str(scoped_warehouse_id),
        ),
    ]
    if inv_ids:
        clauses.append(
            and_(
                AuditLog.entity_type == "inventory",
                AuditLog.entity_id.in_(inv_ids),
            )
        )
    if transfer_codes:
        clauses.append(
            and_(
                AuditLog.entity_type == "stock_transfer_request",
                AuditLog.entity_id.in_(transfer_codes),
            )
        )
    if po_codes:
        clauses.append(
            and_(
                AuditLog.entity_type == "purchase_order",
                AuditLog.entity_id.in_(po_codes),
            )
        )
    if upload_ids:
        clauses.append(
            and_(
                AuditLog.entity_type == "sales_upload",
                AuditLog.entity_id.in_(upload_ids),
            )
        )
    return or_(*clauses)


=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=30, ge=1, le=100),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
    stmt = select(Notification).where(Notification.distributor_id == tenant_id)
    if scoped_warehouse_id is not None:
        stmt = stmt.where(
            _notification_scope_clause(
                db,
                tenant_id=tenant_id,
                current_user=current_user,
                scoped_warehouse_id=scoped_warehouse_id,
            )
        )
=======
    stmt = select(Notification).where(Notification.distributor_id == tenant_id)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    tenant_id = resolve_tenant_distributor_id(current_user, n.distributor_id)
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
    if scoped_warehouse_id is not None:
        allowed = db.scalar(
            select(Notification.id).where(
                Notification.id == n.id,
                _notification_scope_clause(
                    db,
                    tenant_id=tenant_id,
                    current_user=current_user,
                    scoped_warehouse_id=scoped_warehouse_id,
                ),
            )
        )
        if allowed is None:
            raise HTTPException(
                status_code=403,
                detail="Warehouse manager cannot access notifications outside their assigned warehouse.",
            )
=======
    resolve_tenant_distributor_id(current_user, n.distributor_id)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
    stmt = select(Notification).where(Notification.distributor_id == tenant_id, Notification.is_read.is_(False))
    if scoped_warehouse_id is not None:
        stmt = stmt.where(
            _notification_scope_clause(
                db,
                tenant_id=tenant_id,
                current_user=current_user,
                scoped_warehouse_id=scoped_warehouse_id,
            )
        )
    items = db.scalars(stmt).all()
=======
    items = db.scalars(
        select(Notification).where(Notification.distributor_id == tenant_id, Notification.is_read.is_(False))
    ).all()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
    stmt = select(AuditLog).where(AuditLog.distributor_id == tenant_id)
    if scoped_warehouse_id is not None:
        stmt = stmt.where(
            _audit_scope_clause(
                db,
                tenant_id=tenant_id,
                current_user=current_user,
                scoped_warehouse_id=scoped_warehouse_id,
            )
        )
    return db.scalars(
        stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
=======
    return db.scalars(
        select(AuditLog)
        .where(AuditLog.distributor_id == tenant_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    ).all()
