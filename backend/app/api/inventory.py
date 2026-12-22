from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.deps import (
    enforce_warehouse_scope,
    get_current_user,
    require_roles,
    resolve_tenant_distributor_id,
<<<<<<< HEAD
    resolve_warehouse_scope,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
)
from app.database.connection import get_db
from app.database.models import Inventory, InventoryMovement, Product, Sale, User, Warehouse
from app.schemas.inventory import (
    InventoryAdjustRequest,
    InventoryCreate,
    InventoryMovementOut,
    InventoryOut,
)
<<<<<<< HEAD
from app.ml.forecasting import invalidate_forecasts
from app.ml.risk_detector import refresh_inventory_risks
from app.services.audit import create_notification, log_audit
from app.services.inventory_health import classify_inventory_status, load_30d_sales_velocity
=======
from app.services.audit import create_notification, log_audit
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

router = APIRouter(prefix="/inventory", tags=["Inventory"])


<<<<<<< HEAD
def _serialize_inventory(
    db: Session,
    inv: Inventory,
    prod: Product,
    wh: Warehouse,
    *,
    avg_daily: float | None = None,
) -> InventoryOut:
    if avg_daily is None:
        cutoff = date.today() - timedelta(days=30)
        sold_30 = db.scalar(
            select(func.coalesce(func.sum(Sale.quantity_sold), 0)).where(
                Sale.warehouse_id == wh.id,
                Sale.product_id == prod.id,
                Sale.sales_date >= cutoff,
            )
        ) or 0
        avg_daily = float(sold_30) / 30.0
    st, cover, action = classify_inventory_status(inv, prod, daily_velocity=avg_daily)
=======
def _compute_status_and_action(
    inv: Inventory,
    prod: Product,
    avg_daily_sales: float,
) -> tuple[str, int, str]:
    today = date.today()
    exp = inv.expiry_date or prod.expiry_date
    cover_days = int(round(inv.available_quantity / avg_daily_sales)) if avg_daily_sales > 0.1 else (45 if inv.available_quantity > 0 else 0)

    if exp is not None and (exp - today).days <= 45 and inv.available_quantity > 0:
        return (
            "expiry",
            cover_days,
            "Prioritise FEFO dispatch or propose transfer to faster-moving cluster",
        )
    if inv.available_quantity <= inv.min_stock_level:
        return (
            "stockout",
            cover_days,
            "Request network transfer before raising a fresh purchase order",
        )
    if inv.available_quantity > inv.max_stock_level or cover_days > 30:
        return (
            "excess",
            cover_days,
            "Offer surplus to nearby participating distributors; pause next PO",
        )
    return ("healthy", cover_days, "Maintain current reorder cycle — cover within target band")


def _serialize_inventory(db: Session, inv: Inventory, prod: Product, wh: Warehouse) -> InventoryOut:
    cutoff = date.today() - timedelta(days=30)
    sold_30 = db.scalar(
        select(func.coalesce(func.sum(Sale.quantity_sold), 0)).where(
            Sale.warehouse_id == wh.id,
            Sale.product_id == prod.id,
            Sale.sales_date >= cutoff,
        )
    ) or 0
    avg_daily = float(sold_30) / 30.0
    st, cover, action = _compute_status_and_action(inv, prod, avg_daily)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    return InventoryOut(
        id=inv.id,
        distributor_id=inv.distributor_id,
        warehouse_id=wh.id,
        warehouse_name=wh.name,
        locality=wh.locality,
        product_id=prod.id,
        sku=prod.sku,
        product_name=prod.name,
        category=prod.category,
        unit_price=prod.unit_price,
        cost_price=prod.cost_price,
        rack_code=inv.rack_code,
        batch_number=inv.batch_number,
        available_quantity=inv.available_quantity,
        reserved_quantity=inv.reserved_quantity,
        min_stock_level=inv.min_stock_level,
        max_stock_level=inv.max_stock_level,
        expiry_date=inv.expiry_date or prod.expiry_date,
        share_for_transfer=inv.share_for_transfer,
        status=st,
        cover_days=cover,
        recommended_action=action,
        last_updated=inv.last_updated,
    )


