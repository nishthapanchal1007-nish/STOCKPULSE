from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


PurchaseOrderStatus = Literal["draft", "submitted", "approved", "received", "cancelled"]


class PurchaseOrderCreate(BaseModel):
    warehouse_id: int
    product_id: int
    quantity: int = Field(gt=0, le=1_000_000)
    unit_cost: float | None = Field(default=None, ge=0.0)
    supplier_name: str | None = Field(default=None, max_length=160)
    supplier_reference: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=400)
    submit_immediately: bool = False


class PurchaseOrderUpdate(BaseModel):
    quantity: int | None = Field(default=None, gt=0, le=1_000_000)
    unit_cost: float | None = Field(default=None, ge=0.0)
    supplier_name: str | None = Field(default=None, max_length=160)
    supplier_reference: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=400)


class PurchaseOrderDecisionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=400)


class PurchaseOrderReceiveRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=400)
    batch_number: str | None = Field(default=None, max_length=64)


class PurchaseOrderOut(BaseModel):
    id: int
    po_code: str
    distributor_id: int
    warehouse_id: int
    warehouse_name: str
    locality: str
    product_id: int
    sku: str
    product_name: str
    quantity: int
    unit_cost: float
    total_cost: float
    supplier_name: str | None
    supplier_reference: str | None
    notes: str | None
    status: PurchaseOrderStatus
    created_by_user_id: int | None
    approved_by_user_id: int | None
    received_by_user_id: int | None
    submitted_at: datetime | None
    approved_at: datetime | None
    received_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
