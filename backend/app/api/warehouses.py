import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import Inventory, User, Warehouse
from app.schemas.network import WarehouseCreate, WarehouseOut, WarehouseUpdate
from app.services.audit import log_audit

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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    stmt = select(Warehouse).where(Warehouse.distributor_id == tenant_id, Warehouse.is_active.is_(True))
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
    db.refresh(wh)
    return _to_warehouse_out(db, wh)