@router.get("", response_model=list[InventoryOut])
def list_inventory(
    warehouse_id: int | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    locality: str | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user, warehouse_id)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    stmt = (
        select(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .where(
            Inventory.distributor_id == tenant_id,
            Product.is_active.is_(True),
            Warehouse.is_active.is_(True),
        )
    )
<<<<<<< HEAD
    if scoped_warehouse_id is not None:
        stmt = stmt.where(Inventory.warehouse_id == scoped_warehouse_id)
=======
    if warehouse_id is not None:
        stmt = stmt.where(Inventory.warehouse_id == warehouse_id)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if category and category.lower() != "all":
        stmt = stmt.where(Product.category.ilike(category))
    if locality and locality.lower() != "all":
        stmt = stmt.where(Warehouse.locality.ilike(f"%{locality}%"))
    if search:
        q = f"%{search.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q), Inventory.rack_code.ilike(q)))

    rows = db.execute(stmt.order_by(Inventory.id.asc())).all()
<<<<<<< HEAD
    vel_map, _ = load_30d_sales_velocity(
        db,
        distributor_id=tenant_id,
        warehouse_id=scoped_warehouse_id,
    )
    return [
        _serialize_inventory(
            db,
            inv,
            prod,
            wh,
            avg_daily=vel_map.get((wh.id, prod.id), 0.0),
        )
        for inv, prod, wh in rows
    ]
=======
    return [_serialize_inventory(db, inv, prod, wh) for inv, prod, wh in rows]
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


@router.post("", response_model=InventoryOut, status_code=status.HTTP_201_CREATED)
def upsert_inventory_item(
    payload: InventoryCreate,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    wh = db.get(Warehouse, payload.warehouse_id)
    prod = db.get(Product, payload.product_id)
<<<<<<< HEAD
    if wh is None:
        raise HTTPException(status_code=404, detail="Warehouse not found.")
    tenant_id = resolve_tenant_distributor_id(current_user, wh.distributor_id)
    if not wh.is_active:
        raise HTTPException(status_code=400, detail="Warehouse is inactive; cannot add inventory.")
    if prod is None or not prod.is_active:
        raise HTTPException(status_code=404, detail="Product not found.")
=======
    if wh is None or not wh.is_active:
        raise HTTPException(status_code=404, detail="Warehouse not found.")
    if prod is None or not prod.is_active:
        raise HTTPException(status_code=404, detail="Product not found.")
    tenant_id = resolve_tenant_distributor_id(current_user, wh.distributor_id)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if prod.distributor_id != tenant_id:
        raise HTTPException(status_code=403, detail="Product does not belong to this distributor.")
    enforce_warehouse_scope(current_user, wh.id)

    if payload.reserved_quantity > payload.available_quantity:
        raise HTTPException(status_code=400, detail="Reserved quantity cannot exceed available quantity.")
<<<<<<< HEAD
    if payload.min_stock_level > payload.max_stock_level:
        raise HTTPException(status_code=400, detail="min_stock_level must be less than or equal to max_stock_level.")

    current_wh_units = db.scalar(
        select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(Inventory.warehouse_id == wh.id)
    ) or 0
    if int(current_wh_units) + payload.available_quantity > wh.capacity_units:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Warehouse capacity ({wh.capacity_units} units) would be exceeded "
                f"(current {int(current_wh_units)}, adding {payload.available_quantity})."
            ),
        )
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    existing = db.scalar(
        select(Inventory).where(
            Inventory.warehouse_id == wh.id,
            Inventory.product_id == prod.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Inventory record already exists for this warehouse and product. Use PATCH to adjust.")

    inv = Inventory(
        distributor_id=tenant_id,
        warehouse_id=wh.id,
        product_id=prod.id,
        rack_code=payload.rack_code,
        batch_number=payload.batch_number,
        available_quantity=payload.available_quantity,
        reserved_quantity=payload.reserved_quantity,
        min_stock_level=payload.min_stock_level,
        max_stock_level=payload.max_stock_level,
        expiry_date=payload.expiry_date,
        share_for_transfer=payload.share_for_transfer,
    )
    db.add(inv)
    db.flush()
    db.add(
        InventoryMovement(
            distributor_id=tenant_id,
            inventory_id=inv.id,
            warehouse_id=wh.id,
            product_id=prod.id,
            movement_type="inbound",
            quantity_delta=payload.available_quantity,
            previous_quantity=0,
            new_quantity=payload.available_quantity,
            reference_type="manual_init",
            notes="Initial inventory creation",
            created_by_user_id=current_user.id,
        )
    )
    log_audit(
        db,
        action="inventory.create",
        entity_type="inventory",
        entity_id=inv.id,
        distributor_id=tenant_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details={"sku": prod.sku, "warehouse": wh.name, "qty": payload.available_quantity},
    )
<<<<<<< HEAD
    invalidate_forecasts(db, distributor_id=tenant_id, affected_pairs={(wh.id, prod.id)})
    db.commit()
    refresh_inventory_risks(db, distributor_id=tenant_id, notify=False)
=======
    db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(inv)
    return _serialize_inventory(db, inv, prod, wh)


@router.patch("/{inventory_id}/adjust", response_model=InventoryOut)
def adjust_inventory_stock(
    inventory_id: int,
    payload: InventoryAdjustRequest,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    inv = db.get(Inventory, inventory_id)
    if inv is None:
        raise HTTPException(status_code=404, detail="Inventory item not found.")
    tenant_id = resolve_tenant_distributor_id(current_user, inv.distributor_id)
    enforce_warehouse_scope(current_user, inv.warehouse_id)

    prev_qty = inv.available_quantity
    if payload.movement_type == "set":
        if payload.quantity < 0:
            raise HTTPException(status_code=400, detail="Inventory quantity cannot be negative.")
        new_qty = payload.quantity
        delta = new_qty - prev_qty
    elif payload.movement_type == "inbound":
        if payload.quantity <= 0:
            raise HTTPException(status_code=400, detail="Inbound quantity must be positive.")
        delta = payload.quantity
        new_qty = prev_qty + delta
    elif payload.movement_type == "outbound":
        if payload.quantity <= 0:
            raise HTTPException(status_code=400, detail="Outbound quantity must be positive.")
        delta = -payload.quantity
        new_qty = prev_qty + delta
    else:
        delta = payload.quantity
        new_qty = prev_qty + delta

    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Operation rejected: negative inventory is not allowed.")
    if new_qty < inv.reserved_quantity:
        raise HTTPException(status_code=400, detail="Available quantity cannot be reduced below reserved quantity.")

<<<<<<< HEAD
    next_min = payload.min_stock_level if payload.min_stock_level is not None else inv.min_stock_level
    next_max = payload.max_stock_level if payload.max_stock_level is not None else inv.max_stock_level
    if next_min > next_max:
        raise HTTPException(status_code=400, detail="min_stock_level must be less than or equal to max_stock_level.")

    wh = db.get(Warehouse, inv.warehouse_id)
    if wh is None or not wh.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Warehouse is inactive; inventory operations are not permitted.",
        )
    prod = db.get(Product, inv.product_id)

    if delta > 0 and wh is not None:
        current_wh_units = db.scalar(
            select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(
                Inventory.warehouse_id == inv.warehouse_id
            )
        ) or 0
        if int(current_wh_units) + delta > wh.capacity_units:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Warehouse capacity ({wh.capacity_units} units) would be exceeded "
                    f"(current {int(current_wh_units)}, delta +{delta})."
                ),
            )

    inv.available_quantity = new_qty
    inv.min_stock_level = next_min
    inv.max_stock_level = next_max
    if payload.share_for_transfer is not None:
        inv.share_for_transfer = payload.share_for_transfer

