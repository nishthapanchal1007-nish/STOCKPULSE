from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

<<<<<<< HEAD
from app.core.deps import get_current_user, resolve_tenant_distributor_id, resolve_warehouse_scope
from app.database.connection import get_db
from app.database.models import Forecast, Product, User, Warehouse
=======
from app.core.deps import get_current_user, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import Forecast, Product, User
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from app.ml.forecasting import generate_demand_forecast
from app.schemas.analytics import ForecastOut, ForecastRequest

router = APIRouter(prefix="/forecast", tags=["Forecasting"])


<<<<<<< HEAD
def _authorize_warehouse_manager_locality(
    db: Session,
    *,
    current_user: User,
    tenant_id: int,
    locality: str | None,
) -> None:
    if current_user.role != "warehouse_manager":
        return
    loc_norm = locality.strip() if locality else ""
    if not loc_norm or loc_norm.lower() == "all":
        return
    warehouses = db.scalars(
        select(Warehouse).where(Warehouse.distributor_id == tenant_id, Warehouse.is_active.is_(True))
    ).all()
    matched = [w for w in warehouses if w.locality.strip().lower() == loc_norm.lower()]
    if not matched:
        raise HTTPException(status_code=404, detail=f"No active warehouse found for locality '{loc_norm}'.")
    if all(w.id != current_user.assigned_warehouse_id for w in matched):
        raise HTTPException(
            status_code=403,
            detail="Warehouse manager is restricted to their assigned warehouse locality.",
        )


=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
@router.post("/generate", response_model=ForecastOut)
def generate_forecast(
    payload: ForecastRequest,
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user, payload.warehouse_id)
    _authorize_warehouse_manager_locality(
        db,
        current_user=current_user,
        tenant_id=tenant_id,
        locality=payload.locality,
    )
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    try:
        result = generate_demand_forecast(
            db,
            distributor_id=tenant_id,
            product_id=payload.product_id,
<<<<<<< HEAD
            warehouse_id=scoped_warehouse_id,
=======
            warehouse_id=payload.warehouse_id,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
            locality=payload.locality,
            horizon_days=payload.horizon_days,
            persist=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ForecastOut(**result)


@router.get("", response_model=ForecastOut)
def get_or_generate_forecast(
    product_id: int = Query(...),
    horizon_days: int = Query(default=14),
    locality: str | None = Query(default=None),
    warehouse_id: int | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if horizon_days not in {7, 14, 30}:
        raise HTTPException(status_code=400, detail="horizon_days must be 7, 14, or 30.")
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user, warehouse_id)
    _authorize_warehouse_manager_locality(
        db,
        current_user=current_user,
        tenant_id=tenant_id,
        locality=locality,
    )
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    try:
        result = generate_demand_forecast(
            db,
            distributor_id=tenant_id,
            product_id=product_id,
<<<<<<< HEAD
            warehouse_id=scoped_warehouse_id,
            locality=locality,
            horizon_days=horizon_days,
            persist=False,
=======
            warehouse_id=warehouse_id,
            locality=locality,
            horizon_days=horizon_days,
            persist=True,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ForecastOut(**result)


@router.get("/history", response_model=list[ForecastOut])
def list_forecast_history(
    product_id: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    stmt = (
        select(Forecast, Product)
        .join(Product, Forecast.product_id == Product.id)
        .where(Forecast.distributor_id == tenant_id)
    )
<<<<<<< HEAD
    if scoped_warehouse_id is not None:
        stmt = stmt.where(Forecast.warehouse_id == scoped_warehouse_id)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    if product_id is not None:
        stmt = stmt.where(Forecast.product_id == product_id)
    rows = db.execute(stmt.order_by(Forecast.created_at.desc(), Forecast.id.desc()).limit(limit)).all()
    return [
        ForecastOut(
            id=f.id,
            source="illustrative" if f.is_demo_estimate else "live",
            model_used=f.model_used,
            is_demo_estimate=f.is_demo_estimate,
            history_days_count=f.history_days_count,
            locality=f.locality,
            product_id=f.product_id,
            product_name=p.name,
            sku=p.sku,
            horizon_days=f.horizon_days,
            predicted_demand=f.predicted_demand,
            current_stock=f.current_stock,
            expected_shortage=f.expected_shortage,
            expected_excess=f.expected_excess,
            recommended_reorder_qty=f.recommended_reorder_qty,
            confidence_score=f.confidence_score,
            trend_pct=f.trend_pct,
            stockout_date=f.stockout_date,
            notes=f.notes,
            points=f.series_json or [],
            drivers=f.drivers_json or [],
            created_at=f.created_at,
        )
        for f, p in rows
    ]
