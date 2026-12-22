import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.deps import (
    enforce_warehouse_scope,
    get_current_user,
    require_roles,
    resolve_tenant_distributor_id,
    resolve_warehouse_scope,
)
from app.database.connection import get_db
from app.database.models import (
    Distributor,
    Inventory,
    InventoryMovement,
    Product,
    PurchaseOrder,
    User,
    Warehouse,
    utcnow,
)
from app.ml.forecasting import invalidate_forecasts
from app.ml.risk_detector import refresh_inventory_risks
from app.schemas.purchase_orders import (
    PurchaseOrderCreate,
    PurchaseOrderDecisionRequest,
    PurchaseOrderOut,
    PurchaseOrderReceiveRequest,
    PurchaseOrderUpdate,
)
from app.services.audit import create_notification, log_audit

router = APIRouter(prefix="/purchase-orders", tags=["Purchase Orders"])


def _serialize_po(db: Session, po: PurchaseOrder, wh: Warehouse | None = None) -> PurchaseOrderOut:
    warehouse = wh or db.get(Warehouse, po.warehouse_id)
    return PurchaseOrderOut(
        id=po.id,
        po_code=po.po_code,
        distributor_id=po.distributor_id,
        warehouse_id=po.warehouse_id,
        warehouse_name=warehouse.name if warehouse else f"Warehouse #{po.warehouse_id}",
        locality=warehouse.locality if warehouse else "Unknown",
        product_id=po.product_id,
        sku=po.sku,
        product_name=po.product_name,
        quantity=po.quantity,
        unit_cost=po.unit_cost,
        total_cost=po.total_cost,
        supplier_name=po.supplier_name,
        supplier_reference=po.supplier_reference,
        notes=po.notes,
        status=po.status,  # type: ignore[arg-type]
        created_by_user_id=po.created_by_user_id,
        approved_by_user_id=po.approved_by_user_id,
        received_by_user_id=po.received_by_user_id,
        submitted_at=po.submitted_at,
        approved_at=po.approved_at,
        received_at=po.received_at,
        cancelled_at=po.cancelled_at,
        created_at=po.created_at,
        updated_at=po.updated_at,
    )


def _get_po_or_404(db: Session, po_id: int) -> PurchaseOrder:
    po = db.get(PurchaseOrder, po_id)
    if po is None:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    return po


def _validate_active_order_targets(
    db: Session,
    *,
    distributor_id: int,
    warehouse_id: int,
    product_id: int,
) -> tuple[Distributor, Warehouse, Product]:
    dist = db.get(Distributor, distributor_id)
    if dist is None or not dist.is_active:
        raise HTTPException(status_code=400, detail="Distributor account is inactive.")
    wh = db.get(Warehouse, warehouse_id)
    if wh is None or not wh.is_active:
        raise HTTPException(
            status_code=400,
            detail="Warehouse is inactive and cannot process purchase orders.",
        )
    prod = db.get(Product, product_id)
    if prod is None or not prod.is_active:
        raise HTTPException(
            status_code=400,
            detail="Product is archived or inactive and cannot be ordered.",
        )
    return dist, wh, prod


