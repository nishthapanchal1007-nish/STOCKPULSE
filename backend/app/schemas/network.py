from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class DistributorCreate(BaseModel):
    code: str | None = Field(default=None, max_length=48)
    name: str = Field(min_length=2, max_length=160)
    locality: str = Field(min_length=2, max_length=100)
    city: str = Field(default="Ahmedabad", max_length=100)
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, max_length=40)
    share_excess_stock: bool = True
    reserve_policy_days: int = Field(default=7, ge=1, le=60)


class DistributorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    locality: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    contact_email: EmailStr | None = None
    contact_phone: str | None = None
    share_excess_stock: bool | None = None
    reserve_policy_days: int | None = Field(default=None, ge=1, le=60)


class DistributorOut(BaseModel):
    id: int
    code: str
    name: str
    locality: str
    city: str
    contact_email: str | None
    contact_phone: str | None
    share_excess_stock: bool
    reserve_policy_days: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ConnectedDistributorOut(BaseModel):
    id: int
    code: str
    name: str
    locality: str
    city: str
    share_excess_stock: bool
    warehouse_count: int
    distance_km: float | None = None


class WarehouseCreate(BaseModel):
    code: str | None = Field(default=None, max_length=48)
    name: str = Field(min_length=2, max_length=160)
    address: str = Field(min_length=4, max_length=280)
    locality: str = Field(min_length=2, max_length=100)
    city: str = Field(default="Ahmedabad", max_length=100)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    capacity_units: int = Field(default=5000, ge=10, le=10_000_000)


class WarehouseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    address: str | None = Field(default=None, min_length=4, max_length=280)
    locality: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    capacity_units: int | None = Field(default=None, ge=10, le=10_000_000)
    is_active: bool | None = None


class WarehouseOut(BaseModel):
    id: int
    code: str
    distributor_id: int
    name: str
    address: str
    locality: str
    city: str
    latitude: float
    longitude: float
    capacity_units: int
    is_active: bool
    total_units: int = 0
    utilization_pct: float = 0.0
    created_at: datetime

    model_config = {"from_attributes": True}
