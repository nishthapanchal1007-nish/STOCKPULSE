<<<<<<< HEAD
import secrets
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

<<<<<<< HEAD
from app.core.security import decode_access_token, password_token_fingerprint
=======
from app.core.security import decode_access_token
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from app.database.connection import get_db
from app.database.models import User

bearer_scheme = HTTPBearer(auto_error=False)
limiter = Limiter(key_func=get_remote_address)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed token payload.")
    user = db.get(User, int(user_id))
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or missing.")
<<<<<<< HEAD
    token_pv = payload.get("pv")
    if token_pv is not None and not secrets.compare_digest(
        str(token_pv), password_token_fingerprint(user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has been invalidated. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if credentials is None or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload is None or not payload.get("sub"):
        return None
    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        return None
<<<<<<< HEAD
    token_pv = payload.get("pv")
    if token_pv is not None and not secrets.compare_digest(
        str(token_pv), password_token_fingerprint(user.hashed_password)
    ):
        return None
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not authorized for this action.",
            )
        return current_user

    return _checker


def resolve_tenant_distributor_id(current_user: User, requested_distributor_id: int | None = None) -> int:
    """Enforce tenant isolation for distributor and warehouse_manager users."""
    if current_user.role == "admin":
        if requested_distributor_id is not None:
            return requested_distributor_id
        if current_user.distributor_id is not None:
            return current_user.distributor_id
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin must specify distributor_id for distributor-scoped queries.",
        )

    if current_user.distributor_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not linked to any distributor tenant.",
        )

    if requested_distributor_id is not None and requested_distributor_id != current_user.distributor_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant access denied: cannot access another distributor's private data.",
        )
    return current_user.distributor_id


<<<<<<< HEAD
def resolve_warehouse_scope(
    current_user: User,
    requested_warehouse_id: int | None = None,
) -> int | None:
    """Enforce assigned-warehouse scope for warehouse_manager users."""
    if current_user.role != "warehouse_manager":
        return requested_warehouse_id
    if current_user.assigned_warehouse_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Warehouse manager account has no assigned warehouse.",
        )
    if requested_warehouse_id is not None and requested_warehouse_id != current_user.assigned_warehouse_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Warehouse manager is restricted to their assigned warehouse.",
        )
    return current_user.assigned_warehouse_id


def enforce_warehouse_scope(current_user: User, warehouse_id: int) -> None:
    resolve_warehouse_scope(current_user, warehouse_id)
=======
def enforce_warehouse_scope(current_user: User, warehouse_id: int) -> None:
    if current_user.role == "warehouse_manager" and current_user.assigned_warehouse_id is not None:
        if current_user.assigned_warehouse_id != warehouse_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Warehouse manager is restricted to their assigned warehouse.",
            )
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
