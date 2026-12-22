<<<<<<< HEAD
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles, resolve_tenant_distributor_id
from app.core.security import hash_password
from app.database.connection import get_db
from app.database.models import Distributor, User, Warehouse
from app.schemas.auth import UserCreate, UserOut, UserUpdate
from app.services.audit import log_audit
=======
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database.connection import get_db
from app.database.models import User
from app.schemas.auth import UserOut, UserUpdate
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

router = APIRouter(prefix="/users", tags=["Users"])


<<<<<<< HEAD
def _validate_warehouse_assignment(
    db: Session,
    *,
    warehouse_id: int,
    target_distributor_id: int | None,
) -> Warehouse:
    wh = db.get(Warehouse, warehouse_id)
    if wh is None:
        raise HTTPException(status_code=404, detail="Assigned warehouse not found.")
    if target_distributor_id is not None and wh.distributor_id != target_distributor_id:
        raise HTTPException(status_code=403, detail="Cannot assign a warehouse belonging to another distributor.")
    if not wh.is_active:
        raise HTTPException(status_code=400, detail="Cannot assign an inactive warehouse.")
    return wh


=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
@router.get("", response_model=list[UserOut])
def list_users(
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    stmt = select(User).order_by(User.id.asc())
    if current_user.role != "admin":
        stmt = stmt.where(User.distributor_id == current_user.distributor_id)
    return db.scalars(stmt).all()


<<<<<<< HEAD
@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    email_norm = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == email_norm)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

    if current_user.role != "admin":
        if payload.role == "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can provision admin accounts.",
            )
        target_distributor_id: int | None = resolve_tenant_distributor_id(current_user, payload.distributor_id)
    else:
        if payload.role == "admin":
            target_distributor_id = payload.distributor_id
        else:
            target_distributor_id = (
                payload.distributor_id if payload.distributor_id is not None else current_user.distributor_id
            )
            if target_distributor_id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="distributor_id is required for distributor or warehouse_manager accounts.",
                )

    if target_distributor_id is not None:
        dist = db.get(Distributor, target_distributor_id)
        if dist is None:
            raise HTTPException(status_code=404, detail="Distributor not found.")
        if not dist.is_active:
            raise HTTPException(status_code=400, detail="Distributor is inactive.")

    if payload.role == "warehouse_manager":
        if payload.assigned_warehouse_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Warehouse manager accounts require an active assigned_warehouse_id.",
            )
        _validate_warehouse_assignment(
            db,
            warehouse_id=payload.assigned_warehouse_id,
            target_distributor_id=target_distributor_id,
        )
    elif payload.assigned_warehouse_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="assigned_warehouse_id can only be set for warehouse_manager accounts.",
        )

    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        distributor_id=target_distributor_id,
        assigned_warehouse_id=payload.assigned_warehouse_id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    log_audit(
        db,
        action="user.create",
        entity_type="user",
        entity_id=user.id,
        distributor_id=user.distributor_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details={
            "email": user.email,
            "role": user.role,
            "assigned_warehouse_id": user.assigned_warehouse_id,
        },
    )
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(user)
    return user


=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if current_user.role != "admin" and current_user.id != user.id:
        if current_user.role != "distributor" or user.distributor_id != current_user.distributor_id:
            raise HTTPException(status_code=403, detail="Cross-tenant access denied.")
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
<<<<<<< HEAD
    if current_user.role != "admin":
        if user.distributor_id != current_user.distributor_id or user.role == "admin":
            raise HTTPException(status_code=403, detail="Cross-tenant access denied.")

    updates = payload.model_dump(exclude_unset=True)
    if current_user.role != "admin":
        if "role" in updates and updates["role"] != user.role:
            raise HTTPException(status_code=403, detail="Only administrators can change user roles.")
        if "is_active" in updates and updates["is_active"] != user.is_active:
            raise HTTPException(status_code=403, detail="Only administrators can change account active status.")

    next_role = updates["role"] if ("role" in updates and current_user.role == "admin") else user.role
    if "assigned_warehouse_id" in updates:
        next_wh_id = updates["assigned_warehouse_id"]
    elif next_role != user.role and next_role != "warehouse_manager":
        next_wh_id = None
    else:
        next_wh_id = user.assigned_warehouse_id

    if next_wh_id is not None:
        if next_role != "warehouse_manager":
            raise HTTPException(
                status_code=400,
                detail="assigned_warehouse_id can only be set for warehouse_manager accounts.",
            )
        _validate_warehouse_assignment(
            db,
            warehouse_id=next_wh_id,
            target_distributor_id=user.distributor_id,
        )
    elif next_role == "warehouse_manager" and "role" in updates and user.role != "warehouse_manager":
        raise HTTPException(
            status_code=400,
            detail="Changing role to warehouse_manager requires an active assigned_warehouse_id.",
        )

    audit_changes: dict[str, object] = {}
    if "full_name" in updates and updates["full_name"] is not None:
        clean_name = updates["full_name"].strip()
        if clean_name != user.full_name:
            user.full_name = clean_name
            audit_changes["full_name"] = clean_name
    if next_role != user.role:
        audit_changes["role"] = {"from": user.role, "to": next_role}
        user.role = next_role
    if next_wh_id != user.assigned_warehouse_id:
        audit_changes["assigned_warehouse_id"] = {"from": user.assigned_warehouse_id, "to": next_wh_id}
        user.assigned_warehouse_id = next_wh_id
    if "is_active" in updates and updates["is_active"] is not None and current_user.role == "admin":
        if updates["is_active"] != user.is_active:
            audit_changes["is_active"] = {"from": user.is_active, "to": updates["is_active"]}
            user.is_active = updates["is_active"]

    if audit_changes:
        log_audit(
            db,
            action="user.update",
            entity_type="user",
            entity_id=user.id,
            distributor_id=user.distributor_id,
            user_id=current_user.id,
            user_email=current_user.email,
            details=audit_changes,
        )
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
=======
    if current_user.role != "admin" and user.distributor_id != current_user.distributor_id:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.assigned_warehouse_id is not None:
        user.assigned_warehouse_id = payload.assigned_warehouse_id
    if payload.is_active is not None and current_user.role == "admin":
        user.is_active = payload.is_active
    if payload.role is not None and current_user.role == "admin":
        user.role = payload.role

    db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(user)
    return user
