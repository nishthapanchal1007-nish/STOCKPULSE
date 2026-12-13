from datetime import date, timedelta
import uuid

from ortools.graph.python import min_cost_flow
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import (
    Distributor,
    Inventory,
    InventoryMovement,
    Product,
    Sale,
    StockTransferRequest,
    TransferApproval,
    Warehouse,
)
from app.services.audit import create_notification, log_audit
from app.utils.geo import haversine_km


def generate_redistribution_recommendations(db: Session) -> list[StockTransferRequest]:
    """
    Uses Google OR-Tools SimpleMinCostFlow across participating distributors
    (explicitly opted-in via share_excess_stock & share_for_transfer)
    to match excess stock with shortages without exposing private data or auto-transferring.
    """
    cutoff_30 = date.today() - timedelta(days=30)

    rows = db.execute(
        select(Inventory, Product, Warehouse, Distributor)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .join(Distributor, Inventory.distributor_id == Distributor.id)
        .where(
            Distributor.is_active.is_(True),
            Distributor.share_excess_stock.is_(True),
            Warehouse.is_active.is_(True),
            Product.is_active.is_(True),
            Inventory.share_for_transfer.is_(True),
        )
    ).all()

    sales_rows = db.execute(
        select(Sale.warehouse_id, Sale.product_id, func.sum(Sale.quantity_sold))
        .where(Sale.sales_date >= cutoff_30)
        .group_by(Sale.warehouse_id, Sale.product_id)
    ).all()
    vel_map = {(wh_id, p_id): float(qty) / 30.0 for wh_id, p_id, qty in sales_rows}

    # Existing active pending/approved transfers to avoid duplicate identical recommendations
    active_pairs = set(
        db.execute(
            select(
                StockTransferRequest.source_warehouse_id,
                StockTransferRequest.destination_warehouse_id,
                StockTransferRequest.sku,
            ).where(StockTransferRequest.status.in_(["pending", "approved"]))
        ).all()
    )

    by_sku: dict[str, list[tuple[Inventory, Product, Warehouse, Distributor]]] = {}
    for item in rows:
        by_sku.setdefault(item[1].sku, []).append(item)

    created: list[StockTransferRequest] = []

    for sku, entries in by_sku.items():
        if len(entries) < 2:
            continue

        suppliers: list[dict] = []
        consumers: list[dict] = []

        for inv, prod, wh, dist in entries:
            vel = max(1.0, vel_map.get((wh.id, prod.id), 5.0))
            reserve_units = max(inv.min_stock_level, int(round(vel * max(dist.reserve_policy_days, 14))))
            excess = max(0, inv.available_quantity - reserve_units)
            # Detect shortage when stock is below 14-day demand or min threshold
            demand_14d = int(round(vel * 14.0))
            shortage = max(0, max(demand_14d, inv.min_stock_level * 2) - inv.available_quantity)

            if excess >= 20:
                suppliers.append(
                    {
                        "inv": inv,
                        "prod": prod,
                        "wh": wh,
                        "dist": dist,
                        "vel": vel,
                        "reserve_units": reserve_units,
                        "excess": excess,
                    }
                )
            elif shortage >= 20:
                consumers.append(
                    {
                        "inv": inv,
                        "prod": prod,
                        "wh": wh,
                        "dist": dist,
                        "vel": vel,
                        "shortage": shortage,
                    }
                )

        if not suppliers or not consumers:
            continue

        smcf = min_cost_flow.SimpleMinCostFlow()
        source_node = 0
        sink_node = 1 + len(suppliers) + len(consumers)

        total_supply = sum(s["excess"] for s in suppliers)
        total_demand = sum(c["shortage"] for c in consumers)
        flow_target = min(total_supply, total_demand)
        if flow_target <= 0:
            continue

        # Connect source -> suppliers
        for idx, s in enumerate(suppliers):
            smcf.add_arc_with_capacity_and_unit_cost(source_node, 1 + idx, s["excess"], 0)

        # Connect consumers -> sink
        for jdx, c in enumerate(consumers):
            smcf.add_arc_with_capacity_and_unit_cost(1 + len(suppliers) + jdx, sink_node, c["shortage"], 0)

        # Connect suppliers -> consumers with distance-weighted transport cost
        arc_meta: list[tuple[int, dict, dict, float, float]] = []
        for idx, s in enumerate(suppliers):
            for jdx, c in enumerate(consumers):
                if s["wh"].id == c["wh"].id:
                    continue
                if (s["wh"].id, c["wh"].id, sku) in active_pairs:
                    continue
                dist_km = haversine_km(s["wh"].latitude, s["wh"].longitude, c["wh"].latitude, c["wh"].longitude)
                # Transport cost per unit in paise/INR scaled for integer OR-Tools cost
                unit_transport_cost = max(2.0, round(3.0 + dist_km * 0.19, 2))
                unit_cost_paise = int(round(unit_transport_cost * 100))
                cap = min(s["excess"], c["shortage"])
                arc_id = smcf.add_arc_with_capacity_and_unit_cost(
                    1 + idx, 1 + len(suppliers) + jdx, cap, unit_cost_paise
                )
                arc_meta.append((arc_id, s, c, dist_km, unit_transport_cost))

        if not arc_meta:
            continue

        # Add unfulfilled bypass arc from source -> sink with high penalty so partial matches still solve cleanly
        smcf.add_arc_with_capacity_and_unit_cost(source_node, sink_node, flow_target, 999999)
        smcf.set_node_supply(source_node, flow_target)
        smcf.set_node_supply(sink_node, -flow_target)

        status = smcf.solve()
        if status != smcf.OPTIMAL:
            continue

        for arc_id, s, c, dist_km, unit_transport in arc_meta:
            qty = smcf.flow(arc_id)
            if qty <= 0:
                continue

            transport_cost = round(350.0 + qty * unit_transport, 2)
            purchase_avoided = round(qty * float(c["prod"].unit_price), 2)
            net_savings = round(purchase_avoided - transport_cost, 2)
            if net_savings <= 0:
                continue

            src_after = s["inv"].available_quantity - qty
            dst_after = c["inv"].available_quantity + qty
            src_cover = round(src_after / max(s["vel"], 1.0), 1)
            eta_hours = round(max(1.0, 0.8 + dist_km / 9.0), 1)

            code = f"TR-2026-{uuid.uuid4().hex[:4].upper()}"
            req = StockTransferRequest(
                transfer_code=code,
                source_distributor_id=s["dist"].id,
                destination_distributor_id=c["dist"].id,
                source_warehouse_id=s["wh"].id,
                destination_warehouse_id=c["wh"].id,
                product_id=s["prod"].id,
                sku=sku,
                product_name=s["prod"].name,
                suggested_quantity=qty,
                source_available_excess=s["excess"],
                destination_shortage=c["shortage"],
                source_stock_after=src_after,
                destination_stock_after=dst_after,
                source_reserve_cover_days=src_cover,
                reserve_policy_days=s["dist"].reserve_policy_days,
                distance_km=dist_km,
                eta_hours=eta_hours,
                estimated_transport_cost=transport_cost,
                estimated_purchase_avoided=purchase_avoided,
                net_savings=net_savings,
                explanation=(
                    f"{s['dist'].name} ({s['wh'].locality}) holds {s['excess']} transferable excess units "
                    f"while {c['dist'].name} ({c['wh'].locality}) faces a {c['shortage']}-unit shortfall. "
                    f"Transferring {qty} units over {dist_km} km preserves a {src_cover}-day reserve at source "
                    f"and avoids ₹{int(round(purchase_avoided)):,} in fresh procurement."
                ),
                solver_method="ortools_min_cost_flow",
                status="pending",
            )
            db.add(req)
            created.append(req)

            create_notification(
                db,
                distributor_id=c["dist"].id,
                category="transfer_recommendation",
                title=f"AI transfer match found: {qty} units of {s['prod'].name}",
                message=f"Recommended transfer {code} from {s['wh'].locality} saves ₹{int(round(net_savings)):,}. Human approval required.",
                severity="info",
                related_entity_type="transfer",
                related_entity_id=code,
            )
            create_notification(
                db,
                distributor_id=s["dist"].id,
                category="transfer_recommendation",
                title=f"Redistribution request {code}: {qty} units",
                message=f"Nearby demand detected in {c['wh'].locality}. Review and approve before dispatch.",
                severity="info",
                related_entity_type="transfer",
                related_entity_id=code,
            )

    if created:
        db.commit()
        for r in created:
            db.refresh(r)
    return created


