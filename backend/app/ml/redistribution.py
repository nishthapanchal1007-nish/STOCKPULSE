<<<<<<< HEAD
from datetime import date, datetime, timedelta, timezone
=======
from datetime import date, timedelta
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
from app.ml.forecasting import invalidate_forecasts
from app.ml.risk_detector import refresh_inventory_risks
from app.services.audit import create_notification, log_audit
from app.utils.geo import haversine_km

MIN_TRANSFER_SHELF_LIFE_DAYS = 3


def _is_expiry_eligible_for_transfer(
    inv: Inventory,
    prod: Product,
    *,
    today: date | None = None,
) -> bool:
    ref_today = today or date.today()
    exp_date = inv.expiry_date or prod.expiry_date
    if exp_date is None:
        return True
    return (exp_date - ref_today).days > MIN_TRANSFER_SHELF_LIFE_DAYS


def generate_redistribution_recommendations(
    db: Session,
    *,
    tenant_distributor_id: int | None = None,
) -> list[StockTransferRequest]:
=======
from app.services.audit import create_notification, log_audit
from app.utils.geo import haversine_km


def generate_redistribution_recommendations(db: Session) -> list[StockTransferRequest]:
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    """
    Uses Google OR-Tools SimpleMinCostFlow across participating distributors
    (explicitly opted-in via share_excess_stock & share_for_transfer)
    to match excess stock with shortages without exposing private data or auto-transferring.
    """
<<<<<<< HEAD
    today = date.today()
    cutoff_30 = today - timedelta(days=30)
    rejected_cutoff = datetime.now(timezone.utc) - timedelta(days=7)
=======
    cutoff_30 = date.today() - timedelta(days=30)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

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

