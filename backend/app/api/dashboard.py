from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

<<<<<<< HEAD
from app.core.deps import get_current_user, resolve_tenant_distributor_id, resolve_warehouse_scope
=======
from app.core.deps import get_current_user, resolve_tenant_distributor_id
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from app.database.connection import get_db
from app.database.models import (
    Distributor,
    Forecast,
    Inventory,
    InventoryMovement,
    InventoryRisk,
    Product,
    Sale,
    StockTransferRequest,
    Warehouse,
)
from app.database.models import User
<<<<<<< HEAD
from app.ml.forecasting import generate_demand_forecast, is_forecast_fresh
from app.services.inventory_health import classify_inventory_status, load_30d_sales_velocity
=======
from app.ml.forecasting import generate_demand_forecast
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(
    location: str | None = Query(default=None),
    search: str | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    dist = db.get(Distributor, tenant_id)

    total_products = db.scalar(
        select(func.count(Product.id)).where(Product.distributor_id == tenant_id, Product.is_active.is_(True))
    ) or 0
<<<<<<< HEAD
    loc_clean = location.strip() if location else ""
    has_location_filter = bool(loc_clean and loc_clean.lower() != "all")
    wh_stmt = select(Warehouse).where(Warehouse.distributor_id == tenant_id, Warehouse.is_active.is_(True))
    if scoped_warehouse_id is not None:
        wh_stmt = wh_stmt.where(Warehouse.id == scoped_warehouse_id)
    if has_location_filter:
        wh_stmt = wh_stmt.where(Warehouse.locality.ilike(f"%{loc_clean}%"))
    warehouses = db.scalars(wh_stmt).all()
=======
    warehouses = db.scalars(
        select(Warehouse).where(Warehouse.distributor_id == tenant_id, Warehouse.is_active.is_(True))
    ).all()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    total_warehouses = len(warehouses)

    inv_stmt = (
        select(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .where(Inventory.distributor_id == tenant_id, Product.is_active.is_(True), Warehouse.is_active.is_(True))
    )
<<<<<<< HEAD
    if scoped_warehouse_id is not None:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id == scoped_warehouse_id)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if location and location.lower() != "all":
        inv_stmt = inv_stmt.where(Warehouse.locality.ilike(f"%{location}%"))
    if search:
        q = f"%{search.strip()}%"
        inv_stmt = inv_stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q)))

    inv_rows = db.execute(inv_stmt).all()
    total_inventory_value = round(sum(inv.available_quantity * prod.cost_price for inv, prod, _ in inv_rows), 2)
    total_inventory_units = sum(inv.available_quantity for inv, _, _ in inv_rows)

    health_counts = {"healthy": 0, "excess": 0, "stockout": 0, "expiry": 0}
    today = date.today()
<<<<<<< HEAD
    vel_map, _ = load_30d_sales_velocity(
        db,
        distributor_id=tenant_id,
        warehouse_id=scoped_warehouse_id,
        today=today,
    )
    for inv, prod, wh in inv_rows:
        status, _, _ = classify_inventory_status(
            inv,
            prod,
            daily_velocity=vel_map.get((wh.id, prod.id), 0.0),
            today=today,
        )
        health_counts[status] += 1

    sales_stmt = (
        select(func.coalesce(func.sum(Sale.quantity_sold), 0), func.coalesce(func.sum(Sale.total_revenue), 0.0))
        .join(Warehouse, Sale.warehouse_id == Warehouse.id)
        .join(Product, Sale.product_id == Product.id)
        .where(Sale.distributor_id == tenant_id, Product.is_active.is_(True), Warehouse.is_active.is_(True))
    )
    if scoped_warehouse_id is not None:
        sales_stmt = sales_stmt.where(Sale.warehouse_id == scoped_warehouse_id)
    if location and location.lower() != "all":
        sales_stmt = sales_stmt.where(Warehouse.locality.ilike(f"%{location}%"))
    if search:
        q = f"%{search.strip()}%"
        sales_stmt = sales_stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q)))
    sales_agg = db.execute(sales_stmt).one()
