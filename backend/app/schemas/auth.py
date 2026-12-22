from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

UserRole = Literal["admin", "distributor", "warehouse_manager"]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: UserRole = "distributor"
    distributor_name: str | None = Field(default=None, max_length=160)
    locality: str = Field(default="Naroda", max_length=100)
    city: str = Field(default="Ahmedabad", max_length=100)
    distributor_id: int | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    distributor_id: int | None
    assigned_warehouse_id: int | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


<<<<<<< HEAD
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: UserRole = "warehouse_manager"
    distributor_id: int | None = None
    assigned_warehouse_id: int | None = None


=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    role: UserRole | None = None
    is_active: bool | None = None
    assigned_warehouse_id: int | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
