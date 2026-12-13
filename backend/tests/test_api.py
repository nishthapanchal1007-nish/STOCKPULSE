import io
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.connection import Base, get_db
from app.database.models import Inventory
from app.database.seed import seed_database
from app.main import app


@pytest.fixture(scope="module")
def client_and_session():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    with TestingSession() as s:
        seed_database(s)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSession

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health(client_and_session):
    client, _ = client_and_session
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_register_reset_and_tenant_isolation(client_and_session):
    client, _ = client_and_session

    # Register a new distributor
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "new-dist@stockpulse.ai",
            "password": "StrongPassword123",
            "full_name": "Meera Nair",
            "role": "distributor",
            "distributor_name": "Nair Logistics",
            "locality": "Vastrapur",
        },
    )
    assert reg.status_code == 201, reg.text
    token_new = reg.json()["access_token"]

    # Admin self-registration blocked
    bad_reg = client.post(
        "/api/auth/register",
        json={
            "email": "hack@stockpulse.ai",
            "password": "StrongPassword123",
            "full_name": "Hacker",
            "role": "admin",
        },
    )
    assert bad_reg.status_code == 403

    # Forgot + reset password flow
    forgot = client.post("/api/auth/forgot-password", json={"email": "new-dist@stockpulse.ai"})
    assert forgot.status_code == 200
    reset_tok = forgot.json()["dev_reset_token"]
    reset = client.post(
        "/api/auth/reset-password",
        json={"token": reset_tok, "new_password": "UpdatedPassword456"},
    )
    assert reset.status_code == 200
    _login(client, "new-dist@stockpulse.ai", "UpdatedPassword456")

    # Tenant isolation: Distributor A cannot view Distributor B's private inventory or products
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    cross = client.get(
        "/api/inventory?distributor_id=2",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert cross.status_code == 403

    # Warehouse manager scoped to assigned warehouse
    token_wh = _login(client, "wh-a@stockpulse.ai", "Demo@1234")
    inv_list = client.get("/api/inventory", headers={"Authorization": f"Bearer {token_wh}"}).json()
    gota_item = next(i for i in inv_list if i["locality"] == "Gota")
    denied_adj = client.patch(
        f"/api/inventory/{gota_item['id']}/adjust",
        json={"movement_type": "inbound", "quantity": 10},
        headers={"Authorization": f"Bearer {token_wh}"},
    )
    assert denied_adj.status_code == 403

    _ = token_new


def test_product_crud_and_negative_inventory_guard(client_and_session):
    client, _ = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    headers = {"Authorization": f"Bearer {token_a}"}

    created = client.post(
        "/api/products",
        json={
            "sku": "BEV-999-TST",
            "name": "Sparkling Lime 300 ml",
            "category": "Beverages",
            "unit_price": 25.0,
            "cost_price": 17.0,
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    prod_id = created.json()["id"]

    # Add inventory and verify negative reduction is blocked
    whs = client.get("/api/warehouses", headers=headers).json()
    inv_res = client.post(
        "/api/inventory",
        json={
            "warehouse_id": whs[0]["id"],
            "product_id": prod_id,
            "available_quantity": 20,
            "min_stock_level": 10,
            "max_stock_level": 100,
        },
        headers=headers,
    )
    assert inv_res.status_code == 201
    inv_id = inv_res.json()["id"]

    neg = client.patch(
        f"/api/inventory/{inv_id}/adjust",
        json={"movement_type": "outbound", "quantity": 50},
        headers=headers,
    )
    assert neg.status_code == 400

    # Forecast on brand-new product with 0 sales honestly returns demo_insufficient_data
    fc = client.get(f"/api/forecast?product_id={prod_id}&horizon_days=7", headers=headers)
    assert fc.status_code == 200
    assert fc.json()["is_demo_estimate"] is True
    assert fc.json()["model_used"] == "demo_insufficient_data"

    # Delete/archive product
    deleted = client.delete(f"/api/products/{prod_id}", headers=headers)
    assert deleted.status_code == 200


def test_sales_csv_upload_and_duplicate_detection(client_and_session):
    client, _ = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    headers = {"Authorization": f"Bearer {token_a}"}

    csv_body = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price\n"
        "BEV-500-CL,Beverage 500 ml,19,2026-12-11,Naroda,34.0\n"
        "BEV-500-CL,Beverage 500 ml,19,2026-12-11,Naroda,34.0\n"
        "UNKNOWN-SKU,Mystery Item,5,2026-12-11,Naroda,10.0\n"
    )
    res = client.post(
        "/api/sales/upload",
        files={"file": ("test_sales.csv", io.BytesIO(csv_body.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["valid_rows"] == 1
    assert data["duplicate_rows"] == 1
    assert data["error_rows"] == 1
    assert len(data["errors"]) == 1


def test_forecast_risks_simulation_and_transfer_workflow(client_and_session):
    client, TestingSession = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    token_b = _login(client, "dist-b@stockpulse.ai", "Demo@1234")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 1. XGBoost forecast on seeded 35-day sales
    prods_a = client.get("/api/products", headers=headers_a).json()
    bev_a = next(p for p in prods_a if p["sku"] == "BEV-500-CL")
    fc = client.get(f"/api/forecast?product_id={bev_a['id']}&horizon_days=14", headers=headers_a)
    assert fc.status_code == 200
    assert fc.json()["model_used"] == "xgboost"
    assert fc.json()["is_demo_estimate"] is False

    # 2. Risk scan
    risks = client.post("/api/risks/scan", headers=headers_a)
    assert risks.status_code == 200
    assert len(risks.json()) > 0

    # 3. Non-mutating what-if simulation
    inv_before = client.get("/api/inventory", headers=headers_a).json()
    bev_inv_before = next(i for i in inv_before if i["sku"] == "BEV-500-CL")["available_quantity"]
    sim = client.post(
        "/api/simulations",
        json={
            "product_id": bev_a["id"],
            "scenario_type": "transfer",
            "transfer_units": 100,
            "demand_change_pct": 20,
            "horizon_days": 14,
        },
        headers=headers_a,
    )
    assert sim.status_code == 200
    assert sim.json()["mutated_inventory"] is False
    inv_after_sim = client.get("/api/inventory", headers=headers_a).json()
    assert next(i for i in inv_after_sim if i["sku"] == "BEV-500-CL")["available_quantity"] == bev_inv_before

    # 4. Complete transfer workflow: Pending -> Approved -> Completed updates DB inventory
    transfers = client.get("/api/transfers", headers=headers_a).json()
    bev_tr = next(t for t in transfers if t["sku"] == "BEV-500-CL" and t["status"] == "pending")
    qty = bev_tr["suggested_quantity"]

    inv_b_before = next(
        i["available_quantity"]
        for i in client.get("/api/inventory", headers=headers_b).json()
        if i["sku"] == "BEV-500-CL"
    )

    approved = client.post(f"/api/transfers/{bev_tr['id']}/approve", json={"reason": "Approved for dispatch"}, headers=headers_b)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    completed = client.post(f"/api/transfers/{bev_tr['id']}/complete", json={"reason": "Delivered"}, headers=headers_a)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    inv_a_after = next(
        i["available_quantity"]
        for i in client.get("/api/inventory", headers=headers_a).json()
        if i["sku"] == "BEV-500-CL"
    )
    inv_b_after = next(
        i["available_quantity"]
        for i in client.get("/api/inventory", headers=headers_b).json()
        if i["sku"] == "BEV-500-CL"
    )
    assert inv_a_after == bev_inv_before - qty
    assert inv_b_after == inv_b_before + qty

    # 5. Dashboard summary & notifications
    dash = client.get("/api/dashboard/summary", headers=headers_a)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_products"] >= 8
    notifs = client.get("/api/notifications", headers=headers_a)
    assert notifs.status_code == 200
    assert len(notifs.json()) > 0
    _ = TestingSession
    _ = Inventory