=======
    for inv, prod, _ in inv_rows:
        exp = inv.expiry_date or prod.expiry_date
        if exp is not None and (exp - today).days <= 45 and inv.available_quantity > 0:
            health_counts["expiry"] += 1
        elif inv.available_quantity <= inv.min_stock_level:
            health_counts["stockout"] += 1
        elif inv.available_quantity > inv.max_stock_level:
            health_counts["excess"] += 1
        else:
            health_counts["healthy"] += 1

    sales_agg = db.execute(
        select(func.coalesce(func.sum(Sale.quantity_sold), 0), func.coalesce(func.sum(Sale.total_revenue), 0.0)).where(
            Sale.distributor_id == tenant_id
        )
    ).one()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    total_sales_units = int(sales_agg[0])
    total_sales_revenue = round(float(sales_agg[1]), 2)

    risk_stmt = (
        select(InventoryRisk, Product, Warehouse)
        .join(Product, InventoryRisk.product_id == Product.id)
        .join(Warehouse, InventoryRisk.warehouse_id == Warehouse.id)
<<<<<<< HEAD
        .where(
            InventoryRisk.distributor_id == tenant_id,
            InventoryRisk.is_resolved.is_(False),
            Product.is_active.is_(True),
            Warehouse.is_active.is_(True),
        )
    )
    if scoped_warehouse_id is not None:
        risk_stmt = risk_stmt.where(InventoryRisk.warehouse_id == scoped_warehouse_id)
=======
        .where(InventoryRisk.distributor_id == tenant_id, InventoryRisk.is_resolved.is_(False))
    )
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if location and location.lower() != "all":
        risk_stmt = risk_stmt.where(Warehouse.locality.ilike(f"%{location}%"))
    if search:
        q = f"%{search.strip()}%"
        risk_stmt = risk_stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q)))
    risk_rows = db.execute(risk_stmt).all()

