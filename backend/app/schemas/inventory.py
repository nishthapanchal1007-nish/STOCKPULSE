from datetime import date, datetime
from typing import Literal

<<<<<<< HEAD
from pydantic import BaseModel, Field, model_validator
=======
from pydantic import BaseModel, Field
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=180)
    category: str = Field(min_length=2, max_length=80)
    brand: str = Field(default="StockPulse FMCG", max_length=100)
    unit_price: float = Field(ge=0.0)
    cost_price: float = Field(ge=0.0)
    expiry_date: date | None = None


class ProductUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=64)
    name: str | None = Field(default=None, min_length=2, max_length=180)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    brand: str | None = Field(default=None, max_length=100)
    unit_price: float | None = Field(default=None, ge=0.0)
    cost_price: float | None = Field(default=None, ge=0.0)
    expiry_date: date | None = None
    is_active: bool | None = None


class ProductOut(BaseModel):
    id: int
    distributor_id: int
    sku: str
    name: str
    category: str
    brand: str
    unit_price: float
    cost_price: float
    expiry_date: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class InventoryCreate(BaseModel):
    warehouse_id: int
    product_id: int
    rack_code: str | None = Field(default=None, max_length=24)
    batch_number: str = Field(default="B2026-01", max_length=64)
    available_quantity: int = Field(ge=0)
    reserved_quantity: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=80, ge=0)
    max_stock_level: int = Field(default=480, ge=1)
    expiry_date: date | None = None
    share_for_transfer: bool = True

<<<<<<< HEAD
    @model_validator(mode="after")
    def validate_stock_bounds(self) -> "InventoryCreate":
        if self.min_stock_level > self.max_stock_level:
            raise ValueError("min_stock_level must be less than or equal to max_stock_level.")
        return self

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

class InventoryAdjustRequest(BaseModel):
    movement_type: Literal["inbound", "outbound", "adjustment", "set"] = "adjustment"
    quantity: int = Field(description="Delta for inbound/outbound/adjustment, or target quantity for set")
    notes: str | None = Field(default=None, max_length=300)
    min_stock_level: int | None = Field(default=None, ge=0)
    max_stock_level: int | None = Field(default=None, ge=1)
    share_for_transfer: bool | None = None

<<<<<<< HEAD
    @model_validator(mode="after")
    def validate_stock_bounds(self) -> "InventoryAdjustRequest":
        if (
            self.min_stock_level is not None
            and self.max_stock_level is not None
            and self.min_stock_level > self.max_stock_level
        ):
            raise ValueError("min_stock_level must be less than or equal to max_stock_level.")
        return self

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

class InventoryOut(BaseModel):
    id: int
    distributor_id: int
    warehouse_id: int
    warehouse_name: str
    locality: str
    product_id: int
    sku: str
    product_name: str
    category: str
    unit_price: float
    cost_price: float
    rack_code: str | None
    batch_number: str
    available_quantity: int
    reserved_quantity: int
    min_stock_level: int
    max_stock_level: int
    expiry_date: date | None
    share_for_transfer: bool
    status: str
    cover_days: int
    recommended_action: str
    last_updated: datetime


class InventoryMovementOut(BaseModel):
    id: int
    inventory_id: int
    warehouse_id: int
    product_id: int
    movement_type: str
    quantity_delta: int
    previous_quantity: int
    new_quantity: int
    reference_type: str | None
    reference_id: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
