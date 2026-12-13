from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database.connection import get_db
from app.database.models import Distributor, StockTransferRequest, User, Warehouse
from app.ml.redistribution import apply_transfer_decision, generate_redistribution_recommendations
from app.schemas.analytics import (
    TransferApprovalOut,
    TransferDecisionRequest,
    TransferRecommendationOut,
)

router = APIRouter(prefix="/transfers", tags=["Stock Redistribution"])


def _serialize_transfer(db: Session, t: StockTransferRequest) -> TransferRecommendationOut:
    src_dist = db.get(Distributor, t.source_distributor_id)
    dst_dist = db.get(Distributor, t.destination_distributor_id)
    src_wh = db.get(Warehouse, t.source_warehouse_id)
    dst_wh = db.get(Warehouse, t.destination_warehouse_id)
    return TransferRecommendationOut(
        id=t.id,
        transfer_code=t.transfer_code,
        source_distributor_id=t.source_distributor_id,
        source_distributor_name=src_dist.name if src_dist else f"Distributor #{t.source_distributor_id}",
        destination_distributor_id=t.destination_distributor_id,
        destination_distributor_name=dst_dist.name if dst_dist else f"Distributor #{t.destination_distributor_id}",
        source_warehouse_id=t.source_warehouse_id,
        source_warehouse_name=src_wh.name if src_wh else f"Warehouse #{t.source_warehouse_id}",
        destination_warehouse_id=t.destination_warehouse_id,
        destination_warehouse_name=dst_wh.name if dst_wh else f"Warehouse #{t.destination_warehouse_id}",
        product_id=t.product_id,
        sku=t.sku,
        product_name=t.product_name,
        suggested_quantity=t.suggested_quantity,
        source_available_excess=t.source_available_excess,
        destination_shortage=t.destination_shortage,
        source_stock_after=t.source_stock_after,
        destination_stock_after=t.destination_stock_after,
        source_reserve_cover_days=t.source_reserve_cover_days,
        reserve_policy_days=t.reserve_policy_days,
        distance_km=t.distance_km,
        eta_hours=t.eta_hours,
        estimated_transport_cost=t.estimated_transport_cost,
        estimated_purchase_avoided=t.estimated_purchase_avoided,
        net_savings=t.net_savings,
        explanation=t.explanation,
        solver_method=t.solver_method,
        status=t.status,
        approvals=[TransferApprovalOut.model_validate(a) for a in t.approvals],
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


def _authorize_transfer_participant(current_user: User, t: StockTransferRequest) -> None:
    if current_user.role == "admin":
        return
    if current_user.distributor_id not in {t.source_distributor_id, t.destination_distributor_id}:
        raise HTTPException(
            status_code=403,
            detail="You are not an authorized party to this stock transfer.",
        )


@router.get("", response_model=list[TransferRecommendationOut])
def list_transfers(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(StockTransferRequest)
    if current_user.role != "admin":
        stmt = stmt.where(
            or_(
                StockTransferRequest.source_distributor_id == current_user.distributor_id,
                StockTransferRequest.destination_distributor_id == current_user.distributor_id,
            )
        )
    if status_filter and status_filter.lower() != "all":
        stmt = stmt.where(StockTransferRequest.status == status_filter.lower())
    rows = db.scalars(stmt.order_by(StockTransferRequest.created_at.desc(), StockTransferRequest.id.desc())).all()
    return [_serialize_transfer(db, t) for t in rows]


@router.post("/recommendations/generate", response_model=list[TransferRecommendationOut])
def run_redistribution_optimizer(
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    created = generate_redistribution_recommendations(db)
    if current_user.role != "admin":
        created = [
            t
            for t in created
            if current_user.distributor_id in {t.source_distributor_id, t.destination_distributor_id}
        ]
    return [_serialize_transfer(db, t) for t in created]


@router.post("/{transfer_id}/approve", response_model=TransferRecommendationOut)
def approve_transfer(
    transfer_id: int,
    payload: TransferDecisionRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    t = db.get(StockTransferRequest, transfer_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Transfer request not found.")
    _authorize_transfer_participant(current_user, t)
    try:
        updated = apply_transfer_decision(
            db,
            transfer=t,
            decision="approved",
            actor_user_id=current_user.id,
            actor_user_email=current_user.email,
            actor_distributor_id=current_user.distributor_id,
            reason=payload.reason if payload else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize_transfer(db, updated)


@router.post("/{transfer_id}/reject", response_model=TransferRecommendationOut)
def reject_transfer(
    transfer_id: int,
    payload: TransferDecisionRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    t = db.get(StockTransferRequest, transfer_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Transfer request not found.")
    _authorize_transfer_participant(current_user, t)
    try:
        updated = apply_transfer_decision(
            db,
            transfer=t,
            decision="rejected",
            actor_user_id=current_user.id,
            actor_user_email=current_user.email,
            actor_distributor_id=current_user.distributor_id,
            reason=payload.reason if payload else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize_transfer(db, updated)


@router.post("/{transfer_id}/complete", response_model=TransferRecommendationOut)
def complete_transfer(
    transfer_id: int,
    payload: TransferDecisionRequest | None = None,
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    t = db.get(StockTransferRequest, transfer_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Transfer request not found.")
    _authorize_transfer_participant(current_user, t)
    try:
        updated = apply_transfer_decision(
            db,
            transfer=t,
            decision="completed",
            actor_user_id=current_user.id,
            actor_user_email=current_user.email,
            actor_distributor_id=current_user.distributor_id,
            reason=payload.reason if payload else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize_transfer(db, updated)