<<<<<<< HEAD
    stockout_items = {(r.warehouse_id, r.product_id) for r, _, _ in risk_rows if r.risk_category == "stockout"}
    overstock_items = {(r.warehouse_id, r.product_id) for r, _, _ in risk_rows if r.risk_category == "overstock"}
    expiry_items = {(r.warehouse_id, r.product_id) for r, _, _ in risk_rows if r.risk_category == "expiry"}
    dead_stock_items = {(r.warehouse_id, r.product_id) for r, _, _ in risk_rows if r.risk_category == "dead_stock"}

    stockout_alerts = len(stockout_items)
    dead_stock_alerts = len(dead_stock_items)
    overstock_alerts = len(overstock_items - dead_stock_items)
    expiry_alerts = len(expiry_items)
    total_risk_items = len(stockout_items | overstock_items | expiry_items | dead_stock_items)

    transfer_stmt = select(StockTransferRequest).where(
        or_(
            StockTransferRequest.source_distributor_id == tenant_id,
            StockTransferRequest.destination_distributor_id == tenant_id,
        )
    )
    if scoped_warehouse_id is not None:
        transfer_stmt = transfer_stmt.where(
            or_(
                StockTransferRequest.source_warehouse_id == scoped_warehouse_id,
                StockTransferRequest.destination_warehouse_id == scoped_warehouse_id,
            )
        )
    transfers = db.scalars(transfer_stmt).all()
    pending_transfers = [t for t in transfers if t.status == "pending"]
    # Realized savings belong to approved/completed inbound transfers for this tenant (and warehouse when scoped)
    realized_savings = round(
        sum(
            t.net_savings
            for t in transfers
            if t.status in {"approved", "completed"}
            and t.destination_distributor_id == tenant_id
            and (scoped_warehouse_id is None or t.destination_warehouse_id == scoped_warehouse_id)
        ),
        2,
    )
    pending_savings = round(
        sum(
            t.net_savings
            for t in pending_transfers
            if t.destination_distributor_id == tenant_id
            and (scoped_warehouse_id is None or t.destination_warehouse_id == scoped_warehouse_id)
        ),
        2,
    )

    mov_stmt = (
=======
    stockout_alerts = sum(1 for r, _, _ in risk_rows if r.risk_category == "stockout")
    overstock_alerts = sum(1 for r, _, _ in risk_rows if r.risk_category == "overstock")
    expiry_alerts = sum(1 for r, _, _ in risk_rows if r.risk_category == "expiry")
    dead_stock_alerts = sum(1 for r, _, _ in risk_rows if r.risk_category == "dead_stock")

    transfers = db.scalars(
        select(StockTransferRequest).where(
            or_(
                StockTransferRequest.source_distributor_id == tenant_id,
                StockTransferRequest.destination_distributor_id == tenant_id,
            )
        )
    ).all()
    pending_transfers = [t for t in transfers if t.status == "pending"]
    approved_or_completed_savings = round(
        sum(t.net_savings for t in transfers if t.status in {"approved", "completed", "pending"}), 2
    )

    recent_movements = db.execute(
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        select(InventoryMovement, Product.name, Warehouse.name)
        .join(Product, InventoryMovement.product_id == Product.id)
        .join(Warehouse, InventoryMovement.warehouse_id == Warehouse.id)
        .where(InventoryMovement.distributor_id == tenant_id)
<<<<<<< HEAD
    )
    if scoped_warehouse_id is not None:
        mov_stmt = mov_stmt.where(InventoryMovement.warehouse_id == scoped_warehouse_id)
    if location and location.lower() != "all":
        mov_stmt = mov_stmt.where(Warehouse.locality.ilike(f"%{location}%"))
    if search:
        q = f"%{search.strip()}%"
        mov_stmt = mov_stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q)))
    recent_movements = db.execute(
        mov_stmt.order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc()).limit(10)
    ).all()

    # Select primary product matching active scope (stocked products in target warehouses first, then search)
    primary_product: Product | None = None
    if inv_rows:
        _, primary_product, _ = min(inv_rows, key=lambda row: row[1].id)
    elif search:
        q = f"%{search.strip()}%"
        primary_product = db.scalar(
            select(Product)
            .where(
                Product.distributor_id == tenant_id,
                Product.is_active.is_(True),
                or_(Product.name.ilike(q), Product.sku.ilike(q)),
            )
            .order_by(Product.id.asc())
        )
    elif warehouses:
        primary_product = db.scalar(
            select(Product)
            .where(Product.distributor_id == tenant_id, Product.is_active.is_(True))
            .order_by(Product.id.asc())
        )

    fc_stmt = select(Forecast).where(Forecast.distributor_id == tenant_id)
    if scoped_warehouse_id is not None:
        fc_stmt = fc_stmt.where(Forecast.warehouse_id == scoped_warehouse_id)
    latest_forecasts = db.scalars(
        fc_stmt.order_by(Forecast.created_at.desc(), Forecast.id.desc()).limit(5)
    ).all()

    primary_forecast = None
    target_wh_ids = [w.id for w in warehouses]
    if primary_product is not None and target_wh_ids:
        candidate_stmt = (
            select(Forecast)
            .where(
                Forecast.distributor_id == tenant_id,
                Forecast.product_id == primary_product.id,
                Forecast.horizon_days == 14,
            )
            .order_by(Forecast.created_at.desc(), Forecast.id.desc())
        )
        if len(target_wh_ids) == 1:
            candidate_stmt = candidate_stmt.where(Forecast.warehouse_id == target_wh_ids[0])
        else:
            candidate_stmt = candidate_stmt.where(Forecast.warehouse_id.is_(None))
        if has_location_filter:
            candidate_stmt = candidate_stmt.where(func.lower(Forecast.locality) == loc_clean.lower())
        elif len(target_wh_ids) > 1:
            distinct_locs = {w.locality.strip().lower() for w in warehouses if w.locality and w.locality.strip()}
            if len(distinct_locs) > 1:
                candidate_stmt = candidate_stmt.where(Forecast.locality == "All Localities")

        cached_fc = db.scalar(candidate_stmt.limit(1))
        if cached_fc is not None and is_forecast_fresh(db, cached_fc, warehouse_ids=target_wh_ids):
            primary_forecast = {
                "id": cached_fc.id,
                "source": "illustrative" if cached_fc.is_demo_estimate else "live",
                "model_used": cached_fc.model_used,
                "is_demo_estimate": cached_fc.is_demo_estimate,
                "history_days_count": cached_fc.history_days_count,
                "locality": cached_fc.locality,
                "product_id": cached_fc.product_id,
                "product_name": primary_product.name,
                "sku": primary_product.sku,
                "horizon_days": cached_fc.horizon_days,
                "predicted_demand": cached_fc.predicted_demand,
                "current_stock": cached_fc.current_stock,
                "expected_shortage": cached_fc.expected_shortage,
                "expected_excess": cached_fc.expected_excess,
                "recommended_reorder_qty": cached_fc.recommended_reorder_qty,
                "confidence_score": cached_fc.confidence_score,
                "trend_pct": cached_fc.trend_pct,
                "stockout_date": cached_fc.stockout_date,
                "notes": cached_fc.notes,
                "points": cached_fc.series_json or [],
                "drivers": cached_fc.drivers_json or [],
            }
        else:
            fc_wh_id = scoped_warehouse_id
            fc_locality = loc_clean if has_location_filter else None
            if len(target_wh_ids) == 1:
                fc_wh_id = target_wh_ids[0]
                fc_locality = None
            try:
                primary_forecast = generate_demand_forecast(
                    db,
                    distributor_id=tenant_id,
                    product_id=primary_product.id,
                    warehouse_id=fc_wh_id,
                    locality=fc_locality,
                    horizon_days=14,
                    persist=False,
                )
            except ValueError:
                primary_forecast = None
