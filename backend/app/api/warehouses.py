import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
<<<<<<< HEAD
from sqlalchemy import func, or_, select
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
    Inventory,
    InventoryRisk,
    PurchaseOrder,
    StockTransferRequest,
    User,
    Warehouse,
)
from app.ml.forecasting import invalidate_forecasts
from app.ml.risk_detector import refresh_inventory_risks
from app.schemas.network import WarehouseCreate, WarehouseOut, WarehouseUpdate
from app.services.audit import create_notification, log_audit
=======
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import Inventory, User, Warehouse
from app.schemas.network import WarehouseCreate, WarehouseOut, WarehouseUpdate
from app.services.audit import log_audit
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

router = APIRouter(prefix="/warehouses", tags=["Warehouses"])


def _to_warehouse_out(db: Session, wh: Warehouse) -> WarehouseOut:
    total = db.scalar(
        select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(Inventory.warehouse_id == wh.id)
    ) or 0
    util = round((total / max(1, wh.capacity_units)) * 100.0, 1)
    return WarehouseOut(
        id=wh.id,
        code=wh.code,
        distributor_id=wh.distributor_id,
        name=wh.name,
        address=wh.address,
        locality=wh.locality,
        city=wh.city,
        latitude=wh.latitude,
        longitude=wh.longitude,
        capacity_units=wh.capacity_units,
        is_active=wh.is_active,
        total_units=int(total),
        utilization_pct=util,
        created_at=wh.created_at,
    )


