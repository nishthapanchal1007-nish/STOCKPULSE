from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import client_ip, get_current_user, limiter
from app.core.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
<<<<<<< HEAD
    password_token_fingerprint,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    verify_password,
)
from app.database.connection import get_db
from app.database.models import Distributor, User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)
from app.services.audit import log_audit

<<<<<<< HEAD

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

    if payload.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration as admin is disabled. Contact system administrator.",
        )

<<<<<<< HEAD
    if payload.role == "warehouse_manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Warehouse manager accounts must be provisioned by an authenticated distributor or administrator.",
        )

    if payload.distributor_id is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot attach self-registration to an existing distributor tenant.",
        )

    dist_name = payload.distributor_name or f"{payload.full_name} Distributors"
    code = f"dist-{uuid.uuid4().hex[:6]}"
    dist = Distributor(
        code=code,
        name=dist_name,
        locality=payload.locality,
        city=payload.city,
        contact_email=payload.email.lower(),
        share_excess_stock=True,
        reserve_policy_days=7,
    )
    db.add(dist)
    db.flush()
    distributor_id = dist.id
=======
    distributor_id = payload.distributor_id
    if payload.role == "distributor":
        if distributor_id is None:
            dist_name = payload.distributor_name or f"{payload.full_name} Distributors"
            code = f"dist-{uuid.uuid4().hex[:6]}"
            dist = Distributor(
                code=code,
                name=dist_name,
                locality=payload.locality,
                city=payload.city,
                contact_email=payload.email.lower(),
                share_excess_stock=True,
                reserve_policy_days=7,
            )
            db.add(dist)
            db.flush()
            distributor_id = dist.id
        else:
            dist = db.get(Distributor, distributor_id)
            if dist is None:
                raise HTTPException(status_code=404, detail="Specified distributor not found.")
    elif payload.role == "warehouse_manager":
        if distributor_id is None:
            raise HTTPException(
                status_code=400,
                detail="Warehouse manager registration requires a distributor_id.",
            )
        if db.get(Distributor, distributor_id) is None:
            raise HTTPException(status_code=404, detail="Specified distributor not found.")
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        distributor_id=distributor_id,
    )
    db.add(user)
    db.flush()

    log_audit(
        db,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        distributor_id=distributor_id,
        user_id=user.id,
        user_email=user.email,
        details={"role": user.role},
        ip_address=client_ip(request),
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        user.id,
<<<<<<< HEAD
        extra_claims={
            "role": user.role,
            "distributor_id": user.distributor_id,
            "pv": password_token_fingerprint(user.hashed_password),
        },
=======
        extra_claims={"role": user.role, "distributor_id": user.distributor_id},
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    )
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    log_audit(
        db,
        action="auth.login",
        entity_type="user",
        entity_id=user.id,
        distributor_id=user.distributor_id,
        user_id=user.id,
        user_email=user.email,
        ip_address=client_ip(request),
    )
    db.commit()

    token = create_access_token(
        user.id,
<<<<<<< HEAD
        extra_claims={
            "role": user.role,
            "distributor_id": user.distributor_id,
            "pv": password_token_fingerprint(user.hashed_password),
        },
=======
        extra_claims={"role": user.role, "distributor_id": user.distributor_id},
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    )
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_audit(
        db,
        action="auth.logout",
        entity_type="user",
        entity_id=current_user.id,
        distributor_id=current_user.distributor_id,
        user_id=current_user.id,
        user_email=current_user.email,
        ip_address=client_ip(request),
    )
    db.commit()
    return {"message": "Logged out successfully. Discard token on client."}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(request: Request, payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    response: dict = {
        "message": "If an account exists for that email, a password reset link/token has been issued."
    }
<<<<<<< HEAD
    if user is not None and user.is_active:
=======
    if user is not None:
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        raw_token, token_hash = generate_reset_token()
        user.reset_token_hash = token_hash
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
        )
        log_audit(
            db,
            action="auth.forgot_password",
            entity_type="user",
            entity_id=user.id,
            distributor_id=user.distributor_id,
            user_id=user.id,
            user_email=user.email,
            ip_address=client_ip(request),
        )
        db.commit()
        if settings.DEBUG and not settings.SMTP_HOST:
            response["dev_reset_token"] = raw_token
    return response


@router.post("/reset-password")
@limiter.limit("10/minute")
def reset_password(request: Request, payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hash_reset_token(payload.token)
    user = db.scalar(select(User).where(User.reset_token_hash == token_hash))
    if user is None or user.reset_token_expires_at is None:
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")
<<<<<<< HEAD
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    expires_at = user.reset_token_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Password reset token has expired.")

    user.hashed_password = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    log_audit(
        db,
        action="auth.reset_password",
        entity_type="user",
        entity_id=user.id,
        distributor_id=user.distributor_id,
        user_id=user.id,
        user_email=user.email,
        ip_address=client_ip(request),
    )
    db.commit()
    return {"message": "Password updated successfully."}
