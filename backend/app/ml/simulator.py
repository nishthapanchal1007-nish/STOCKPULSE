from sqlalchemy import select
from sqlalchemy.orm import Session

<<<<<<< HEAD
from app.database.models import Distributor, Inventory, Product, Warehouse
from app.ml.forecasting import generate_demand_forecast
from app.schemas.analytics import SimulationRequest
from app.utils.geo import haversine_km
=======
from app.database.models import Inventory, Product, Warehouse
from app.ml.forecasting import generate_demand_forecast
from app.schemas.analytics import SimulationRequest
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


def run_what_if_simulation(
    db: Session,
    *,
    distributor_id: int,
    payload: SimulationRequest,
<<<<<<< HEAD
    caller_role: str | None = None,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    if not warehouses:
        raise ValueError("No active warehouses found for this distributor.")

    selected_warehouse_id = payload.warehouse_id
    if selected_warehouse_id is not None:
        warehouses = [w for w in warehouses if w.id == selected_warehouse_id]
        if not warehouses:
            raise ValueError("Warehouse not found or inactive for this distributor.")
    elif payload.scenario_type in {"stockout_transfer", "transfer"}:
        # Auto-select the tenant's lowest-stock active warehouse for this product
        inv_by_wh = {
            inv.warehouse_id: inv.available_quantity
            for inv in db.scalars(
                select(Inventory).where(
                    Inventory.distributor_id == distributor_id,
                    Inventory.product_id == product.id,
                )
            ).all()
        }
        dest_wh = min(warehouses, key=lambda w: inv_by_wh.get(w.id, 0))
        warehouses = [dest_wh]
        selected_warehouse_id = dest_wh.id

=======
    if payload.warehouse_id is not None:
        warehouses = [w for w in warehouses if w.id == payload.warehouse_id]
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    warehouse_name = warehouses[0].name if len(warehouses) == 1 else "All active warehouses"

    inv_stmt = select(Inventory).where(
        Inventory.distributor_id == distributor_id,
        Inventory.product_id == product.id,
    )
<<<<<<< HEAD
    if selected_warehouse_id is not None:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id == selected_warehouse_id)
    inv_rows = db.scalars(inv_stmt).all()
    baseline_stock = sum(max(0, i.available_quantity - i.reserved_quantity) for i in inv_rows)

    source_warehouse = None
    source_dist = None
    source_stock = 0
    actual_transfer_units = 0
    distance_km = 12.0

    if payload.scenario_type in {"stockout_transfer", "transfer"}:
        destination = warehouses[0]

        # Check intra-tenant warehouses first, then opted-in peer distributors sharing the same SKU
        source_rows = db.execute(
            select(Inventory, Warehouse, Distributor)
            .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
            .join(Distributor, Inventory.distributor_id == Distributor.id)
            .join(Product, Inventory.product_id == Product.id)
            .where(
                Product.sku == product.sku,
                Product.is_active.is_(True),
                Inventory.share_for_transfer.is_(True),
                Warehouse.is_active.is_(True),
                Warehouse.id != destination.id,
                Distributor.is_active.is_(True),
            )
        ).all()

        eligible_sources = [
            (
                inventory,
                warehouse,
                dist,
                inventory.available_quantity - inventory.reserved_quantity - inventory.min_stock_level,
            )
            for inventory, warehouse, dist in source_rows
            if (dist.id == distributor_id or dist.share_excess_stock)
            and (inventory.available_quantity - inventory.reserved_quantity - inventory.min_stock_level) > 0
        ]

        if eligible_sources:
            source_inventory, source_warehouse, source_dist, transferable = max(
                eligible_sources,
                key=lambda item: item[3],
            )
            actual_transfer_units = min(payload.transfer_units, transferable)
            source_stock = source_inventory.available_quantity
            distance_km = haversine_km(
                source_warehouse.latitude,
                source_warehouse.longitude,
                destination.latitude,
                destination.longitude,
            )
=======
    if payload.warehouse_id is not None:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id == payload.warehouse_id)
    inv_rows = db.scalars(inv_stmt).all()
    baseline_stock = sum(i.available_quantity for i in inv_rows)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    forecast = generate_demand_forecast(
        db,
        distributor_id=distributor_id,
        product_id=product.id,
<<<<<<< HEAD
        warehouse_id=selected_warehouse_id,
=======
        warehouse_id=payload.warehouse_id,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        horizon_days=payload.horizon_days,
        persist=False,
    )
    baseline_demand = max(1, int(forecast["predicted_demand"]))
    projected_demand = max(1, int(round(baseline_demand * (1.0 + payload.demand_change_pct / 100.0))))

<<<<<<< HEAD
    transfer_delta = actual_transfer_units if payload.scenario_type in {"transfer", "stockout_transfer"} else 0
    reorder_delta = payload.reorder_units if payload.scenario_type == "reorder" else 0

    delay_days = 5 if payload.scenario_type == "supplier_delay" else 0
    daily_demand = projected_demand / payload.horizon_days
    delay_extra_demand = int(round(daily_demand * delay_days))
    effective_demand = projected_demand + delay_extra_demand

    # Delay leaves existing warehouse stock intact while extending uncovered demand horizon
    projected_stock = max(0, baseline_stock + transfer_delta + reorder_delta)
    expected_shortage = max(0, effective_demand - projected_stock)
    expected_excess = max(0, projected_stock - int(round(effective_demand * 1.2)))

    baseline_shortage = max(0, baseline_demand - baseline_stock)

    if transfer_delta > 0:
        unit_transport = max(2.0, round(3.0 + distance_km * 0.19, 2))
        base_transport = round(350.0 + transfer_delta * unit_transport, 2)
    else:
        base_transport = 0.0
    adj_transport = round(base_transport * (1.0 + payload.transport_cost_change_pct / 100.0), 2)

    baseline_order_cost = round(baseline_shortage * product.cost_price, 2)
    simulated_order_cost = round((reorder_delta + expected_shortage) * product.cost_price + adj_transport, 2)

    shortage_before_transfer = max(0, effective_demand - baseline_stock)
    units_avoided = min(transfer_delta, shortage_before_transfer)
    potential_savings = (
        round(max(0.0, units_avoided * product.cost_price - adj_transport), 2)
        if transfer_delta > 0
        else 0.0
    )