=======
        .order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc())
        .limit(10)
    ).all()

    latest_forecasts = db.scalars(
        select(Forecast)
        .where(Forecast.distributor_id == tenant_id)
        .order_by(Forecast.created_at.desc(), Forecast.id.desc())
        .limit(5)
    ).all()

    # Ensure primary forecast chart data is always available
    primary_forecast = None
    first_product = db.scalar(
        select(Product).where(Product.distributor_id == tenant_id, Product.is_active.is_(True)).order_by(Product.id.asc())
    )
    if first_product is not None:
        primary_forecast = generate_demand_forecast(
            db,
            distributor_id=tenant_id,
            product_id=first_product.id,
            locality=location if location and location.lower() != "all" else None,
            horizon_days=14,
            persist=False,
        )
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    return {
        "distributor": {
            "id": dist.id if dist else tenant_id,
            "name": dist.name if dist else "Distributor",
            "locality": dist.locality if dist else "Ahmedabad",
            "share_excess_stock": dist.share_excess_stock if dist else True,
            "reserve_policy_days": dist.reserve_policy_days if dist else 7,
        },
        "kpis": {
            "total_products": total_products,
            "total_warehouses": total_warehouses,
            "total_inventory_units": total_inventory_units,
            "total_inventory_value": total_inventory_value,
            "total_sales_units": total_sales_units,
            "total_sales_revenue": total_sales_revenue,
            "stockout_alerts": stockout_alerts,
            "overstock_alerts": overstock_alerts,
            "expiry_alerts": expiry_alerts,
            "dead_stock_alerts": dead_stock_alerts,
<<<<<<< HEAD
            "total_risk_items": total_risk_items,
            "pending_transfer_approvals": len(pending_transfers),
            "transfer_savings_potential": realized_savings,
            "pending_transfer_savings": pending_savings,
=======
            "pending_transfer_approvals": len(pending_transfers),
            "transfer_savings_potential": approved_or_completed_savings,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        },
        "inventory_health": health_counts,
        "primary_forecast": primary_forecast,
        "recent_forecasts_count": len(latest_forecasts),
        "recent_activities": [
            {
                "id": m.id,
                "movement_type": m.movement_type,
                "product_name": p_name,
                "warehouse_name": w_name,
                "quantity_delta": m.quantity_delta,
                "new_quantity": m.new_quantity,
                "notes": m.notes,
                "created_at": m.created_at,
            }
            for m, p_name, w_name in recent_movements
        ],
    }
