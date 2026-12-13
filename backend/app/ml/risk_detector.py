from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.database.models import Inventory, InventoryRisk, Product, Sale, Warehouse
from app.services.audit import create_notification


def refresh_inventory_risks(db: Session, *, distributor_id: int) -> list[InventoryRisk]:
    """Detect stockout, overstock, expiry, and dead-stock risks for a tenant."""
    today = date.today()
    cutoff_30 = today - timedelta(days=30)

    inv_rows = db.execute(
        select(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .where(
            Inventory.distributor_id == distributor_id,
            Product.is_active.is_(True),
            Warehouse.is_active.is_(True),
        )
    ).all()

    sales_30 = db.execute(
        select(Sale.warehouse_id, Sale.product_id, func.sum(Sale.quantity_sold))
        .where(Sale.distributor_id == distributor_id, Sale.sales_date >= cutoff_30)
        .group_by(Sale.warehouse_id, Sale.product_id)
    ).all()
    vel_map: dict[tuple[int, int], float] = {(wh_id, p_id): float(qty) / 30.0 for wh_id, p_id, qty in sales_30}

    # Replace unresolved auto-detected risks for this distributor cleanly
    db.execute(
        delete(InventoryRisk).where(
            InventoryRisk.distributor_id == distributor_id,
            InventoryRisk.is_resolved.is_(False),
        )
    )

    new_risks: list[InventoryRisk] = []

    for inv, prod, wh in inv_rows:
        daily_vel = vel_map.get((wh.id, prod.id), 0.0)
        predicted_14d = int(round(daily_vel * 14.0))
        cover_days = int(round(inv.available_quantity / daily_vel)) if daily_vel > 0.1 else (999 if inv.available_quantity > 0 else 0)

        # 1. Stockout Risk
        if inv.available_quantity <= inv.min_stock_level or (daily_vel > 0.5 and inv.available_quantity < predicted_14d):
            shortage = max(inv.min_stock_level * 2 - inv.available_quantity, predicted_14d - inv.available_quantity, 20)
            days_left = max(0, int(round(inv.available_quantity / max(daily_vel, 1.0))))
            level = "critical" if days_left <= 3 or inv.available_quantity <= inv.min_stock_level * 0.5 else "high"
            impact = round(shortage * prod.unit_price, 2)
            new_risks.append(
                InventoryRisk(
                    distributor_id=distributor_id,
                    warehouse_id=wh.id,
                    product_id=prod.id,
                    risk_category="stockout",
                    risk_level=level,
                    affected_quantity=shortage,
                    estimated_financial_impact=impact,
                    confidence=0.88 if daily_vel > 0 else 0.74,
                    days_until_impact=days_left,
                    evidence_json=[
                        f"Available stock {inv.available_quantity} u vs min threshold {inv.min_stock_level} u",
                        f"Estimated {days_left} days of cover at {round(daily_vel, 1)} u/day velocity",
                        f"14-day projected demand: {predicted_14d} u",
                    ],
                    recommended_action=f"Check nearby distributors for {shortage} u transfer before placing a fresh PO",
                )
            )

        # 2. Overstock Risk
        if inv.available_quantity > inv.max_stock_level or (daily_vel > 0 and cover_days > 30 and inv.available_quantity > inv.min_stock_level * 2):
            target_level = max(inv.min_stock_level * 2, int(round(daily_vel * 18)))
            excess = max(0, inv.available_quantity - target_level)
            if excess > 0:
                impact = round(excess * prod.cost_price, 2)
                level = "high" if cover_days > 40 else "medium"
                new_risks.append(
                    InventoryRisk(
                        distributor_id=distributor_id,
                        warehouse_id=wh.id,
                        product_id=prod.id,
                        risk_category="overstock",
                        risk_level=level,
                        affected_quantity=excess,
                        estimated_financial_impact=impact,
                        confidence=0.85,
                        days_until_impact=cover_days,
                        evidence_json=[
                            f"{inv.available_quantity} u on hand ({cover_days} days cover vs 18-day target)",
                            f"Excess units above safe reserve: {excess} u",
                            f"Working capital locked: ₹{int(round(impact)):,}",
                        ],
                        recommended_action=f"Pause next PO and make {excess} u available for distributor redistribution",
                    )
                )

        # 3. Expiry Risk
        exp_date = inv.expiry_date or prod.expiry_date
        if exp_date is not None and inv.available_quantity > 0:
            days_to_exp = (exp_date - today).days
            if days_to_exp <= 60:
                level = "critical" if days_to_exp <= 14 else ("high" if days_to_exp <= 30 else "medium")
                projected_sell = int(round(max(0, days_to_exp) * daily_vel))
                at_risk_qty = max(1, inv.available_quantity - projected_sell)
                impact = round(at_risk_qty * prod.cost_price, 2)
                new_risks.append(
                    InventoryRisk(
                        distributor_id=distributor_id,
                        warehouse_id=wh.id,
                        product_id=prod.id,
                        risk_category="expiry",
                        risk_level=level,
                        affected_quantity=at_risk_qty,
                        estimated_financial_impact=impact,
                        confidence=0.81,
                        days_until_impact=max(0, days_to_exp),
                        evidence_json=[
                            f"Batch {inv.batch_number} expires in {days_to_exp} days ({exp_date.isoformat()})",
                            f"Current velocity {round(daily_vel, 1)} u/day may leave {at_risk_qty} u unsold",
                        ],
                        recommended_action="Prioritise FEFO dispatch or transfer to faster-moving cluster locality",
                    )
                )

        # 4. Dead Stock Risk
        if inv.available_quantity >= 25 and daily_vel <= 0.1:
            impact = round(inv.available_quantity * prod.cost_price, 2)
            new_risks.append(
                InventoryRisk(
                    distributor_id=distributor_id,
                    warehouse_id=wh.id,
                    product_id=prod.id,
                    risk_category="dead_stock",
                    risk_level="medium" if inv.available_quantity < 150 else "high",
                    affected_quantity=inv.available_quantity,
                    estimated_financial_impact=impact,
                    confidence=0.83,
                    days_until_impact=None,
                    evidence_json=[
                        f"Near-zero sales velocity ({round(daily_vel * 30)} u sold in last 30 days)",
                        f"Capital blocked in slow-moving stock: ₹{int(round(impact)):,}",
                    ],
                    recommended_action="Bundle with high-velocity SKUs or offer inter-distributor transfer",
                )
            )

    for r in new_risks:
        db.add(r)

    critical_count = sum(1 for r in new_risks if r.risk_level in {"critical", "high"})
    if critical_count > 0:
        create_notification(
            db,
            distributor_id=distributor_id,
            category="low_stock",
            title=f"{critical_count} high-priority inventory risks detected",
            message="Risk Radar scanned active stock, sales velocity, and expiry batches.",
            severity="warning",
            related_entity_type="inventory_risk",
        )

    db.commit()
    for r in new_risks:
        db.refresh(r)
    return new_risks