<<<<<<< HEAD
    active_transfers = db.scalars(
        select(StockTransferRequest).where(StockTransferRequest.status.in_(["pending", "approved"]))
    ).all()
    active_pairs = {
        (t.source_warehouse_id, t.destination_warehouse_id, t.sku) for t in active_transfers
    }
    committed_outbound: dict[tuple[int, str], int] = {}
    committed_inbound: dict[tuple[int, str], int] = {}
    for t in active_transfers:
        committed_outbound[(t.source_warehouse_id, t.sku)] = (
            committed_outbound.get((t.source_warehouse_id, t.sku), 0) + t.suggested_quantity
        )
        committed_inbound[(t.destination_warehouse_id, t.sku)] = (
            committed_inbound.get((t.destination_warehouse_id, t.sku), 0) + t.suggested_quantity
        )

    rejected_pairs = set(
=======
    # Existing active pending/approved transfers to avoid duplicate identical recommendations
    active_pairs = set(
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        db.execute(
            select(
                StockTransferRequest.source_warehouse_id,
                StockTransferRequest.destination_warehouse_id,
                StockTransferRequest.sku,
<<<<<<< HEAD
            ).where(
                StockTransferRequest.status == "rejected",
                StockTransferRequest.updated_at >= rejected_cutoff,
            )
=======
            ).where(StockTransferRequest.status.in_(["pending", "approved"]))
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
            vel = vel_map.get((wh.id, prod.id), 0.0)
            usable_qty = max(0, inv.available_quantity - inv.reserved_quantity)
            policy_days = max(1, dist.reserve_policy_days)
            reserve_units = max(inv.min_stock_level, int(round(vel * policy_days)))
            raw_excess = max(0, usable_qty - reserve_units)
            excess = max(0, raw_excess - committed_outbound.get((wh.id, sku), 0))

            # Detect shortage when stock is below 14-day demand or min threshold
            demand_14d = int(round(vel * 14.0))
            raw_shortage = max(0, max(demand_14d, inv.min_stock_level * 2) - usable_qty)
            shortage = max(0, raw_shortage - committed_inbound.get((wh.id, sku), 0))

            if excess >= 10 and _is_expiry_eligible_for_transfer(inv, prod, today=today):
=======
            vel = max(1.0, vel_map.get((wh.id, prod.id), 5.0))
            reserve_units = max(inv.min_stock_level, int(round(vel * max(dist.reserve_policy_days, 14))))
            excess = max(0, inv.available_quantity - reserve_units)
            # Detect shortage when stock is below 14-day demand or min threshold
            demand_14d = int(round(vel * 14.0))
            shortage = max(0, max(demand_14d, inv.min_stock_level * 2) - inv.available_quantity)

            if excess >= 20:
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                suppliers.append(
                    {
                        "inv": inv,
                        "prod": prod,
                        "wh": wh,
                        "dist": dist,
                        "vel": vel,
<<<<<<< HEAD
                        "usable_qty": usable_qty,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                        "reserve_units": reserve_units,
                        "excess": excess,
                    }
                )
<<<<<<< HEAD
            elif shortage >= 10:
=======
            elif shortage >= 20:
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                consumers.append(
                    {
                        "inv": inv,
                        "prod": prod,
                        "wh": wh,
                        "dist": dist,
                        "vel": vel,
<<<<<<< HEAD
                        "usable_qty": usable_qty,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
                if not s["prod"].is_active or not c["prod"].is_active:
                    continue
                if tenant_distributor_id is not None and tenant_distributor_id not in {s["dist"].id, c["dist"].id}:
                    continue
                if (s["wh"].id, c["wh"].id, sku) in active_pairs:
                    continue
                if (s["wh"].id, c["wh"].id, sku) in rejected_pairs:
                    continue
                dist_km = haversine_km(s["wh"].latitude, s["wh"].longitude, c["wh"].latitude, c["wh"].longitude)
                unit_transport_cost = max(2.0, round(3.0 + dist_km * 0.19, 2))
                cost_basis = float(c["prod"].cost_price or s["prod"].cost_price)
                cap = min(s["excess"], c["shortage"])
                # Pre-screen economically viable pairs before adding arc
                if cap * cost_basis - (350.0 + cap * unit_transport_cost) <= 0:
                    continue
                unit_cost_paise = int(round(unit_transport_cost * 100))
=======
                if (s["wh"].id, c["wh"].id, sku) in active_pairs:
                    continue
                dist_km = haversine_km(s["wh"].latitude, s["wh"].longitude, c["wh"].latitude, c["wh"].longitude)
                # Transport cost per unit in paise/INR scaled for integer OR-Tools cost
                unit_transport_cost = max(2.0, round(3.0 + dist_km * 0.19, 2))
                unit_cost_paise = int(round(unit_transport_cost * 100))
                cap = min(s["excess"], c["shortage"])
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
            unit_cost_basis = float(c["prod"].cost_price or s["prod"].cost_price)
            purchase_avoided = round(qty * unit_cost_basis, 2)
=======
            purchase_avoided = round(qty * float(c["prod"].unit_price), 2)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
            net_savings = round(purchase_avoided - transport_cost, 2)
            if net_savings <= 0:
                continue

            src_after = s["inv"].available_quantity - qty
            dst_after = c["inv"].available_quantity + qty
<<<<<<< HEAD
            src_cover = round(src_after / s["vel"], 1) if s["vel"] > 0.1 else 999.0
=======
            src_cover = round(src_after / max(s["vel"], 1.0), 1)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
=======
        db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
        if decision == "approved":
            src_dist = db.get(Distributor, transfer.source_distributor_id)
            dst_dist = db.get(Distributor, transfer.destination_distributor_id)
            if src_dist is None or not src_dist.is_active or dst_dist is None or not dst_dist.is_active:
                raise ValueError("Cannot approve transfer while a participating distributor is inactive.")
            src_wh = db.get(Warehouse, transfer.source_warehouse_id)
            dst_wh = db.get(Warehouse, transfer.destination_warehouse_id)
            if src_wh is None or not src_wh.is_active:
                raise ValueError("Cannot approve transfer while source warehouse is inactive.")
            if dst_wh is None or not dst_wh.is_active:
                raise ValueError("Cannot approve transfer while destination warehouse is inactive.")
            src_prod = db.get(Product, transfer.product_id)
            if src_prod is None or not src_prod.is_active:
                raise ValueError("Cannot approve transfer for an archived or missing product.")
        try:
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
            db.commit()
        except Exception:
            db.rollback()
            raise
    elif decision == "completed":
        if transfer.status != "approved":
            raise ValueError("Transfer must be approved before marking as completed.")

        src_dist = db.get(Distributor, transfer.source_distributor_id)
        dst_dist = db.get(Distributor, transfer.destination_distributor_id)
        if src_dist is None or not src_dist.is_active or dst_dist is None or not dst_dist.is_active:
            raise ValueError("Transfer participant distributor is missing or inactive.")

        src_wh = db.get(Warehouse, transfer.source_warehouse_id)
        dst_wh = db.get(Warehouse, transfer.destination_warehouse_id)
        if src_wh is None or not src_wh.is_active:
            raise ValueError("Source warehouse is missing or inactive.")
        if dst_wh is None or not dst_wh.is_active:
            raise ValueError("Destination warehouse is missing or inactive.")

        src_prod = db.get(Product, transfer.product_id)
        if src_prod is None or not src_prod.is_active:
            raise ValueError("Source product is missing or archived.")

=======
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
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        src_inv = db.scalar(
            select(Inventory).where(
                Inventory.warehouse_id == transfer.source_warehouse_id,
                Inventory.product_id == transfer.product_id,
            )
        )
<<<<<<< HEAD
        if src_inv is None or (src_inv.available_quantity - src_inv.reserved_quantity) < transfer.suggested_quantity:
            raise ValueError("Source warehouse no longer has sufficient unreserved stock to complete transfer.")

        if not _is_expiry_eligible_for_transfer(src_inv, src_prod):
            raise ValueError("Source stock is expired or too close to expiry to complete transfer.")

=======
        if src_inv is None or src_inv.available_quantity < transfer.suggested_quantity:
            raise ValueError("Source warehouse no longer has sufficient available stock to complete transfer.")

        # Locate destination product matching SKU (create if destination distributor didn't have SKU entry yet)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        dst_prod = db.scalar(
            select(Product).where(
                Product.distributor_id == transfer.destination_distributor_id,
                Product.sku == transfer.sku,
            )
        )
<<<<<<< HEAD
        if dst_prod is not None and not dst_prod.is_active:
            raise ValueError("Destination product is archived and cannot receive transferred stock.")

        qty = transfer.suggested_quantity
        dst_wh_units = db.scalar(
            select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(
                Inventory.warehouse_id == transfer.destination_warehouse_id
            )
        ) or 0
        if int(dst_wh_units) + qty > dst_wh.capacity_units:
            raise ValueError(
                f"Destination warehouse capacity ({dst_wh.capacity_units} units) would be exceeded by this transfer."
            )

        try:
            # Locate or create destination product/inventory only after all validations pass
            if dst_prod is None:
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
                log_audit(
                    db,
                    action="product.create",
                    entity_type="product",
                    entity_id=dst_prod.id,
                    distributor_id=transfer.destination_distributor_id,
                    user_id=actor_user_id,
                    user_email=actor_user_email,
                    details={"sku": dst_prod.sku, "source_transfer": transfer.transfer_code},
                )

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
            invalidate_forecasts(
                db,
                distributor_id=transfer.source_distributor_id,
                affected_pairs={(transfer.source_warehouse_id, transfer.product_id)},
            )
            invalidate_forecasts(
                db,
                distributor_id=transfer.destination_distributor_id,
                affected_pairs={(transfer.destination_warehouse_id, dst_prod.id)},
            )
            db.commit()
        except Exception:
            db.rollback()
            raise

        for d_id in {transfer.source_distributor_id, transfer.destination_distributor_id}:
            refresh_inventory_risks(db, distributor_id=d_id)
    else:
        raise ValueError("Unsupported decision type.")

=======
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
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(transfer)
    return transfer
