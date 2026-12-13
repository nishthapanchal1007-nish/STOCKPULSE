from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Inventory, Product, Warehouse
from app.ml.forecasting import generate_demand_forecast
from app.schemas.analytics import SimulationRequest


def run_what_if_simulation(
    db: Session,
    *,
    distributor_id: int,
    payload: SimulationRequest,
) -> dict:
    """
    Runs a non-mutating supply chain simulation on current inventory & demand forecast.
    Guaranteed never to modify database inventory records.
    """
    product = db.scalar(
        select(Product).where(Product.id == payload.product_id, Product.distributor_id == distributor_id)
    )
    if product is None:
        raise ValueError("Product not found for this distributor.")

    warehouses = db.scalars(
        select(Warehouse).where(Warehouse.distributor_id == distributor_id, Warehouse.is_active.is_(True))
    ).all()
    if payload.warehouse_id is not None:
        warehouses = [w for w in warehouses if w.id == payload.warehouse_id]
    warehouse_name = warehouses[0].name if len(warehouses) == 1 else "All active warehouses"

    inv_stmt = select(Inventory).where(
        Inventory.distributor_id == distributor_id,
        Inventory.product_id == product.id,
    )
    if payload.warehouse_id is not None:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id == payload.warehouse_id)
    inv_rows = db.scalars(inv_stmt).all()
    baseline_stock = sum(i.available_quantity for i in inv_rows)

    forecast = generate_demand_forecast(
        db,
        distributor_id=distributor_id,
        product_id=product.id,
        warehouse_id=payload.warehouse_id,
        horizon_days=payload.horizon_days,
        persist=False,
    )
    baseline_demand = max(1, int(forecast["predicted_demand"]))
    projected_demand = max(1, int(round(baseline_demand * (1.0 + payload.demand_change_pct / 100.0))))

    transfer_delta = payload.transfer_units if payload.scenario_type in {"transfer", "demand_surge"} else 0
    reorder_delta = payload.reorder_units if payload.scenario_type == "reorder" else 0
    delay_penalty = int(round(projected_demand * 0.2)) if payload.scenario_type == "supplier_delay" else 0

    projected_stock = max(0, baseline_stock + transfer_delta + reorder_delta - delay_penalty)
    expected_shortage = max(0, projected_demand - projected_stock)
    expected_excess = max(0, projected_stock - int(round(projected_demand * 1.2)))

    base_transport = 1450.0 if transfer_delta > 0 else 0.0
    adj_transport = round(base_transport * (1.0 + payload.transport_cost_change_pct / 100.0), 2)
    fresh_po_cost = round((transfer_delta or reorder_delta or expected_shortage) * product.unit_price, 2)
    potential_savings = round(max(0.0, (transfer_delta * product.unit_price) - adj_transport), 2) if transfer_delta > 0 else round(max(0.0, (baseline_stock - projected_stock) * 0.0), 2)

    lost_sales_risk = round(expected_shortage * product.unit_price, 2)
    excess_capital = round(expected_excess * product.cost_price, 2)
    estimated_financial_impact = round(lost_sales_risk + excess_capital + adj_transport, 2)

    baseline_fill = min(100.0, round((min(baseline_stock, baseline_demand) / baseline_demand) * 100.0, 1))
    simulated_fill = min(100.0, round((min(projected_stock, projected_demand) / projected_demand) * 100.0, 1))

    if expected_shortage > 0:
        decision = f"Request {expected_shortage} units via distributor transfer before raising a fresh PO."
    elif expected_excess > 50:
        decision = f"Offer {expected_excess} excess units on the redistribution network to unlock working capital."
    else:
        decision = "Stock position remains healthy within target safety cover."

    narrative = (
        f"Simulated {payload.horizon_days}-day outlook for {product.name} ({warehouse_name}): "
        f"projected demand {projected_demand} u vs. projected stock {projected_stock} u "
        f"({'shortage of ' + str(expected_shortage) + ' u' if expected_shortage else 'no shortage expected'}). "
        f"Fill rate moves from {baseline_fill}% to {simulated_fill}%."
    )

    metrics = [
        {
            "label": "Fill rate",
            "baseline": f"{baseline_fill}%",
            "simulated": f"{simulated_fill}%",
            "tone": "good" if simulated_fill >= baseline_fill else "bad",
        },
        {
            "label": "Projected shortage",
            "baseline": f"{max(0, baseline_demand - baseline_stock)} u",
            "simulated": f"{expected_shortage} u",
            "tone": "good" if expected_shortage <= max(0, baseline_demand - baseline_stock) else "bad",
        },
        {
            "label": "Transport / order cost",
            "baseline": f"₹{int(round(fresh_po_cost)):,}",
            "simulated": f"₹{int(round(adj_transport if transfer_delta else fresh_po_cost)):,}",
            "tone": "good" if potential_savings > 0 else "neutral",
        },
        {
            "label": "Net savings potential",
            "baseline": "₹0",
            "simulated": f"₹{int(round(potential_savings)):,}",
            "tone": "good" if potential_savings > 0 else "neutral",
        },
    ]

    return {
        "scenario_type": payload.scenario_type,
        "product_name": product.name,
        "warehouse_name": warehouse_name,
        "baseline_stock": baseline_stock,
        "projected_stock": projected_stock,
        "baseline_demand": baseline_demand,
        "projected_demand": projected_demand,
        "expected_shortage": expected_shortage,
        "expected_excess": expected_excess,
        "estimated_financial_impact": estimated_financial_impact,
        "potential_savings": potential_savings,
        "recommended_decision": decision,
        "narrative": narrative,
        "metrics": metrics,
        "mutated_inventory": False,
    }