@router.get("", response_model=list[WarehouseOut])
def list_warehouses(
    distributor_id: int | None = Query(default=None),
    locality: str | None = Query(default=None),
<<<<<<< HEAD
    include_inactive: bool = Query(default=False),
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
    stmt = select(Warehouse).where(Warehouse.distributor_id == tenant_id)
    if not include_inactive:
        stmt = stmt.where(Warehouse.is_active.is_(True))
    if scoped_warehouse_id is not None:
        stmt = stmt.where(Warehouse.id == scoped_warehouse_id)
=======
    stmt = select(Warehouse).where(Warehouse.distributor_id == tenant_id, Warehouse.is_active.is_(True))
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if locality and locality.lower() != "all":
        stmt = stmt.where(Warehouse.locality.ilike(f"%{locality}%"))
    rows = db.scalars(stmt.order_by(Warehouse.id.asc())).all()
    return [_to_warehouse_out(db, w) for w in rows]


@router.post("", response_model=WarehouseOut, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: WarehouseCreate,
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    code = payload.code or f"wh-{tenant_id}-{uuid.uuid4().hex[:5]}"
    if db.scalar(select(Warehouse).where(Warehouse.code == code)):
        raise HTTPException(status_code=409, detail="Warehouse code already exists.")

    wh = Warehouse(
        code=code,
        distributor_id=tenant_id,
        name=payload.name.strip(),
        address=payload.address.strip(),
        locality=payload.locality.strip(),
        city=payload.city.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_geom=(payload.latitude, payload.longitude),
        capacity_units=payload.capacity_units,
    )
    db.add(wh)
    db.flush()
    log_audit(
        db,
        action="warehouse.create",
        entity_type="warehouse",
        entity_id=wh.id,
        distributor_id=tenant_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details={"name": wh.name, "locality": wh.locality},
    )
    db.commit()
    db.refresh(wh)
    return _to_warehouse_out(db, wh)


@router.patch("/{warehouse_id}", response_model=WarehouseOut)
def update_warehouse(
    warehouse_id: int,
    payload: WarehouseUpdate,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    wh = db.get(Warehouse, warehouse_id)
    if wh is None:
        raise HTTPException(status_code=404, detail="Warehouse not found.")
    resolve_tenant_distributor_id(current_user, wh.distributor_id)
<<<<<<< HEAD
    enforce_warehouse_scope(current_user, wh.id)

    updates = payload.model_dump(exclude_unset=True)
    if current_user.role == "warehouse_manager":
        restricted_fields = {"is_active", "locality", "capacity_units", "latitude", "longitude"}
        disallowed = sorted(restricted_fields.intersection(updates.keys()))
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Only admin or distributor can modify warehouse {', '.join(disallowed)}.",
            )
    if "capacity_units" in updates and updates["capacity_units"] is not None:
        current_units = db.scalar(
            select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(
                Inventory.warehouse_id == wh.id
            )
        ) or 0
        if updates["capacity_units"] < int(current_units):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Warehouse capacity ({updates['capacity_units']} units) cannot be lower than "
                    f"current stored stock ({int(current_units)} units)."
                ),
            )
    was_active = wh.is_active
    deactivating = was_active and updates.get("is_active") is False
    reactivating = (not was_active) and updates.get("is_active") is True

    resolved_risks_count = 0
    if deactivating:
        open_transfers = db.scalars(
            select(StockTransferRequest).where(
                or_(
                    StockTransferRequest.source_warehouse_id == wh.id,
                    StockTransferRequest.destination_warehouse_id == wh.id,
                ),
                StockTransferRequest.status.in_(["pending", "approved"]),
            )
        ).all()
        if open_transfers:
            codes = ", ".join(t.transfer_code for t in open_transfers[:5])
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot deactivate warehouse '{wh.name}' while {len(open_transfers)} active/open "
                    f"stock transfer(s) exist ({codes}). Complete or reject open transfers first."
                ),
            )

        open_pos = db.scalars(
            select(PurchaseOrder).where(
                PurchaseOrder.warehouse_id == wh.id,
                PurchaseOrder.status.in_(["draft", "submitted", "approved"]),
            )
        ).all()
        if open_pos:
            codes = ", ".join(p.po_code for p in open_pos[:5])
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot deactivate warehouse '{wh.name}' while {len(open_pos)} open "
                    f"purchase order(s) exist ({codes}). Receive or cancel open purchase orders first."
                ),
            )

    try:
        for field, val in updates.items():
            setattr(wh, field, val)
        if "latitude" in updates or "longitude" in updates:
            wh.location_geom = (wh.latitude, wh.longitude)

        if deactivating:
            unresolved_risks = db.scalars(
                select(InventoryRisk).where(
                    InventoryRisk.warehouse_id == wh.id,
                    InventoryRisk.is_resolved.is_(False),
                )
            ).all()
            for risk in unresolved_risks:
                risk.is_resolved = True
            resolved_risks_count = len(unresolved_risks)
            create_notification(
                db,
                distributor_id=wh.distributor_id,
                category="warehouse_status",
                title=f"Warehouse deactivated: {wh.name}",
                message=(
                    f"{wh.name} was deactivated. {resolved_risks_count} open risk alert(s) marked resolved; "
                    "historical records and audit logs preserved."
                ),
                severity="warning",
                related_entity_type="warehouse",
                related_entity_id=wh.id,
            )

        if ("is_active" in updates and not wh.is_active) or "locality" in updates:
            invalidate_forecasts(db, distributor_id=wh.distributor_id, warehouse_id=wh.id)

        audit_details = dict(updates)
        if deactivating:
            audit_details["resolved_risks_count"] = resolved_risks_count
        log_audit(
            db,
            action="warehouse.update",
            entity_type="warehouse",
            entity_id=wh.id,
            distributor_id=wh.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details=audit_details,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    if reactivating:
        refresh_inventory_risks(db, distributor_id=wh.distributor_id, warehouse_id=wh.id, notify=False)
=======

    updates = payload.model_dump(exclude_unset=True)
    for field, val in updates.items():
        setattr(wh, field, val)
    if "latitude" in updates or "longitude" in updates:
        wh.location_geom = (wh.latitude, wh.longitude)

    log_audit(
        db,
        action="warehouse.update",
        entity_type="warehouse",
        entity_id=wh.id,
        distributor_id=wh.distributor_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details=updates,
    )
    db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(wh)
    return _to_warehouse_out(db, wh)