@router.get("", response_model=list[PurchaseOrderOut])
def list_purchase_orders(
    status_filter: str | None = Query(default=None, alias="status"),
    warehouse_id: int | None = Query(default=None),
    product_id: int | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    scoped_warehouse_id = resolve_warehouse_scope(current_user, warehouse_id)

    stmt = select(PurchaseOrder).where(PurchaseOrder.distributor_id == tenant_id)
    if scoped_warehouse_id is not None:
        stmt = stmt.where(PurchaseOrder.warehouse_id == scoped_warehouse_id)
    if product_id is not None:
        stmt = stmt.where(PurchaseOrder.product_id == product_id)
    if status_filter and status_filter.lower() != "all":
        stmt = stmt.where(PurchaseOrder.status == status_filter.strip().lower())

    rows = db.scalars(stmt.order_by(PurchaseOrder.created_at.desc(), PurchaseOrder.id.desc())).all()
    wh_ids = {r.warehouse_id for r in rows}
    wh_map = (
        {w.id: w for w in db.scalars(select(Warehouse).where(Warehouse.id.in_(wh_ids))).all()}
        if wh_ids
        else {}
    )
    return [_serialize_po(db, po, wh_map.get(po.warehouse_id)) for po in rows]


@router.get("/{po_id}", response_model=PurchaseOrderOut)
def get_purchase_order(
    po_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    po = _get_po_or_404(db, po_id)
    resolve_tenant_distributor_id(current_user, po.distributor_id)
    enforce_warehouse_scope(current_user, po.warehouse_id)
    return _serialize_po(db, po)


@router.post("", response_model=PurchaseOrderOut, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    wh = db.get(Warehouse, payload.warehouse_id)
    if wh is None:
        raise HTTPException(status_code=404, detail="Warehouse not found.")
    tenant_id = resolve_tenant_distributor_id(current_user, wh.distributor_id)
    enforce_warehouse_scope(current_user, wh.id)
    if not wh.is_active:
        raise HTTPException(
            status_code=400,
            detail=f"Warehouse '{wh.name}' is inactive and cannot accept purchase orders.",
        )

    dist = db.get(Distributor, tenant_id)
    if dist is None or not dist.is_active:
        raise HTTPException(status_code=400, detail="Distributor account is inactive.")

    prod = db.get(Product, payload.product_id)
    if prod is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    if prod.distributor_id != tenant_id:
        raise HTTPException(status_code=403, detail="Product does not belong to this distributor.")
    if not prod.is_active:
        raise HTTPException(status_code=400, detail=f"Product '{prod.sku}' is archived and cannot be reordered.")

    unit_cost = round(float(payload.unit_cost if payload.unit_cost is not None else prod.cost_price), 2)
    total_cost = round(payload.quantity * unit_cost, 2)
    now = utcnow()
    initial_status = "submitted" if payload.submit_immediately else "draft"

    po = PurchaseOrder(
        po_code=f"PO-2026-{uuid.uuid4().hex[:6].upper()}",
        distributor_id=tenant_id,
        warehouse_id=wh.id,
        product_id=prod.id,
        sku=prod.sku,
        product_name=prod.name,
        quantity=payload.quantity,
        unit_cost=unit_cost,
        total_cost=total_cost,
        supplier_name=payload.supplier_name.strip() if payload.supplier_name else None,
        supplier_reference=payload.supplier_reference.strip() if payload.supplier_reference else None,
        notes=payload.notes.strip() if payload.notes else None,
        status=initial_status,
        created_by_user_id=current_user.id,
        submitted_at=now if payload.submit_immediately else None,
    )
    try:
        db.add(po)
        db.flush()
        log_audit(
            db,
            action="purchase_order.create",
            entity_type="purchase_order",
            entity_id=po.po_code,
            distributor_id=tenant_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={
                "po_id": po.id,
                "warehouse_id": wh.id,
                "product_id": prod.id,
                "sku": prod.sku,
                "quantity": po.quantity,
                "unit_cost": unit_cost,
                "total_cost": total_cost,
                "status": initial_status,
            },
        )
        if payload.submit_immediately:
            create_notification(
                db,
                distributor_id=tenant_id,
                category="purchase_order",
                title=f"Purchase order submitted: {po.po_code}",
                message=f"Reorder for {po.quantity} units of {prod.name} at {wh.name} awaits approval.",
                severity="info",
                related_entity_type="purchase_order",
                related_entity_id=po.po_code,
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return _serialize_po(db, po, wh)


@router.patch("/{po_id}", response_model=PurchaseOrderOut)
def update_draft_purchase_order(
    po_id: int,
    payload: PurchaseOrderUpdate,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    po = _get_po_or_404(db, po_id)
    resolve_tenant_distributor_id(current_user, po.distributor_id)
    enforce_warehouse_scope(current_user, po.warehouse_id)
    if po.status != "draft":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot modify purchase order in '{po.status}' status; only draft orders can be edited.",
        )

    _dist, wh, _prod = _validate_active_order_targets(
        db,
        distributor_id=po.distributor_id,
        warehouse_id=po.warehouse_id,
        product_id=po.product_id,
    )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return _serialize_po(db, po, wh)
    if "quantity" in updates and updates["quantity"] is not None:
        po.quantity = updates["quantity"]
    if "unit_cost" in updates and updates["unit_cost"] is not None:
        po.unit_cost = round(float(updates["unit_cost"]), 2)
    if "supplier_name" in updates:
        po.supplier_name = updates["supplier_name"].strip() if updates["supplier_name"] else None
    if "supplier_reference" in updates:
        po.supplier_reference = updates["supplier_reference"].strip() if updates["supplier_reference"] else None
    if "notes" in updates:
        po.notes = updates["notes"].strip() if updates["notes"] else None
    po.total_cost = round(po.quantity * po.unit_cost, 2)

    try:
        log_audit(
            db,
            action="purchase_order.update",
            entity_type="purchase_order",
            entity_id=po.po_code,
            distributor_id=po.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details=updates,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return _serialize_po(db, po, wh)


@router.post("/{po_id}/submit", response_model=PurchaseOrderOut)
def submit_purchase_order(
    po_id: int,
    payload: PurchaseOrderDecisionRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    po = _get_po_or_404(db, po_id)
    resolve_tenant_distributor_id(current_user, po.distributor_id)
    enforce_warehouse_scope(current_user, po.warehouse_id)
    if po.status != "draft":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot submit purchase order in '{po.status}' status; expected 'draft'.",
        )
    _dist, wh, _prod = _validate_active_order_targets(
        db,
        distributor_id=po.distributor_id,
        warehouse_id=po.warehouse_id,
        product_id=po.product_id,
    )

    try:
        po.status = "submitted"
        po.submitted_at = utcnow()
        if payload and payload.reason:
            po.notes = payload.reason.strip()
        create_notification(
            db,
            distributor_id=po.distributor_id,
            category="purchase_order",
            title=f"Purchase order submitted: {po.po_code}",
            message=f"{po.quantity} units of {po.product_name} for {wh.name} submitted for approval.",
            severity="info",
            related_entity_type="purchase_order",
            related_entity_id=po.po_code,
        )
        log_audit(
            db,
            action="purchase_order.submit",
            entity_type="purchase_order",
            entity_id=po.po_code,
            distributor_id=po.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={"reason": payload.reason if payload else None},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return _serialize_po(db, po, wh)


@router.post("/{po_id}/approve", response_model=PurchaseOrderOut)
def approve_purchase_order(
    po_id: int,
    payload: PurchaseOrderDecisionRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    po = _get_po_or_404(db, po_id)
    resolve_tenant_distributor_id(current_user, po.distributor_id)
    if po.status != "submitted":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve purchase order in '{po.status}' status; expected 'submitted'.",
        )
    _dist, wh, _prod = _validate_active_order_targets(
        db,
        distributor_id=po.distributor_id,
        warehouse_id=po.warehouse_id,
        product_id=po.product_id,
    )

    try:
        po.status = "approved"
        po.approved_by_user_id = current_user.id
        po.approved_at = utcnow()
        create_notification(
            db,
            distributor_id=po.distributor_id,
            category="purchase_order",
            title=f"Purchase order approved: {po.po_code}",
            message=f"{po.quantity} units of {po.product_name} for {wh.name} approved and awaiting receipt.",
            severity="success",
            related_entity_type="purchase_order",
            related_entity_id=po.po_code,
        )
        log_audit(
            db,
            action="purchase_order.approve",
            entity_type="purchase_order",
            entity_id=po.po_code,
            distributor_id=po.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={"reason": payload.reason if payload else None},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return _serialize_po(db, po, wh)


@router.post("/{po_id}/receive", response_model=PurchaseOrderOut)
def receive_purchase_order(
    po_id: int,
    payload: PurchaseOrderReceiveRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    po = _get_po_or_404(db, po_id)
    resolve_tenant_distributor_id(current_user, po.distributor_id)
    enforce_warehouse_scope(current_user, po.warehouse_id)

    if po.status == "received":
        raise HTTPException(
            status_code=400,
            detail="Purchase order has already been received.",
        )
    if po.status != "approved":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot receive purchase order in '{po.status}' status; it must be approved first.",
        )

    _dist, wh, prod = _validate_active_order_targets(
        db,
        distributor_id=po.distributor_id,
        warehouse_id=po.warehouse_id,
        product_id=po.product_id,
    )

    current_wh_units = db.scalar(
        select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(
            Inventory.warehouse_id == wh.id
        )
    ) or 0
    if int(current_wh_units) + po.quantity > wh.capacity_units:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Warehouse capacity ({wh.capacity_units} units) would be exceeded by receiving "
                f"{po.quantity} units (current {int(current_wh_units)} units)."
            ),
        )

    now = utcnow()
    try:
        # Atomic status guard prevents duplicate inventory additions under retries or concurrent requests
        guard = db.execute(
            update(PurchaseOrder)
            .where(PurchaseOrder.id == po.id, PurchaseOrder.status == "approved")
            .values(
                status="received",
                received_by_user_id=current_user.id,
                received_at=now,
                updated_at=now,
            )
        )
        if guard.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail="Purchase order has already been processed or changed status.",
            )

        inv = db.scalar(
            select(Inventory).where(
                Inventory.warehouse_id == po.warehouse_id,
                Inventory.product_id == po.product_id,
            )
        )
        if inv is None:
            default_min = 80
            default_max = max(480, po.quantity)
            inv = Inventory(
                distributor_id=po.distributor_id,
                warehouse_id=po.warehouse_id,
                product_id=po.product_id,
                batch_number=(
                    payload.batch_number.strip()
                    if payload and payload.batch_number
                    else f"PO-{po.po_code[-4:]}"
                ),
                available_quantity=0,
                reserved_quantity=0,
                min_stock_level=default_min,
                max_stock_level=default_max,
                expiry_date=prod.expiry_date,
            )
            db.add(inv)
            db.flush()
        elif inv.min_stock_level > inv.max_stock_level or inv.available_quantity < 0:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail="Target inventory record violates stock-bound constraints.",
            )

        prev_qty = inv.available_quantity
        new_qty = prev_qty + po.quantity
        inv.available_quantity = new_qty

        note_text = (
            payload.notes.strip()
            if payload and payload.notes
            else f"Received via purchase order {po.po_code}"
        )
        db.add(
            InventoryMovement(
                distributor_id=po.distributor_id,
                inventory_id=inv.id,
                warehouse_id=po.warehouse_id,
                product_id=po.product_id,
                movement_type="purchase_order",
                quantity_delta=po.quantity,
                previous_quantity=prev_qty,
                new_quantity=new_qty,
                reference_type="purchase_order",
                reference_id=po.po_code,
                notes=note_text,
                created_by_user_id=current_user.id,
            )
        )

        create_notification(
            db,
            distributor_id=po.distributor_id,
            category="purchase_order",
            title=f"Purchase order received: {po.po_code}",
            message=f"{wh.name} received {po.quantity} units of {prod.name} (stock {prev_qty} -> {new_qty}).",
            severity="success",
            related_entity_type="purchase_order",
            related_entity_id=po.po_code,
        )
        if new_qty > inv.max_stock_level:
            create_notification(
                db,
                distributor_id=po.distributor_id,
                category="overstock",
                title=f"Overstock detected: {prod.name}",
                message=f"{wh.name} reached {new_qty} units (max {inv.max_stock_level}) after receiving {po.po_code}.",
                severity="warning",
                related_entity_type="inventory",
                related_entity_id=inv.id,
            )
        log_audit(
            db,
            action="purchase_order.receive",
            entity_type="purchase_order",
            entity_id=po.po_code,
            distributor_id=po.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={
                "warehouse_id": po.warehouse_id,
                "product_id": po.product_id,
                "quantity": po.quantity,
                "previous_quantity": prev_qty,
                "new_quantity": new_qty,
            },
        )
        invalidate_forecasts(
            db,
            distributor_id=po.distributor_id,
            affected_pairs={(po.warehouse_id, po.product_id)},
        )
        db.commit()
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise

    refresh_inventory_risks(db, distributor_id=po.distributor_id, warehouse_id=po.warehouse_id, notify=False)
    db.expire(po)
    po = _get_po_or_404(db, po_id)
    return _serialize_po(db, po, wh)


@router.post("/{po_id}/cancel", response_model=PurchaseOrderOut)
def cancel_purchase_order(
    po_id: int,
    payload: PurchaseOrderDecisionRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    po = _get_po_or_404(db, po_id)
    resolve_tenant_distributor_id(current_user, po.distributor_id)
    enforce_warehouse_scope(current_user, po.warehouse_id)

    if po.status in {"received", "cancelled"}:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel purchase order in '{po.status}' status.",
        )
    if current_user.role == "warehouse_manager" and po.status == "approved":
        raise HTTPException(
            status_code=403,
            detail="Warehouse managers cannot cancel an approved purchase order.",
        )

    wh = db.get(Warehouse, po.warehouse_id)
    try:
        prev_status = po.status
        po.status = "cancelled"
        po.cancelled_at = utcnow()
        reason = payload.reason.strip() if payload and payload.reason else None
        if reason:
            po.notes = f"{po.notes} | Cancelled: {reason}" if po.notes else f"Cancelled: {reason}"
        create_notification(
            db,
            distributor_id=po.distributor_id,
            category="purchase_order",
            title=f"Purchase order cancelled: {po.po_code}",
            message=f"{po.po_code} ({po.quantity} units of {po.product_name}) was cancelled" + (f": {reason}" if reason else "."),
            severity="warning",
            related_entity_type="purchase_order",
            related_entity_id=po.po_code,
        )
        log_audit(
            db,
            action="purchase_order.cancel",
            entity_type="purchase_order",
            entity_id=po.po_code,
            distributor_id=po.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details={"previous_status": prev_status, "reason": reason},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return _serialize_po(db, po, wh)
