from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, resolve_tenant_distributor_id, resolve_warehouse_scope
from app.database.connection import get_db
from app.database.models import InventoryRisk, Product, User, Warehouse
from app.ml.risk_detector import refresh_inventory_risks
from app.schemas.analytics import RiskOut

router = APIRouter(prefix="/risks", tags=["Risk Radar"])


def _serialize_risk(r: InventoryRisk, prod: Product, wh: Warehouse) -> RiskOut:
    return RiskOut(
        id=r.id,
        distributor_id=r.distributor_id,
        warehouse_id=r.warehouse_id,
        warehouse_name=wh.name,
        locality=wh.locality,
        product_id=r.product_id,
        sku=prod.sku,
        product_name=prod.name,
        risk_category=r.risk_category,  # type: ignore[arg-type]
        risk_level=r.risk_level,  # type: ignore[arg-type]
        affected_quantity=r.affected_quantity,
        estimated_financial_impact=r.estimated_financial_impact,
        confidence=r.confidence,
        days_until_impact=r.days_until_impact,
        evidence=r.evidence_json or [],
        recommended_action=r.recommended_action,
        is_resolved=r.is_resolved,
        detected_at=r.detected_at,
    )


@router.get("", response_model=list[RiskOut])
def list_risks(
    category: str | None = Query(default=None),
    location: str | None = Query(default=None),
    warehouse_id: int | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    scoped_warehouse_id = resolve_warehouse_scope(current_user, warehouse_id)
    stmt = (
        select(InventoryRisk, Product, Warehouse)
        .join(Product, InventoryRisk.product_id == Product.id)
        .join(Warehouse, InventoryRisk.warehouse_id == Warehouse.id)
        .where(
            InventoryRisk.distributor_id == tenant_id,
            InventoryRisk.is_resolved.is_(False),
            Product.is_active.is_(True),
            Warehouse.is_active.is_(True),
        )
    )
    if scoped_warehouse_id is not None:
        stmt = stmt.where(InventoryRisk.warehouse_id == scoped_warehouse_id)
    if category and category.lower() != "all":
        stmt = stmt.where(InventoryRisk.risk_category == category.lower())
    if location and location.lower() != "all":
        stmt = stmt.where(Warehouse.locality.ilike(f"%{location}%"))

    rows = db.execute(stmt.order_by(InventoryRisk.estimated_financial_impact.desc())).all()
    return [_serialize_risk(r, prod, wh) for r, prod, wh in rows]


@router.post("/scan", response_model=list[RiskOut])
def scan_inventory_risks(
    warehouse_id: int | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    scoped_warehouse_id = resolve_warehouse_scope(current_user, warehouse_id)
    is_wh_manager = current_user.role == "warehouse_manager"
    risks = refresh_inventory_risks(
        db,
        distributor_id=tenant_id,
        warehouse_id=scoped_warehouse_id,
        notify=not is_wh_manager,
    )
    if not risks:
        return []
    stmt = (
        select(InventoryRisk, Product, Warehouse)
        .join(Product, InventoryRisk.product_id == Product.id)
        .join(Warehouse, InventoryRisk.warehouse_id == Warehouse.id)
        .where(
            InventoryRisk.distributor_id == tenant_id,
            InventoryRisk.is_resolved.is_(False),
            Product.is_active.is_(True),
            Warehouse.is_active.is_(True),
        )
    )
    if scoped_warehouse_id is not None:
        stmt = stmt.where(InventoryRisk.warehouse_id == scoped_warehouse_id)
    rows = db.execute(stmt.order_by(InventoryRisk.estimated_financial_impact.desc())).all()
    return [_serialize_risk(r, prod, wh) for r, prod, wh in rows]