def apply_transfer_decision(
    db: Session,
    *,
    transfer: StockTransferRequest,
    decision: str,
    actor_user_id: int,
    actor_user_email: str,
    actor_distributor_id: int | None,
    reason: str | None = None,
) -> StockTransferRequest:
    if decision in {"approved", "rejected"}:
        if transfer.status != "pending":
            raise ValueError(f"Cannot {decision} a transfer currently in '{transfer.status}' status.")
        transfer.status = decision
        approval = TransferApproval(
            transfer_request_id=transfer.id,
            actor_user_id=actor_user_id,
            actor_distributor_id=actor_distributor_id,
            decision=decision,
            reason=reason,
        )
        db.add(approval)
        for d_id in {transfer.source_distributor_id, transfer.destination_distributor_id}:
            create_notification(
                db,
                distributor_id=d_id,
                category="transfer_decision",
                title=f"Transfer {transfer.transfer_code} {decision}",
                message=f"{transfer.suggested_quantity} units of {transfer.product_name} {decision}" + (f": {reason}" if reason else "."),
                severity="success" if decision == "approved" else "warning",
                related_entity_type="transfer",
                related_entity_id=transfer.transfer_code,
            )
        log_audit(
            db,
            action=f"transfer.{decision}",
            entity_type="stock_transfer_request",
            entity_id=transfer.transfer_code,
            distributor_id=actor_distributor_id,
            user_id=actor_user_id,
            user_email=actor_user_email,
            details={"transfer_id": transfer.id, "reason": reason},
        )
    elif decision == "completed":
        if transfer.status != "approved":
            raise ValueError("Transfer must be approved before marking as completed.")
        src_inv = db.scalar(
            select(Inventory).where(
                Inventory.warehouse_id == transfer.source_warehouse_id,
                Inventory.product_id == transfer.product_id,
            )
        )
        if src_inv is None or src_inv.available_quantity < transfer.suggested_quantity:
            raise ValueError("Source warehouse no longer has sufficient available stock to complete transfer.")

        # Locate destination product matching SKU (create if destination distributor didn't have SKU entry yet)
        dst_prod = db.scalar(
            select(Product).where(
                Product.distributor_id == transfer.destination_distributor_id,
                Product.sku == transfer.sku,
            )
        )
        src_prod = db.get(Product, transfer.product_id)
        if dst_prod is None and src_prod is not None:
            dst_prod = Product(
                distributor_id=transfer.destination_distributor_id,
                sku=src_prod.sku,
                name=src_prod.name,
                category=src_prod.category,
                brand=src_prod.brand,
                unit_price=src_prod.unit_price,
                cost_price=src_prod.cost_price,
                expiry_date=src_prod.expiry_date,
            )
            db.add(dst_prod)
            db.flush()

        dst_inv = db.scalar(
            select(Inventory).where(
                Inventory.warehouse_id == transfer.destination_warehouse_id,
                Inventory.product_id == dst_prod.id,
            )
        )
        if dst_inv is None:
            dst_inv = Inventory(
                distributor_id=transfer.destination_distributor_id,
                warehouse_id=transfer.destination_warehouse_id,
                product_id=dst_prod.id,
                batch_number=src_inv.batch_number,
                available_quantity=0,
                reserved_quantity=0,
                min_stock_level=src_inv.min_stock_level,
                max_stock_level=src_inv.max_stock_level,
                expiry_date=src_inv.expiry_date,
            )
            db.add(dst_inv)
            db.flush()

        qty = transfer.suggested_quantity
        src_prev = src_inv.available_quantity
        dst_prev = dst_inv.available_quantity
        src_inv.available_quantity = src_prev - qty
        dst_inv.available_quantity = dst_prev + qty
        transfer.status = "completed"

        db.add(
            InventoryMovement(
                distributor_id=transfer.source_distributor_id,
                inventory_id=src_inv.id,
                warehouse_id=src_inv.warehouse_id,
                product_id=src_inv.product_id,
                movement_type="transfer_out",
                quantity_delta=-qty,
                previous_quantity=src_prev,
                new_quantity=src_inv.available_quantity,
                reference_type="transfer",
                reference_id=transfer.transfer_code,
                notes=f"Completed transfer to warehouse #{transfer.destination_warehouse_id}",
                created_by_user_id=actor_user_id,
            )
        )
        db.add(
            InventoryMovement(
                distributor_id=transfer.destination_distributor_id,
                inventory_id=dst_inv.id,
                warehouse_id=dst_inv.warehouse_id,
                product_id=dst_inv.product_id,
                movement_type="transfer_in",
                quantity_delta=qty,
                previous_quantity=dst_prev,
                new_quantity=dst_inv.available_quantity,
                reference_type="transfer",
                reference_id=transfer.transfer_code,
                notes=f"Received transfer from warehouse #{transfer.source_warehouse_id}",
                created_by_user_id=actor_user_id,
            )
        )
        db.add(
            TransferApproval(
                transfer_request_id=transfer.id,
                actor_user_id=actor_user_id,
                actor_distributor_id=actor_distributor_id,
                decision="completed",
                reason=reason or "Transfer dispatched and received.",
            )
        )
        for d_id in {transfer.source_distributor_id, transfer.destination_distributor_id}:
            create_notification(
                db,
                distributor_id=d_id,
                category="transfer_completed",
                title=f"Transfer {transfer.transfer_code} completed",
                message=f"Inventory updated: {qty} units of {transfer.product_name} transferred.",
                severity="success",
                related_entity_type="transfer",
                related_entity_id=transfer.transfer_code,
            )
        log_audit(
            db,
            action="transfer.complete",
            entity_type="stock_transfer_request",
            entity_id=transfer.transfer_code,
            distributor_id=actor_distributor_id,
            user_id=actor_user_id,
            user_email=actor_user_email,
            details={"qty": qty, "src_after": src_inv.available_quantity, "dst_after": dst_inv.available_quantity},
        )
    else:
        raise ValueError("Unsupported decision type.")

    db.commit()
    db.refresh(transfer)
    return transfer
