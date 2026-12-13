from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database.connection import get_db
from app.database.models import User
from app.schemas.auth import UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=list[UserOut])
def list_users(
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    stmt = select(User).order_by(User.id.asc())
    if current_user.role != "admin":
        stmt = stmt.where(User.distributor_id == current_user.distributor_id)
    return db.scalars(stmt).all()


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
    db.refresh(user)
    return user
