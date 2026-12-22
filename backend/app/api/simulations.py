from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

<<<<<<< HEAD
from app.core.deps import get_current_user, resolve_tenant_distributor_id, resolve_warehouse_scope
=======
from app.core.deps import get_current_user, resolve_tenant_distributor_id
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from app.database.connection import get_db
from app.database.models import User
from app.ml.simulator import run_what_if_simulation
from app.schemas.analytics import SimulationOut, SimulationRequest
from app.services.audit import log_audit

router = APIRouter(prefix="/simulations", tags=["What-If Simulator"])


@router.post("", response_model=SimulationOut)
def simulate_scenario(
    payload: SimulationRequest,
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
<<<<<<< HEAD
    scoped_warehouse_id = resolve_warehouse_scope(current_user, payload.warehouse_id)
    sim_payload = (
        payload.model_copy(update={"warehouse_id": scoped_warehouse_id})
        if scoped_warehouse_id is not None and payload.warehouse_id is None
        else payload
    )
    try:
        result = run_what_if_simulation(
            db,
            distributor_id=tenant_id,
            payload=sim_payload,
            caller_role=current_user.role,
        )
=======
    try:
        result = run_what_if_simulation(db, distributor_id=tenant_id, payload=payload)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    log_audit(
        db,
        action="simulation.run",
        entity_type="simulation",
        entity_id=f"prod-{payload.product_id}",
        distributor_id=tenant_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details=payload.model_dump(),
    )
    db.commit()
    return SimulationOut(**result)