=======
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
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    lost_sales_risk = round(expected_shortage * product.unit_price, 2)
    excess_capital = round(expected_excess * product.cost_price, 2)
    estimated_financial_impact = round(lost_sales_risk + excess_capital + adj_transport, 2)

    baseline_fill = min(100.0, round((min(baseline_stock, baseline_demand) / baseline_demand) * 100.0, 1))
<<<<<<< HEAD
    simulated_fill = min(100.0, round((min(projected_stock, effective_demand) / effective_demand) * 100.0, 1))

    if payload.scenario_type in {"stockout_transfer", "transfer"}:
            if expected_shortage > 0 and actual_transfer_units > 0:
                decision = (
                    f"Transfer {actual_transfer_units} units from "
                    f"{source_warehouse.name} to {warehouse_name}. "
                    f"Then request the remaining {expected_shortage} units "
                    f"through another distributor transfer before raising a fresh PO."
                )
            elif actual_transfer_units == 0:
                decision = (
                    f"No eligible neighbouring warehouse can supply "
                    f"{product.name}. Arrange stock through another distributor "
                    f"or raise a fresh PO."
                )
            else:
                decision = (
                    f"The simulated transfer covers projected demand. "
                    f"Monitor stock levels before placing another PO."
                )
    elif expected_shortage > 0:
        decision = (
            f"Request {expected_shortage} units via distributor transfer "
            f"before raising a fresh PO."
        )
    
    elif payload.scenario_type == "reorder" and expected_excess > 0:
        decision = (
            f"The reorder creates {expected_excess} units above the "
            f"target safety-stock level. Consider reducing the order "
            f"by up to {expected_excess} units."
        )
    elif expected_excess > 50:
        decision = (
            f"Offer {expected_excess} excess units on the redistribution "
            f"network to unlock working capital."
        )

    else:
        decision = "Stock position remains healthy within target safety cover."

    
    if payload.scenario_type in {"stockout_transfer", "transfer"}:
        if actual_transfer_units > 0 and source_warehouse is not None:
            can_disclose_source_stock = (
                source_dist is not None
                and source_dist.id == distributor_id
                and caller_role in {"admin", "distributor"}
            )
            source_clause = (
                f"Source stock decreases from {source_stock} "
                f"to {source_stock - actual_transfer_units} units. "
                if can_disclose_source_stock
                else "Transfer fits within verified source transferable excess. "
            )
            narrative = (
                f"Simulated {payload.horizon_days}-day outlook for {product.name}: "
                f"transfer {actual_transfer_units} units from {source_warehouse.name} "
                f"to {warehouse_name}. "
                f"{source_clause}"
                f"Destination stock increases from {baseline_stock} "
                f"to {projected_stock} units. "
                f"Projected demand is {effective_demand} units. "
                f"Remaining shortage is {expected_shortage} units."
            )
        else:
            narrative = (
                f"No neighbouring warehouse has transferable excess stock for "
                f"{product.name}. Destination: {warehouse_name}. "
                f"Projected demand is {effective_demand} units. "
                f"Remaining shortage is {expected_shortage} units."
            )
    else:
        delay_suffix = (
            f" (including {delay_extra_demand} u during {delay_days}-day supplier delay)"
            if delay_days > 0
            else ""
        )
        narrative = (
            f"Simulated {payload.horizon_days}-day outlook for "
            f"{product.name} ({warehouse_name}): "
            f"projected demand {effective_demand} units{delay_suffix} versus "
            f"projected stock {projected_stock} units. "
            f"{'Shortage of ' + str(expected_shortage) + ' units' if expected_shortage else 'No shortage expected'}. "
            f"Fill rate moves from {baseline_fill}% to {simulated_fill}%."
        )
=======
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
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    metrics = [
        {
            "label": "Fill rate",
            "baseline": f"{baseline_fill}%",
            "simulated": f"{simulated_fill}%",
            "tone": "good" if simulated_fill >= baseline_fill else "bad",
        },
        {
            "label": "Projected shortage",
<<<<<<< HEAD
            "baseline": f"{baseline_shortage} u",
            "simulated": f"{expected_shortage} u",
            "tone": "good" if expected_shortage <= baseline_shortage else "bad",
        },
        {
            "label": "Procurement / transfer cost",
            "baseline": f"₹{int(round(baseline_order_cost)):,}",
            "simulated": f"₹{int(round(simulated_order_cost)):,}",
            "tone": "good" if simulated_order_cost < baseline_order_cost else "neutral",
        },
        {
            "label": "Estimated cost avoided",
=======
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
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
        "projected_demand": effective_demand,
=======
        "projected_demand": projected_demand,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        "expected_shortage": expected_shortage,
        "expected_excess": expected_excess,
        "estimated_financial_impact": estimated_financial_impact,
        "potential_savings": potential_savings,
        "recommended_decision": decision,
        "narrative": narrative,
        "metrics": metrics,
        "mutated_inventory": False,
    }