=======
    inv.available_quantity = new_qty
    if payload.min_stock_level is not None:
        inv.min_stock_level = payload.min_stock_level
    if payload.max_stock_level is not None:
        inv.max_stock_level = payload.max_stock_level
    if payload.share_for_transfer is not None:
        inv.share_for_transfer = payload.share_for_transfer

    wh = db.get(Warehouse, inv.warehouse_id)
    prod = db.get(Product, inv.product_id)

>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.add(
        InventoryMovement(
            distributor_id=tenant_id,
            inventory_id=inv.id,
            warehouse_id=inv.warehouse_id,
            product_id=inv.product_id,
            movement_type=payload.movement_type,
            quantity_delta=delta,
            previous_quantity=prev_qty,
            new_quantity=new_qty,
            reference_type="manual_adjustment",
            notes=payload.notes or "Stock adjustment",
            created_by_user_id=current_user.id,
        )
    )

    if new_qty <= inv.min_stock_level and prod and wh:
        create_notification(
            db,
            distributor_id=tenant_id,
            category="low_stock",
            title=f"Low stock alert: {prod.name}",
            message=f"{wh.name} dropped to {new_qty} units (min {inv.min_stock_level}).",
            severity="critical",
            related_entity_type="inventory",
            related_entity_id=inv.id,
        )
    elif new_qty > inv.max_stock_level and prod and wh:
        create_notification(
            db,
            distributor_id=tenant_id,
            category="overstock",
            title=f"Overstock detected: {prod.name}",
            message=f"{wh.name} reached {new_qty} units (max {inv.max_stock_level}).",
            severity="warning",
            related_entity_type="inventory",
            related_entity_id=inv.id,
        )

    log_audit(
        db,
        action="inventory.adjust",
        entity_type="inventory",
        entity_id=inv.id,
        distributor_id=tenant_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details={"prev": prev_qty, "new": new_qty, "delta": delta},
    )
<<<<<<< HEAD
    if delta != 0:
        invalidate_forecasts(
            db,
            distributor_id=tenant_id,
            affected_pairs={(inv.warehouse_id, inv.product_id)},
        )
    db.commit()
    refresh_inventory_risks(db, distributor_id=tenant_id, notify=False)
=======
    db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(inv)
    return _serialize_inventory(db, inv, prod, wh)


@router.get("/movements", response_model=list[InventoryMovementOut])
def list_inventory_movements(
    warehouse_id: int | None = Query(default=None),
    product_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user, warehouse_id)
    stmt = select(InventoryMovement).where(InventoryMovement.distributor_id == tenant_id)
    if scoped_warehouse_id is not None:
        stmt = stmt.where(InventoryMovement.warehouse_id == scoped_warehouse_id)
=======
    stmt = select(InventoryMovement).where(InventoryMovement.distributor_id == tenant_id)
    if warehouse_id is not None:
        stmt = stmt.where(InventoryMovement.warehouse_id == warehouse_id)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if product_id is not None:
        stmt = stmt.where(InventoryMovement.product_id == product_id)
    return db.scalars(stmt.order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc()).limit(limit)).all()
