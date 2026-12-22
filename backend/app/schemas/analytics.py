from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SaleOut(BaseModel):
    id: int
    distributor_id: int
    upload_id: int | None
    warehouse_id: int
    warehouse_name: str | None = None
    product_id: int
    sku: str
    product_name: str
    quantity_sold: int
    selling_price: float
    total_revenue: float
    sales_date: date
    created_at: datetime


class SalesUploadOut(BaseModel):
    id: int
    filename: str
    file_type: str
    total_rows: int
    valid_rows: int
    duplicate_rows: int
    error_rows: int
    status: str
    errors: list[dict[str, Any]]
    created_at: datetime


class ForecastRequest(BaseModel):
    product_id: int
    warehouse_id: int | None = None
    locality: str | None = None
    horizon_days: Literal[7, 14, 30] = 14


class ForecastPointOut(BaseModel):
    day: int
    label: str
    historical: int | None = None
    predicted: int | None = None
    lower: int | None = None
    upper: int | None = None


class ForecastOut(BaseModel):
    id: int | None = None
    source: Literal["live", "illustrative"]
    model_used: str
    is_demo_estimate: bool
    history_days_count: int
    locality: str
    product_id: int
    product_name: str
    sku: str
    horizon_days: int
    predicted_demand: int
    current_stock: int
    expected_shortage: int
    expected_excess: int
    recommended_reorder_qty: int
    confidence_score: float
    trend_pct: float
    stockout_date: str | None
    notes: str | None = None
<<<<<<< HEAD
    eval_metrics: dict[str, Any] | None = None
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    points: list[ForecastPointOut]
    drivers: list[dict[str, Any]]
    created_at: datetime | None = None


class RiskOut(BaseModel):
    id: int
    distributor_id: int
    warehouse_id: int
    warehouse_name: str
    locality: str
    product_id: int
    sku: str
    product_name: str
    risk_category: Literal["stockout", "overstock", "expiry", "dead_stock"]
    risk_level: Literal["critical", "high", "medium", "low"]
    affected_quantity: int
    estimated_financial_impact: float
    confidence: float
    days_until_impact: int | None
    evidence: list[str]
    recommended_action: str
    is_resolved: bool
    detected_at: datetime


class TransferApprovalOut(BaseModel):
    id: int
    actor_user_id: int | None
    actor_distributor_id: int | None
    decision: str
    reason: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TransferRecommendationOut(BaseModel):
    id: int
    transfer_code: str
    source_distributor_id: int
    source_distributor_name: str
    destination_distributor_id: int
    destination_distributor_name: str
    source_warehouse_id: int
    source_warehouse_name: str
    destination_warehouse_id: int
    destination_warehouse_name: str
    product_id: int
    sku: str
    product_name: str
    suggested_quantity: int
    source_available_excess: int
    destination_shortage: int
    source_stock_after: int
    destination_stock_after: int
    source_reserve_cover_days: float
    reserve_policy_days: int
    distance_km: float
    eta_hours: float
    estimated_transport_cost: float
    estimated_purchase_avoided: float
    net_savings: float
    explanation: str
    solver_method: str
    status: str
    approvals: list[TransferApprovalOut] = []
    created_at: datetime
    updated_at: datetime


class TransferDecisionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=400)


class SimulationRequest(BaseModel):
    product_id: int
    warehouse_id: int | None = None
<<<<<<< HEAD
    scenario_type: Literal["transfer", "demand_surge", "reorder", "transport_cost", "supplier_delay", "stockout_transfer"] = "transfer"
=======
    scenario_type: Literal["transfer", "demand_surge", "reorder", "transport_cost", "supplier_delay"] = "transfer"
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    transfer_units: int = Field(default=0, ge=0, le=100_000)
    demand_change_pct: float = Field(default=0.0, ge=-80.0, le=300.0)
    reorder_units: int = Field(default=0, ge=0, le=100_000)
    transport_cost_change_pct: float = Field(default=0.0, ge=-50.0, le=300.0)
    horizon_days: Literal[7, 14, 30] = 14


class SimulationOut(BaseModel):
    scenario_type: str
    product_name: str
    warehouse_name: str
    baseline_stock: int
    projected_stock: int
    baseline_demand: int
    projected_demand: int
    expected_shortage: int
    expected_excess: int
    estimated_financial_impact: float
    potential_savings: float
    recommended_decision: str
    narrative: str
    metrics: list[dict[str, str]]
    mutated_inventory: bool = False


class NotificationOut(BaseModel):
    id: int
    category: str
    title: str
    message: str
    severity: str
    is_read: bool
    related_entity_type: str | None
    related_entity_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogOut(BaseModel):
    id: int
    user_email: str | None
    action: str
    entity_type: str
    entity_id: str
    details_json: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}
