import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import Distributor, User, Warehouse
from app.schemas.network import (
    ConnectedDistributorOut,
    DistributorCreate,
    DistributorOut,
    DistributorUpdate,
)
from app.services.audit import log_audit
from app.utils.geo import haversine_km

router = APIRouter(prefix="/distributors", tags=["Distributors"])


@router.get("", response_model=list[DistributorOut])
def list_my_distributors(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        return db.scalars(select(Distributor).order_by(Distributor.id.asc())).all()
    if current_user.distributor_id is None:
        return []
    dist = db.get(Distributor, current_user.distributor_id)
    return [dist] if dist else []


@router.post("", response_model=DistributorOut, status_code=status.HTTP_201_CREATED)
def create_distributor(
    payload: DistributorCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    code = payload.code or f"dist-{uuid.uuid4().hex[:6]}"
    if db.scalar(select(Distributor).where(Distributor.code == code)):
        raise HTTPException(status_code=409, detail="Distributor code already exists.")

    dist = Distributor(
        code=code,
        name=payload.name.strip(),
        locality=payload.locality.strip(),
        city=payload.city.strip(),
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        share_excess_stock=payload.share_excess_stock,
        reserve_policy_days=payload.reserve_policy_days,
    )
    db.add(dist)
    db.flush()
    log_audit(
        db,
        action="distributor.create",
        entity_type="distributor",
        entity_id=dist.id,
        distributor_id=dist.id,
        user_id=current_user.id,
        user_email=current_user.email,
    )
    db.commit()
    db.refresh(dist)
    return dist


@router.get("/connected", response_model=list[ConnectedDistributorOut])
def list_connected_distributors(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Lists participating network distributors (excluding private stock quantities).
    Only distributors who opted in via share_excess_stock are visible as transfer peers.
    """
    my_wh = None
    if current_user.distributor_id is not None:
        my_wh = db.scalar(select(Warehouse).where(Warehouse.distributor_id == current_user.distributor_id))

    peers = db.scalars(
        select(Distributor)
        .where(Distributor.is_active.is_(True))
        .order_by(Distributor.id.asc())
    ).all()

    out: list[ConnectedDistributorOut] = []
    for p in peers:
        if not p.share_excess_stock and p.id != current_user.distributor_id and current_user.role != "admin":
            continue
        wh_list = db.scalars(select(Warehouse).where(Warehouse.distributor_id == p.id, Warehouse.is_active.is_(True))).all()
        dist_km = None
        if my_wh and wh_list and p.id != current_user.distributor_id:
            dist_km = haversine_km(my_wh.latitude, my_wh.longitude, wh_list[0].latitude, wh_list[0].longitude)
        out.append(
            ConnectedDistributorOut(
                id=p.id,
                code=p.code,
                name=p.name,
                locality=p.locality,
                city=p.city,
                share_excess_stock=p.share_excess_stock,
                warehouse_count=len(wh_list),
                distance_km=dist_km,
            )
        )
    return out


@router.get("/{distributor_id}", response_model=DistributorOut)
def get_distributor(
    distributor_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resolved_id = resolve_tenant_distributor_id(current_user, distributor_id)
    dist = db.get(Distributor, resolved_id)
    if dist is None:
        raise HTTPException(status_code=404, detail="Distributor not found.")
    return dist


@router.patch("/{distributor_id}", response_model=DistributorOut)
def update_distributor(
    distributor_id: int,
    payload: DistributorUpdate,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    resolved_id = resolve_tenant_distributor_id(current_user, distributor_id)
    dist = db.get(Distributor, resolved_id)
    if dist is None:
        raise HTTPException(status_code=404, detail="Distributor not found.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(dist, field, val)

    log_audit(
        db,
        action="distributor.update",
        entity_type="distributor",
        entity_id=dist.id,
        distributor_id=dist.id,
        user_id=current_user.id,
        user_email=current_user.email,
        details=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    db.refresh(dist)
    return dist
