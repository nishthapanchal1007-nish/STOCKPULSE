from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import Inventory, Product, Sale

EXPIRY_WARNING_DAYS = 45
EXCESS_COVER_DAYS = 30
MIN_ACTIVE_DAILY_VELOCITY = 0.1
MIN_FORECAST_STOCKOUT_VELOCITY = 0.5
DEAD_STOCK_MIN_UNITS = 25


def load_30d_sales_velocity(
    db: Session,
    *,
    distributor_id: int,
    warehouse_id: int | None = None,
    today: date | None = None,
) -> tuple[dict[tuple[int, int], float], dict[tuple[int, int], int]]:
    """Load 30-day average daily sales and active-sales day counts keyed by (warehouse_id, product_id)."""
    ref_today = today or date.today()
    cutoff_30 = ref_today - timedelta(days=30)

    stmt = (
        select(
            Sale.warehouse_id,
            Sale.product_id,
            func.sum(Sale.quantity_sold),
            func.count(func.distinct(Sale.sales_date)),
        )
        .where(Sale.distributor_id == distributor_id, Sale.sales_date >= cutoff_30)
        .group_by(Sale.warehouse_id, Sale.product_id)
    )
    if warehouse_id is not None:
        stmt = stmt.where(Sale.warehouse_id == warehouse_id)

    rows = db.execute(stmt).all()
    vel_map: dict[tuple[int, int], float] = {
        (wh_id, p_id): float(qty or 0) / 30.0 for wh_id, p_id, qty, _ in rows
    }
    days_map: dict[tuple[int, int], int] = {
        (wh_id, p_id): int(d_cnt or 0) for wh_id, p_id, _, d_cnt in rows
    }
    return vel_map, days_map


def compute_cover_days(available_quantity: int, daily_velocity: float) -> int:
    """Compute days of stock cover without fabricating cover for zero-sales items."""
    if available_quantity <= 0:
        return 0
    if daily_velocity > MIN_ACTIVE_DAILY_VELOCITY:
        return int(round(available_quantity / daily_velocity))
    return 999


def days_until_expiry(inv: Inventory, prod: Product, *, today: date | None = None) -> int | None:
    ref_today = today or date.today()
    exp = inv.expiry_date or prod.expiry_date
    if exp is None:
        return None
    return (exp - ref_today).days


def is_expiring_stock(inv: Inventory, prod: Product, *, today: date | None = None) -> tuple[bool, int | None]:
    days_left = days_until_expiry(inv, prod, today=today)
    return (days_left is not None and days_left <= EXPIRY_WARNING_DAYS and inv.available_quantity > 0), days_left


def is_stockout_risk(inv: Inventory, *, eff_daily_vel: float = 0.0, predicted_14d: int = 0) -> bool:
    return inv.available_quantity <= inv.min_stock_level or (
        eff_daily_vel > MIN_FORECAST_STOCKOUT_VELOCITY and inv.available_quantity < predicted_14d
    )


def is_excess_stock(inv: Inventory, *, daily_velocity: float, cover_days: int) -> bool:
    """Excess applies above max_stock_level, or above 30d cover when demand is actively moving."""
    if inv.available_quantity > inv.max_stock_level:
        return True
    return (
        daily_velocity > MIN_ACTIVE_DAILY_VELOCITY
        and cover_days > EXCESS_COVER_DAYS
        and inv.available_quantity > inv.min_stock_level * 2
    )


def is_dead_stock(
    inv: Inventory,
    *,
    daily_velocity: float,
    stockout_risk: bool = False,
) -> bool:
    return (
        not stockout_risk
        and inv.available_quantity >= DEAD_STOCK_MIN_UNITS
        and daily_velocity <= MIN_ACTIVE_DAILY_VELOCITY
    )


def classify_inventory_status(
    inv: Inventory,
    prod: Product,
    *,
    daily_velocity: float,
    today: date | None = None,
) -> tuple[str, int, str]:
    """Canonical single-label status classification shared by Inventory and Dashboard."""
    cover_days = compute_cover_days(inv.available_quantity, daily_velocity)
    expiring, _ = is_expiring_stock(inv, prod, today=today)

    if expiring:
        return (
            "expiry",
            cover_days,
            "Prioritise FEFO dispatch or propose transfer to faster-moving cluster",
        )
    if is_stockout_risk(inv):
        return (
            "stockout",
            cover_days,
            "Request network transfer before raising a fresh purchase order",
        )
    if is_excess_stock(inv, daily_velocity=daily_velocity, cover_days=cover_days):
        return (
            "excess",
            cover_days,
            "Offer surplus to nearby participating distributors; pause next PO",
        )
    return ("healthy", cover_days, "Maintain current reorder cycle — cover within target band")
