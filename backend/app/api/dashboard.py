from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, resolve_tenant_distributor_id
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
from app.ml.forecasting import generate_demand_forecast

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
    dist = db.get(Distributor, tenant_id)

    total_products = db.scalar(
        select(func.count(Product.id)).where(Product.distributor_id == tenant_id, Product.is_active.is_(True))
    ) or 0
    warehouses = db.scalars(
        select(Warehouse).where(Warehouse.distributor_id == tenant_id, Warehouse.is_active.is_(True))
    ).all()
    total_warehouses = len(warehouses)

    inv_stmt = (
        select(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .where(Inventory.distributor_id == tenant_id, Product.is_active.is_(True), Warehouse.is_active.is_(True))
    )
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
    total_sales_units = int(sales_agg[0])
    total_sales_revenue = round(float(sales_agg[1]), 2)

    risk_stmt = (
        select(InventoryRisk, Product, Warehouse)
        .join(Product, InventoryRisk.product_id == Product.id)
        .join(Warehouse, InventoryRisk.warehouse_id == Warehouse.id)
        .where(InventoryRisk.distributor_id == tenant_id, InventoryRisk.is_resolved.is_(False))
    )
    if location and location.lower() != "all":
        risk_stmt = risk_stmt.where(Warehouse.locality.ilike(f"%{location}%"))
    if search:
        q = f"%{search.strip()}%"
        risk_stmt = risk_stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q)))
    risk_rows = db.execute(risk_stmt).all()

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
        select(InventoryMovement, Product.name, Warehouse.name)
        .join(Product, InventoryMovement.product_id == Product.id)
        .join(Warehouse, InventoryMovement.warehouse_id == Warehouse.id)
        .where(InventoryMovement.distributor_id == tenant_id)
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
            "pending_transfer_approvals": len(pending_transfers),
            "transfer_savings_potential": approved_or_completed_savings,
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
