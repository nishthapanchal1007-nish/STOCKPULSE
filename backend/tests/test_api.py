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


<<<<<<< HEAD
_TOKEN_CACHE: dict[tuple[int, str, str], str] = {}


def _login(client: TestClient, email: str, password: str) -> str:
    key = (id(client), email, password)
    if key in _TOKEN_CACHE:
        return _TOKEN_CACHE[key]
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    _TOKEN_CACHE[key] = token
    return token
=======
def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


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

<<<<<<< HEAD
    # Admin and warehouse_manager self-registration or joining existing distributor blocked
=======
    # Admin self-registration blocked
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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

<<<<<<< HEAD
    bad_wh_reg = client.post(
        "/api/auth/register",
        json={
            "email": "wh-hack@stockpulse.ai",
            "password": "StrongPassword123",
            "full_name": "WH Hacker",
            "role": "warehouse_manager",
            "distributor_id": 1,
        },
    )
    assert bad_wh_reg.status_code == 403

    bad_join = client.post(
        "/api/auth/register",
        json={
            "email": "join-hack@stockpulse.ai",
            "password": "StrongPassword123",
            "full_name": "Join Hacker",
            "role": "distributor",
            "distributor_id": 1,
        },
    )
    assert bad_join.status_code == 403

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    # Forgot + reset password flow
    forgot = client.post("/api/auth/forgot-password", json={"email": "new-dist@stockpulse.ai"})
    assert forgot.status_code == 200
    reset_tok = forgot.json()["dev_reset_token"]
    reset = client.post(
        "/api/auth/reset-password",
        json={"token": reset_tok, "new_password": "UpdatedPassword456"},
    )
    assert reset.status_code == 200
<<<<<<< HEAD
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_new}"}).status_code == 401
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    dist_inv_list = client.get("/api/inventory", headers={"Authorization": f"Bearer {token_a}"}).json()
    inv_list = client.get("/api/inventory", headers={"Authorization": f"Bearer {token_wh}"}).json()
    assert len(inv_list) >= 1
    assert all(i["locality"] == "Naroda" for i in inv_list)
    gota_item = next(i for i in dist_inv_list if i["locality"] == "Gota")
=======
    inv_list = client.get("/api/inventory", headers={"Authorization": f"Bearer {token_wh}"}).json()
    gota_item = next(i for i in inv_list if i["locality"] == "Gota")
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    denied_adj = client.patch(
        f"/api/inventory/{gota_item['id']}/adjust",
        json={"movement_type": "inbound", "quantity": 10},
        headers={"Authorization": f"Bearer {token_wh}"},
    )
    assert denied_adj.status_code == 403

<<<<<<< HEAD
    denied_wh_edit = client.patch(
        f"/api/warehouses/{gota_item['warehouse_id']}",
        json={"name": "Hijacked Gota"},
        headers={"Authorization": f"Bearer {token_wh}"},
    )
    assert denied_wh_edit.status_code == 403

    # Warehouse manager inventory movement access scoped to assigned warehouse only
    naroda_item = next(i for i in inv_list if i["locality"] == "Naroda")
    gota_adj = client.patch(
        f"/api/inventory/{gota_item['id']}/adjust",
        json={"movement_type": "inbound", "quantity": 1, "notes": "Audit Gota movement"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert gota_adj.status_code == 200
    naroda_adj = client.patch(
        f"/api/inventory/{naroda_item['id']}/adjust",
        json={"movement_type": "inbound", "quantity": 1, "notes": "Audit Naroda movement"},
        headers={"Authorization": f"Bearer {token_wh}"},
    )
    assert naroda_adj.status_code == 200

    denied_movements = client.get(
        f"/api/inventory/movements?warehouse_id={gota_item['warehouse_id']}",
        headers={"Authorization": f"Bearer {token_wh}"},
    )
    assert denied_movements.status_code == 403

    wh_movements = client.get(
        "/api/inventory/movements",
        headers={"Authorization": f"Bearer {token_wh}"},
    )
    assert wh_movements.status_code == 200
    wh_movement_rows = wh_movements.json()
    assert len(wh_movement_rows) >= 1
    assert all(m["warehouse_id"] == naroda_item["warehouse_id"] for m in wh_movement_rows)

    dist_movements = client.get(
        f"/api/inventory/movements?warehouse_id={gota_item['warehouse_id']}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert dist_movements.status_code == 200
    assert any(m["warehouse_id"] == gota_item["warehouse_id"] for m in dist_movements.json())

    # Cross-tenant warehouse assignment on user update blocked
    token_admin = _login(client, "admin@stockpulse.ai", "Admin@1234")
    wh_b = client.get("/api/warehouses?distributor_id=2", headers={"Authorization": f"Bearer {token_admin}"}).json()[0]
    users_a = client.get("/api/users", headers={"Authorization": f"Bearer {token_a}"}).json()
    wh_user_a = next(u for u in users_a if u["email"] == "wh-a@stockpulse.ai")
    bad_assign = client.patch(
        f"/api/users/{wh_user_a['id']}",
        json={"assigned_warehouse_id": wh_b["id"]},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert bad_assign.status_code == 403

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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

<<<<<<< HEAD
    # Warehouse manager cannot create products or alter distributor-wide product details/pricing
    token_wh = _login(client, "wh-a@stockpulse.ai", "Demo@1234")
    wh_headers = {"Authorization": f"Bearer {token_wh}"}
    denied_prod_create = client.post(
        "/api/products",
        json={
            "sku": "BEV-998-DENY",
            "name": "Unauthorized Product",
            "category": "Beverages",
            "unit_price": 30.0,
            "cost_price": 20.0,
        },
        headers=wh_headers,
    )
    assert denied_prod_create.status_code == 403

    denied_prod_patch = client.patch(
        f"/api/products/{prod_id}",
        json={"unit_price": 99.0},
        headers=wh_headers,
    )
    assert denied_prod_patch.status_code == 403

    allowed_prod_patch = client.patch(
        f"/api/products/{prod_id}",
        json={"unit_price": 27.5, "expiry_date": "2027-06-30"},
        headers=headers,
    )
    assert allowed_prod_patch.status_code == 200, allowed_prod_patch.text
    assert allowed_prod_patch.json()["unit_price"] == 27.5
    assert allowed_prod_patch.json()["expiry_date"] == "2027-06-30"

    activity_logs = client.get("/api/notifications/activity", headers=headers)
    assert activity_logs.status_code == 200
    update_log = next(
        a
        for a in activity_logs.json()
        if a["action"] == "product.update" and a["entity_id"] == str(prod_id)
    )
    assert update_log["details_json"] == {"unit_price": 27.5, "expiry_date": "2027-06-30"}

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    token_b = _login(client, "dist-b@stockpulse.ai", "Demo@1234")
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Track Naroda BEV-500-CL inventory to ensure repeated uploads never double-deduct stock
    inv_a = client.get("/api/inventory", headers=headers).json()
    naroda_bev = next(i for i in inv_a if i["sku"] == "BEV-500-CL" and i["locality"] == "Naroda")
    qty_before = naroda_bev["available_quantity"]

    # 1. Two identical legitimate transactions without transaction_id in one CSV BOTH import;
    # unknown SKU triggers error_rows=1 -> status="partial"
    csv_body = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price\n"
        "BEV-500-CL,Beverage 500 ml,10,2026-12-11,Naroda,34.0\n"
        "BEV-500-CL,Beverage 500 ml,10,2026-12-11,Naroda,34.0\n"
        "UNKNOWN-RETRY-SKU,Retry Soda,5,2026-12-11,Naroda,20.0\n"
    )
    res = client.post(
        "/api/sales/upload?deduct_inventory=true",
=======

    csv_body = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price\n"
        "BEV-500-CL,Beverage 500 ml,19,2026-12-11,Naroda,34.0\n"
        "BEV-500-CL,Beverage 500 ml,19,2026-12-11,Naroda,34.0\n"
        "UNKNOWN-SKU,Mystery Item,5,2026-12-11,Naroda,10.0\n"
    )
    res = client.post(
        "/api/sales/upload",
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        files={"file": ("test_sales.csv", io.BytesIO(csv_body.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
<<<<<<< HEAD
    assert data["status"] == "partial"
    assert data["valid_rows"] == 2
    assert data["duplicate_rows"] == 0
    assert data["error_rows"] == 1
    assert len(data["errors"]) == 1

    naroda_bev_after_first = next(
        i for i in client.get("/api/inventory", headers=headers).json() if i["id"] == naroda_bev["id"]
    )
    assert naroda_bev_after_first["available_quantity"] == qty_before - 20

    # 2. Failed/partial upload retry: create missing SKU and re-upload exact same file safely
    new_prod = client.post(
        "/api/products",
        json={
            "sku": "UNKNOWN-RETRY-SKU",
            "name": "Retry Soda",
            "category": "Beverages",
            "unit_price": 20.0,
            "cost_price": 12.0,
        },
        headers=headers,
    )
    assert new_prod.status_code == 201

    retry_res = client.post(
        "/api/sales/upload?deduct_inventory=true",
        files={"file": ("test_sales.csv", io.BytesIO(csv_body.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert retry_res.status_code == 200, retry_res.text
    retry_data = retry_res.json()
    assert retry_data["status"] == "completed"
    assert retry_data["valid_rows"] == 1
    assert retry_data["duplicate_rows"] == 2
    assert retry_data["error_rows"] == 0

    # First SKU was NOT deducted a second time during retry
    naroda_bev_after_retry = next(
        i for i in client.get("/api/inventory", headers=headers).json() if i["id"] == naroda_bev["id"]
    )
    assert naroda_bev_after_retry["available_quantity"] == qty_before - 20

    # 3. Exact-file SHA-256 duplicate detection: re-uploading completed file imports 0 rows & no deduction
    reupload_res = client.post(
        "/api/sales/upload?deduct_inventory=true",
        files={"file": ("test_sales_copy.csv", io.BytesIO(csv_body.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert reupload_res.status_code == 200, reupload_res.text
    reupload_data = reupload_res.json()
    assert reupload_data["valid_rows"] == 0
    assert reupload_data["duplicate_rows"] == 3
    assert reupload_data["error_rows"] == 0

    naroda_bev_after_dup = next(
        i for i in client.get("/api/inventory", headers=headers).json() if i["id"] == naroda_bev["id"]
    )
    assert naroda_bev_after_dup["available_quantity"] == qty_before - 20

    # Failed upload (0 valid rows, 1 error row) is also retriable after fixing master data
    failed_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price\n"
        "RETRY-FAIL-SKU,Later Item,4,2026-12-12,Naroda,15.0\n"
    )
    fail_res = client.post(
        "/api/sales/upload",
        files={"file": ("fail_first.csv", io.BytesIO(failed_csv.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert fail_res.status_code == 200
    assert fail_res.json()["status"] == "failed"
    assert client.post(
        "/api/products",
        json={"sku": "RETRY-FAIL-SKU", "name": "Later Item", "category": "Beverages", "unit_price": 15.0, "cost_price": 9.0},
        headers=headers,
    ).status_code == 201
    fail_retry = client.post(
        "/api/sales/upload",
        files={"file": ("fail_first.csv", io.BytesIO(failed_csv.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert fail_retry.status_code == 200
    assert fail_retry.json()["status"] == "completed"
    assert fail_retry.json()["valid_rows"] == 1

    # 4. Cumulative re-export without transaction_id grows from 1 identical row to 2 -> imports only 1 new row
    cum_day1 = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price\n"
        "BEV-500-CL,Beverage 500 ml,7,2026-09-15,Naroda,34.0\n"
    )
    cum1 = client.post(
        "/api/sales/upload?deduct_inventory=true",
        files={"file": ("cum_day1.csv", io.BytesIO(cum_day1.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert cum1.status_code == 200
    assert cum1.json()["valid_rows"] == 1
    assert cum1.json()["duplicate_rows"] == 0

    cum_day2 = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price\n"
        "BEV-500-CL,Beverage 500 ml,7,2026-09-15,Naroda,34.0\n"
        "BEV-500-CL,Beverage 500 ml,7,2026-09-15,Naroda,34.0\n"
    )
    cum2 = client.post(
        "/api/sales/upload?deduct_inventory=true",
        files={"file": ("cum_day2.csv", io.BytesIO(cum_day2.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert cum2.status_code == 200
    assert cum2.json()["valid_rows"] == 1
    assert cum2.json()["duplicate_rows"] == 1
    naroda_bev_after_cum = next(
        i for i in client.get("/api/inventory", headers=headers).json() if i["id"] == naroda_bev["id"]
    )
    assert naroda_bev_after_cum["available_quantity"] == qty_before - 20 - 14

    # 5. Distinct transaction_id & DD/MM/YYYY + multi-product invoice + ID normalization
    prods_a = client.get("/api/products", headers=headers).json()
    second_prod = next(p for p in prods_a if p["sku"] != "BEV-500-CL")
    older_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,12,06/11/2026,Naroda,34.0, inv-101 \n"
        f"{second_prod['sku']},{second_prod['name']},8,06/11/2026,Naroda,{second_prod['unit_price']},INV-101\n"
        "BEV-500-CL,Beverage 500 ml,12,06/11/2026,Naroda,34.0,102.0\n"
    )
    res_old = client.post(
        "/api/sales/upload",
        files={"file": ("older_sales.csv", io.BytesIO(older_csv.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert res_old.status_code == 200, res_old.text
    assert res_old.json()["valid_rows"] == 3
    assert res_old.json()["duplicate_rows"] == 0

    # Re-upload with different case/whitespace and "102" instead of "102.0" -> all normalized duplicates skipped
    normalized_dup_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,12,06/11/2026,Naroda,34.0,INV-101\n"
        "BEV-500-CL,Beverage 500 ml,12,06/11/2026,Naroda,34.0,102\n"
    )
    res_norm = client.post(
        "/api/sales/upload",
        files={"file": ("norm_dup.csv", io.BytesIO(normalized_dup_csv.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert res_norm.status_code == 200, res_norm.text
    assert res_norm.json()["valid_rows"] == 0
    assert res_norm.json()["duplicate_rows"] == 2

    # 6. Distributor isolation preserved: Distributor B uploading identical CSV bytes is not blocked by Distributor A
    dist_b_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,5,2026-12-12,,34.0,INV-900\n"
    )
    res_b1 = client.post(
        "/api/sales/upload",
        files={"file": ("b_sales.csv", io.BytesIO(dist_b_csv.encode("utf-8")), "text/csv")},
        headers=headers_b,
    )
    assert res_b1.status_code == 200, res_b1.text
    assert res_b1.json()["valid_rows"] == 1

    recent_sales = client.get("/api/sales?limit=10", headers=headers).json()
    assert recent_sales[0]["sales_date"] == "2026-11-06"
    assert recent_sales[0]["quantity_sold"] == 12

=======
    assert data["valid_rows"] == 1
    assert data["duplicate_rows"] == 1
    assert data["error_rows"] == 1
    assert len(data["errors"]) == 1

>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

def test_forecast_risks_simulation_and_transfer_workflow(client_and_session):
    client, TestingSession = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    token_b = _login(client, "dist-b@stockpulse.ai", "Demo@1234")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

<<<<<<< HEAD
    # 1. XGBoost forecast on seeded 35-day sales (with out-of-sample eval_metrics and no zero-collapse)
=======
    # 1. XGBoost forecast on seeded 35-day sales
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    prods_a = client.get("/api/products", headers=headers_a).json()
    bev_a = next(p for p in prods_a if p["sku"] == "BEV-500-CL")
    fc = client.get(f"/api/forecast?product_id={bev_a['id']}&horizon_days=14", headers=headers_a)
    assert fc.status_code == 200
<<<<<<< HEAD
    fc_data = fc.json()
    assert fc_data["model_used"] == "xgboost"
    assert fc_data["is_demo_estimate"] is False
    assert fc_data["predicted_demand"] >= 50
    assert fc_data["eval_metrics"] is not None
    assert "mae" in fc_data["eval_metrics"]
    assert "rmse" in fc_data["eval_metrics"]
=======
    assert fc.json()["model_used"] == "xgboost"
    assert fc.json()["is_demo_estimate"] is False
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    # 2. Risk scan
    risks = client.post("/api/risks/scan", headers=headers_a)
    assert risks.status_code == 200
    assert len(risks.json()) > 0

<<<<<<< HEAD
    # 3. Non-mutating what-if simulation (including supplier_delay preserving baseline_stock)
=======
    # 3. Non-mutating what-if simulation
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD
    assert sim.status_code == 200, sim.text
    assert sim.json()["mutated_inventory"] is False

    sim_delay = client.post(
        "/api/simulations",
        json={
            "product_id": bev_a["id"],
            "scenario_type": "supplier_delay",
            "horizon_days": 14,
        },
        headers=headers_a,
    )
    assert sim_delay.status_code == 200, sim_delay.text
    assert sim_delay.json()["projected_stock"] == sim_delay.json()["baseline_stock"]
    assert sim_delay.json()["projected_demand"] > sim_delay.json()["baseline_demand"]

=======
    assert sim.status_code == 200
    assert sim.json()["mutated_inventory"] is False
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    inv_after_sim = client.get("/api/inventory", headers=headers_a).json()
    assert next(i for i in inv_after_sim if i["sku"] == "BEV-500-CL")["available_quantity"] == bev_inv_before

    # 4. Complete transfer workflow: Pending -> Approved -> Completed updates DB inventory
<<<<<<< HEAD
    # Destination distributor cannot unilaterally approve, reject, or complete without source consent
    transfers = client.get("/api/transfers", headers=headers_a).json()
    bev_tr = next(t for t in transfers if t["sku"] == "BEV-500-CL" and t["status"] == "pending")
    qty = bev_tr["suggested_quantity"]
    assert bev_tr["estimated_purchase_avoided"] == round(qty * bev_a["cost_price"], 2)
=======
    transfers = client.get("/api/transfers", headers=headers_a).json()
    bev_tr = next(t for t in transfers if t["sku"] == "BEV-500-CL" and t["status"] == "pending")
    qty = bev_tr["suggested_quantity"]
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    inv_b_before = next(
        i["available_quantity"]
        for i in client.get("/api/inventory", headers=headers_b).json()
        if i["sku"] == "BEV-500-CL"
    )

<<<<<<< HEAD
    dest_approve = client.post(
        f"/api/transfers/{bev_tr['id']}/approve",
        json={"reason": "Destination self-approval"},
        headers=headers_b,
    )
    assert dest_approve.status_code == 403

    dest_reject = client.post(
        f"/api/transfers/{bev_tr['id']}/reject",
        json={"reason": "Destination self-rejection"},
        headers=headers_b,
    )
    assert dest_reject.status_code == 403

    wh_headers_a = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}
    wh_approve = client.post(
        f"/api/transfers/{bev_tr['id']}/approve",
        json={"reason": "Warehouse manager approval"},
        headers=wh_headers_a,
    )
    assert wh_approve.status_code == 403

    unilateral_complete = client.post(
        f"/api/transfers/{bev_tr['id']}/complete",
        json={"reason": "Self complete"},
        headers=headers_b,
    )
    assert unilateral_complete.status_code == 403

    premature_complete = client.post(
        f"/api/transfers/{bev_tr['id']}/complete",
        json={"reason": "Complete before approval"},
        headers=headers_a,
    )
    assert premature_complete.status_code == 400

    approved = client.post(
        f"/api/transfers/{bev_tr['id']}/approve",
        json={"reason": "Approved for dispatch"},
        headers=headers_a,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    reject_after_approve = client.post(
        f"/api/transfers/{bev_tr['id']}/reject",
        json={"reason": "Too late to reject"},
        headers=headers_a,
    )
    assert reject_after_approve.status_code == 400

    completed = client.post(
        f"/api/transfers/{bev_tr['id']}/complete",
        json={"reason": "Delivered"},
        headers=headers_a,
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    reapprove_after_complete = client.post(
        f"/api/transfers/{bev_tr['id']}/approve",
        json={"reason": "Replay approve"},
        headers=headers_a,
    )
    assert reapprove_after_complete.status_code == 400

=======
    approved = client.post(f"/api/transfers/{bev_tr['id']}/approve", json={"reason": "Approved for dispatch"}, headers=headers_b)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    completed = client.post(f"/api/transfers/{bev_tr['id']}/complete", json={"reason": "Delivered"}, headers=headers_a)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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
<<<<<<< HEAD


def test_warehouse_manager_read_scope_isolation(client_and_session):
    client, _ = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_wh = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}
    headers_admin = {"Authorization": f"Bearer {_login(client, 'admin@stockpulse.ai', 'Admin@1234')}"}

    # 1. Warehouses list (stock totals & utilization) scoped for warehouse_manager, full for distributor/admin
    whs_dist = client.get("/api/warehouses", headers=headers_a).json()
    whs_admin = client.get("/api/warehouses?distributor_id=1", headers=headers_admin).json()
    whs_wh_res = client.get("/api/warehouses", headers=headers_wh)
    assert whs_wh_res.status_code == 200
    whs_wh = whs_wh_res.json()
    assert len(whs_dist) >= 2
    assert len(whs_admin) == len(whs_dist)
    assert len(whs_wh) == 1
    naroda_wh = next(w for w in whs_dist if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_dist if w["locality"] == "Gota")
    assert whs_wh[0]["id"] == naroda_wh["id"]

    # 2. GET /api/inventory scoped to assigned warehouse; querying another warehouse returns 403
    inv_dist = client.get("/api/inventory", headers=headers_a).json()
    inv_wh_res = client.get("/api/inventory", headers=headers_wh)
    assert inv_wh_res.status_code == 200
    inv_wh = inv_wh_res.json()
    assert len(inv_wh) >= 1
    assert all(row["warehouse_id"] == naroda_wh["id"] for row in inv_wh)
    assert any(row["warehouse_id"] == gota_wh["id"] for row in inv_dist)

    denied_inv = client.get(f"/api/inventory?warehouse_id={gota_wh['id']}", headers=headers_wh)
    assert denied_inv.status_code == 403
    empty_loc_inv = client.get("/api/inventory?locality=Gota", headers=headers_wh)
    assert empty_loc_inv.status_code == 200
    assert empty_loc_inv.json() == []

    # 3. GET /api/inventory/movements scoped to assigned warehouse
    denied_mov = client.get(f"/api/inventory/movements?warehouse_id={gota_wh['id']}", headers=headers_wh)
    assert denied_mov.status_code == 403
    mov_wh = client.get("/api/inventory/movements", headers=headers_wh)
    assert mov_wh.status_code == 200
    assert all(m["warehouse_id"] == naroda_wh["id"] for m in mov_wh.json())

    # 4. GET /api/risks and POST /api/risks/scan scoped to assigned warehouse
    gota_inv_item = next(
        r for r in inv_dist if r["warehouse_id"] == gota_wh["id"] and r["reserved_quantity"] <= r["min_stock_level"] and r["min_stock_level"] >= 1
    )
    gota_risk_qty = max(1, gota_inv_item["reserved_quantity"])
    low_stock_gota = client.patch(
        f"/api/inventory/{gota_inv_item['id']}/adjust",
        json={"movement_type": "set", "quantity": gota_risk_qty, "notes": "Trigger Gota stockout risk"},
        headers=headers_a,
    )
    assert low_stock_gota.status_code == 200
    risks_dist = client.post("/api/risks/scan", headers=headers_a).json()
    assert any(r["warehouse_id"] == gota_wh["id"] for r in risks_dist)
    risks_wh_scan = client.post("/api/risks/scan", headers=headers_wh)
    assert risks_wh_scan.status_code == 200
    assert all(r["warehouse_id"] == naroda_wh["id"] for r in risks_wh_scan.json())

    risks_wh_list = client.get("/api/risks", headers=headers_wh)
    assert risks_wh_list.status_code == 200
    assert all(r["warehouse_id"] == naroda_wh["id"] for r in risks_wh_list.json())
    assert client.get(f"/api/risks?warehouse_id={gota_wh['id']}", headers=headers_wh).status_code == 403
    assert client.get("/api/risks?location=Gota", headers=headers_wh).json() == []

    # Re-fetch inv_dist after the Gota adjustment so naroda_units/comparison stay accurate
    inv_dist = client.get("/api/inventory", headers=headers_a).json()

    # 5. GET /api/dashboard/summary scoped to assigned warehouse (KPIs, health, risks, movements, transfers)
    dash_dist = client.get("/api/dashboard/summary", headers=headers_a).json()
    dash_admin = client.get("/api/dashboard/summary?distributor_id=1", headers=headers_admin).json()
    dash_wh_res = client.get("/api/dashboard/summary", headers=headers_wh)
    assert dash_wh_res.status_code == 200
    dash_wh = dash_wh_res.json()

    naroda_units = sum(r["available_quantity"] for r in inv_dist if r["warehouse_id"] == naroda_wh["id"])
    assert dash_dist["kpis"]["total_warehouses"] >= 2
    assert dash_admin["kpis"]["total_inventory_units"] == dash_dist["kpis"]["total_inventory_units"]
    assert dash_wh["kpis"]["total_warehouses"] == 1
    assert dash_wh["kpis"]["total_inventory_units"] == naroda_units
    assert dash_wh["kpis"]["total_inventory_units"] < dash_dist["kpis"]["total_inventory_units"]
    assert dash_wh["kpis"]["total_inventory_value"] < dash_dist["kpis"]["total_inventory_value"]
    assert all(act["warehouse_name"] == naroda_wh["name"] for act in dash_wh["recent_activities"])

    dash_wh_gota = client.get("/api/dashboard/summary?location=Gota", headers=headers_wh).json()
    assert dash_wh_gota["kpis"]["total_warehouses"] == 0
    assert dash_wh_gota["kpis"]["total_inventory_units"] == 0
    assert dash_wh_gota["recent_activities"] == []

    # 6. Forecast & transfer reads scoped to assigned warehouse
    sample_item = inv_wh[0]
    assert client.get(f"/api/forecast?product_id={sample_item['product_id']}&warehouse_id={gota_wh['id']}", headers=headers_wh).status_code == 403
    fc_wh = client.get(f"/api/forecast?product_id={sample_item['product_id']}", headers=headers_wh)
    assert fc_wh.status_code == 200
    assert fc_wh.json()["current_stock"] == sample_item["available_quantity"]

    tr_wh = client.get("/api/transfers", headers=headers_wh)
    assert tr_wh.status_code == 200
    assert all(
        naroda_wh["id"] in {t["source_warehouse_id"], t["destination_warehouse_id"]}
        for t in tr_wh.json()
    )


def test_dashboard_health_and_risk_consistency(client_and_session):
    from datetime import date, timedelta

    client, _ = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    token_d = _login(client, "dist-d@stockpulse.ai", "Demo@1234")
    headers_d = {"Authorization": f"Bearer {token_d}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    today = date.today()

    # 1. Zero-sales normal stock (min < avail <= max) is classified as "healthy", not "excess"
    zero_sales_prod = client.post(
        "/api/products",
        json={
            "sku": "CONS-ZERO-01",
            "name": "Zero Sales Normal Stock",
            "category": "Beverages",
            "unit_price": 40.0,
            "cost_price": 25.0,
        },
        headers=headers_a,
    ).json()
    inv_zero = client.post(
        "/api/inventory",
        json={
            "warehouse_id": naroda_wh["id"],
            "product_id": zero_sales_prod["id"],
            "available_quantity": 100,
            "min_stock_level": 50,
            "max_stock_level": 200,
        },
        headers=headers_a,
    )
    assert inv_zero.status_code == 201
    assert inv_zero.json()["status"] == "healthy"
    assert inv_zero.json()["cover_days"] == 999

    # 2. Dead stock (avail > max_stock_level with zero sales) must not overlap with overstock
    risks_d = client.post("/api/risks/scan", headers=headers_d).json()
    maninagar_dp_risks = [r for r in risks_d if r["sku"] == "HC-1KG-DP"]
    assert [r["risk_category"] for r in maninagar_dp_risks] == ["dead_stock"]
    dash_d = client.get("/api/dashboard/summary", headers=headers_d).json()
    assert dash_d["kpis"]["dead_stock_alerts"] >= 1
    assert dash_d["kpis"]["overstock_alerts"] + dash_d["kpis"]["dead_stock_alerts"] == len(
        {(r["warehouse_id"], r["product_id"]) for r in risks_d if r["risk_category"] in {"overstock", "dead_stock"}}
    )

    # 3. Stock above max_stock_level must generate overstock risk even when 2 * min_stock_level > avail
    overstock_prod = client.post(
        "/api/products",
        json={
            "sku": "CONS-OVER-02",
            "name": "High Min Overstock Test",
            "category": "Snacks",
            "unit_price": 30.0,
            "cost_price": 18.0,
        },
        headers=headers_a,
    ).json()
    inv_over = client.post(
        "/api/inventory",
        json={
            "warehouse_id": naroda_wh["id"],
            "product_id": overstock_prod["id"],
            "available_quantity": 200,
            "min_stock_level": 120,
            "max_stock_level": 180,
        },
        headers=headers_a,
    ).json()
    assert inv_over["status"] == "excess"
    sales_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        f"CONS-OVER-02,High Min Overstock Test,5,{today.isoformat()},Naroda,30.0,OVR-1\n"
        f"CONS-OVER-02,High Min Overstock Test,5,{(today - timedelta(days=1)).isoformat()},Naroda,30.0,OVR-2\n"
    )
    up_ovr = client.post(
        "/api/sales/upload",
        files={"file": ("overstock_sales.csv", io.BytesIO(sales_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert up_ovr.status_code == 200
    risks_a = client.post("/api/risks/scan", headers=headers_a).json()
    ovr_risks = [r for r in risks_a if r["sku"] == "CONS-OVER-02"]
    assert len(ovr_risks) == 1
    assert ovr_risks[0]["risk_category"] == "overstock"
    assert ovr_risks[0]["affected_quantity"] >= 20

    # 4. Expiring + low-stock item classifies identically in Inventory and Dashboard
    exp_low_prod = client.post(
        "/api/products",
        json={
            "sku": "CONS-EXP-03",
            "name": "Expiring Low Stock Item",
            "category": "Beverages",
            "unit_price": 50.0,
            "cost_price": 32.0,
            "expiry_date": (today + timedelta(days=15)).isoformat(),
        },
        headers=headers_a,
    ).json()
    inv_exp_low = client.post(
        "/api/inventory",
        json={
            "warehouse_id": naroda_wh["id"],
            "product_id": exp_low_prod["id"],
            "available_quantity": 20,
            "min_stock_level": 60,
            "max_stock_level": 200,
        },
        headers=headers_a,
    ).json()
    assert inv_exp_low["status"] == "expiry"

    inv_list_a = client.get("/api/inventory", headers=headers_a).json()
    dash_a = client.get("/api/dashboard/summary", headers=headers_a).json()
    expected_health = {"healthy": 0, "excess": 0, "stockout": 0, "expiry": 0}
    for row in inv_list_a:
        expected_health[row["status"]] += 1
    assert dash_a["inventory_health"] == expected_health

    # 5. Product expiry_date update immediately refreshes dashboard expiry_alerts without notifications
    notifs_before = len(client.get("/api/notifications", headers=headers_a).json())
    expiry_alerts_before = dash_a["kpis"]["expiry_alerts"]
    patch_exp = client.patch(
        f"/api/products/{zero_sales_prod['id']}",
        json={"expiry_date": (today + timedelta(days=10)).isoformat()},
        headers=headers_a,
    )
    assert patch_exp.status_code == 200

    dash_a_after = client.get("/api/dashboard/summary", headers=headers_a).json()
    notifs_after = len(client.get("/api/notifications", headers=headers_a).json())
    assert dash_a_after["kpis"]["expiry_alerts"] == expiry_alerts_before + 1
    assert dash_a_after["inventory_health"]["expiry"] == expected_health["expiry"] + 1
    assert notifs_after == notifs_before


def test_forecast_locality_filtering_and_security(client_and_session):
    client, _ = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_wh = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")

    prods_a = client.get("/api/products", headers=headers_a).json()
    dal_prod = next(p for p in prods_a if p["sku"] == "STP-1KG-TD")
    inv_a = client.get("/api/inventory", headers=headers_a).json()
    gota_dal = next(i for i in inv_a if i["product_id"] == dal_prod["id"] and i["warehouse_id"] == gota_wh["id"])

    # Also add Naroda stock for STP-1KG-TD so Naroda != Gota and aggregate sums both
    naroda_stock_qty = 40
    client.post(
        "/api/inventory",
        json={
            "warehouse_id": naroda_wh["id"],
            "product_id": dal_prod["id"],
            "available_quantity": naroda_stock_qty,
            "min_stock_level": 20,
            "max_stock_level": 200,
        },
        headers=headers_a,
    )

    # 1. Naroda vs Gota forecast filtering
    fc_naroda = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=Naroda",
        headers=headers_a,
    )
    assert fc_naroda.status_code == 200
    assert fc_naroda.json()["locality"] == "Naroda"
    assert fc_naroda.json()["current_stock"] == naroda_stock_qty

    fc_gota = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=Gota",
        headers=headers_a,
    )
    assert fc_gota.status_code == 200
    assert fc_gota.json()["locality"] == "Gota"
    assert fc_gota.json()["current_stock"] == gota_dal["available_quantity"]
    assert fc_gota.json()["current_stock"] != fc_naroda.json()["current_stock"]

    # 2. Padded and differently capitalized locality names match properly
    fc_gota_padded = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=%20gOtA%20",
        headers=headers_a,
    )
    assert fc_gota_padded.status_code == 200
    assert fc_gota_padded.json()["locality"] == "Gota"
    assert fc_gota_padded.json()["current_stock"] == gota_dal["available_quantity"]

    fc_naroda_padded = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=%20nArOdA%20",
        headers=headers_a,
    )
    assert fc_naroda_padded.status_code == 200
    assert fc_naroda_padded.json()["locality"] == "Naroda"
    assert fc_naroda_padded.json()["current_stock"] == naroda_stock_qty

    # 3. Invalid locality returns 404 and does not save a misleading forecast record
    history_before = len(client.get("/api/forecast/history", headers=headers_a).json())
    bad_get = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=NonExistentLocality",
        headers=headers_a,
    )
    assert bad_get.status_code == 404

    bad_post = client.post(
        "/api/forecast/generate",
        json={"product_id": dal_prod["id"], "locality": "NonExistentLocality", "horizon_days": 14},
        headers=headers_a,
    )
    assert bad_post.status_code == 404
    history_after = len(client.get("/api/forecast/history", headers=headers_a).json())
    assert history_after == history_before

    # 4. Missing locality and "all" produce aggregate forecasts labeled "All Localities"
    total_dal_stock = naroda_stock_qty + gota_dal["available_quantity"]
    fc_missing = client.get(f"/api/forecast?product_id={dal_prod['id']}", headers=headers_a)
    assert fc_missing.status_code == 200
    assert fc_missing.json()["locality"] == "All Localities"
    assert fc_missing.json()["current_stock"] == total_dal_stock

    fc_all = client.get(f"/api/forecast?product_id={dal_prod['id']}&locality=%20ALL%20", headers=headers_a)
    assert fc_all.status_code == 200
    assert fc_all.json()["locality"] == "All Localities"
    assert fc_all.json()["current_stock"] == total_dal_stock

    # 5. Conflicting warehouse_id and locality are rejected (GET & POST)
    conflict_get = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&warehouse_id={naroda_wh['id']}&locality=Gota",
        headers=headers_a,
    )
    assert conflict_get.status_code == 404

    conflict_post = client.post(
        "/api/forecast/generate",
        json={
            "product_id": dal_prod["id"],
            "warehouse_id": naroda_wh["id"],
            "locality": "Gota",
            "horizon_days": 14,
        },
        headers=headers_a,
    )
    assert conflict_post.status_code == 404

    # 6. Warehouse-manager access: assigned locality (200), another existing locality (403), unknown (404)
    wh_ok = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=%20naroda%20",
        headers=headers_wh,
    )
    assert wh_ok.status_code == 200
    assert wh_ok.json()["locality"] == "Naroda"
    assert wh_ok.json()["current_stock"] == naroda_stock_qty

    wh_other_get = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=Gota",
        headers=headers_wh,
    )
    assert wh_other_get.status_code == 403

    wh_other_post = client.post(
        "/api/forecast/generate",
        json={"product_id": dal_prod["id"], "locality": " gota ", "horizon_days": 14},
        headers=headers_wh,
    )
    assert wh_other_post.status_code == 403

    wh_unknown_get = client.get(
        f"/api/forecast?product_id={dal_prod['id']}&locality=UnknownZone",
        headers=headers_wh,
    )
    assert wh_unknown_get.status_code == 404

    wh_unknown_post = client.post(
        "/api/forecast/generate",
        json={"product_id": dal_prod["id"], "locality": "UnknownZone", "horizon_days": 14},
        headers=headers_wh,
    )
    assert wh_unknown_post.status_code == 404

    # 7. Invalid dashboard locality returns 200 with primary_forecast: null
    dash_invalid = client.get("/api/dashboard/summary?location=NonExistentLocality", headers=headers_a)
    assert dash_invalid.status_code == 200
    assert dash_invalid.json()["primary_forecast"] is None
    assert dash_invalid.json()["kpis"]["total_warehouses"] == 0

    # 8. Warehouse-manager dashboard locality filtering does not leak other warehouse data
    dash_wh_gota = client.get("/api/dashboard/summary?location=Gota", headers=headers_wh)
    assert dash_wh_gota.status_code == 200
    assert dash_wh_gota.json()["primary_forecast"] is None
    assert dash_wh_gota.json()["kpis"]["total_warehouses"] == 0
    assert dash_wh_gota.json()["kpis"]["total_inventory_units"] == 0

    dash_wh_naroda = client.get("/api/dashboard/summary?location=Naroda", headers=headers_wh)
    assert dash_wh_naroda.status_code == 200
    assert dash_wh_naroda.json()["kpis"]["total_warehouses"] == 1
    assert dash_wh_naroda.json()["primary_forecast"] is not None
    assert dash_wh_naroda.json()["primary_forecast"]["locality"] == "Naroda"


def test_simulator_source_stock_privacy(client_and_session):
    client, _ = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_b = {"Authorization": f"Bearer {_login(client, 'dist-b@stockpulse.ai', 'Demo@1234')}"}
    headers_wh = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}

    # 1. Peer distributor transfer simulation (dist-b receives from opted-in dist-a):
    # must never disclose dist-a's exact source stock quantity
    inv_a = client.get("/api/inventory", headers=headers_a).json()
    src_bev_a = next(i for i in inv_a if i["sku"] == "BEV-500-CL" and i["locality"] == "Naroda")
    src_qty_a = src_bev_a["available_quantity"]

    prods_b = client.get("/api/products", headers=headers_b).json()
    bev_b = next(p for p in prods_b if p["sku"] == "BEV-500-CL")
    inv_b_before = next(
        i["available_quantity"]
        for i in client.get("/api/inventory", headers=headers_b).json()
        if i["sku"] == "BEV-500-CL"
    )

    peer_sim = client.post(
        "/api/simulations",
        json={
            "product_id": bev_b["id"],
            "scenario_type": "stockout_transfer",
            "transfer_units": 37,
            "horizon_days": 14,
        },
        headers=headers_b,
    )
    assert peer_sim.status_code == 200, peer_sim.text
    peer_data = peer_sim.json()
    assert peer_data["mutated_inventory"] is False
    assert peer_data["projected_stock"] == peer_data["baseline_stock"] + 37
    assert "transfer 37 units" in peer_data["narrative"]
    assert "Destination stock increases from" in peer_data["narrative"]
    assert "Source stock decreases" not in peer_data["narrative"]
    assert str(src_qty_a) not in peer_sim.text
    assert str(src_qty_a - 37) not in peer_sim.text

    # 2. Warehouse manager sibling-warehouse simulation (wh-a at Naroda receives from sibling Gota):
    # must never disclose Gota's exact stock quantity
    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")
    prods_a = client.get("/api/products", headers=headers_a).json()
    dal_a = next(p for p in prods_a if p["sku"] == "STP-1KG-TD")
    gota_dal = next(i for i in inv_a if i["product_id"] == dal_a["id"] and i["warehouse_id"] == gota_wh["id"])
    # Ensure Gota is the highest-excess source with a distinct non-trivial quantity (287 units)
    set_gota = client.patch(
        f"/api/inventory/{gota_dal['id']}/adjust",
        json={"movement_type": "set", "quantity": 287, "notes": "Reset Gota excess for simulator test"},
        headers=headers_a,
    )
    assert set_gota.status_code == 200
    gota_qty = 287
    naroda_dal_before = next(i["available_quantity"] for i in inv_a if i["product_id"] == dal_a["id"] and i["warehouse_id"] == naroda_wh["id"])

    # Direct request targeting sibling Gota warehouse remains 403
    denied_wh_sim = client.post(
        "/api/simulations",
        json={
            "product_id": dal_a["id"],
            "warehouse_id": gota_wh["id"],
            "scenario_type": "transfer",
            "transfer_units": 31,
            "horizon_days": 14,
        },
        headers=headers_wh,
    )
    assert denied_wh_sim.status_code == 403

    wh_sim = client.post(
        "/api/simulations",
        json={
            "product_id": dal_a["id"],
            "scenario_type": "transfer",
            "transfer_units": 31,
            "horizon_days": 14,
        },
        headers=headers_wh,
    )
    assert wh_sim.status_code == 200, wh_sim.text
    wh_data = wh_sim.json()
    assert wh_data["mutated_inventory"] is False
    assert wh_data["warehouse_name"] == naroda_wh["name"]
    assert wh_data["projected_stock"] == wh_data["baseline_stock"] + 31
    assert "transfer 31 units" in wh_data["narrative"]
    assert "Destination stock increases from" in wh_data["narrative"]
    assert "Source stock decreases" not in wh_data["narrative"]
    assert str(gota_qty) not in wh_sim.text
    assert str(gota_qty - 31) not in wh_sim.text

    # 3. Authorized distributor owner intra-tenant simulation retains full source stock narrative
    own_sim = client.post(
        "/api/simulations",
        json={
            "product_id": dal_a["id"],
            "warehouse_id": naroda_wh["id"],
            "scenario_type": "transfer",
            "transfer_units": 31,
            "horizon_days": 14,
        },
        headers=headers_a,
    )
    assert own_sim.status_code == 200, own_sim.text
    own_data = own_sim.json()
    assert own_data["mutated_inventory"] is False
    assert own_data["projected_stock"] == own_data["baseline_stock"] + 31
    assert f"Source stock decreases from {gota_qty} to {gota_qty - 31} units." in own_data["narrative"]

    # Verify simulation never mutates DB inventory for any involved party
    inv_a_after = client.get("/api/inventory", headers=headers_a).json()
    inv_b_after = next(
        i["available_quantity"]
        for i in client.get("/api/inventory", headers=headers_b).json()
        if i["sku"] == "BEV-500-CL"
    )
    assert inv_b_after == inv_b_before
    assert next(i["available_quantity"] for i in inv_a_after if i["id"] == src_bev_a["id"]) == src_qty_a
    assert next(i["available_quantity"] for i in inv_a_after if i["id"] == gota_dal["id"]) == gota_qty
    assert next(i["available_quantity"] for i in inv_a_after if i["product_id"] == dal_a["id"] and i["warehouse_id"] == naroda_wh["id"]) == naroda_dal_before


def test_transfer_authorization_issue2_fixes(client_and_session):
    from app.core.security import hash_password
    from app.database.models import Product, StockTransferRequest, User

    client, TestingSession = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_b = {"Authorization": f"Bearer {_login(client, 'dist-b@stockpulse.ai', 'Demo@1234')}"}
    headers_wh_naroda = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}
    headers_admin = {"Authorization": f"Bearer {_login(client, 'admin@stockpulse.ai', 'Admin@1234')}"}

    # 1. Warehouse manager cannot trigger distributor/network-wide optimizer
    denied_gen = client.post("/api/transfers/recommendations/generate", headers=headers_wh_naroda)
    assert denied_gen.status_code == 403

    assert client.post("/api/transfers/recommendations/generate", headers=headers_a).status_code == 200
    assert client.post("/api/transfers/recommendations/generate", headers=headers_admin).status_code == 200

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")
    wh_b = client.get("/api/warehouses", headers=headers_b).json()[0]

    # Provision a Gota warehouse manager inside Distributor A and create distinct SKUs for deterministic tests
    with TestingSession() as s:
        gota_mgr = User(
            email="wh-gota@stockpulse.ai",
            full_name="Gota Manager",
            hashed_password=hash_password("Demo@1234"),
            role="warehouse_manager",
            distributor_id=naroda_wh["distributor_id"],
            assigned_warehouse_id=gota_wh["id"],
            is_active=True,
        )
        s.add(gota_mgr)

        # Cross-distributor SKU: dist-a (Naroda, 200 u) -> dist-b (Satellite, 10 u)
        prod_cross_a = Product(
            distributor_id=naroda_wh["distributor_id"],
            sku="TR-ADMIN-AUTH-01",
            name="Admin Auth Cola",
            category="Beverages",
            unit_price=40.0,
            cost_price=25.0,
        )
        prod_cross_b = Product(
            distributor_id=wh_b["distributor_id"],
            sku="TR-ADMIN-AUTH-01",
            name="Admin Auth Cola",
            category="Beverages",
            unit_price=40.0,
            cost_price=25.0,
        )
        # Intra-distributor SKU: dist-a Naroda (200 u) -> dist-a Gota (10 u)
        prod_intra_a = Product(
            distributor_id=naroda_wh["distributor_id"],
            sku="TR-INTRA-WH-02",
            name="Intra Transfer Tea",
            category="Beverages",
            unit_price=60.0,
            cost_price=35.0,
        )
        s.add_all([prod_cross_a, prod_cross_b, prod_intra_a])
        s.flush()

        s.add_all(
            [
                Inventory(
                    distributor_id=naroda_wh["distributor_id"],
                    warehouse_id=naroda_wh["id"],
                    product_id=prod_cross_a.id,
                    available_quantity=200,
                    min_stock_level=20,
                    max_stock_level=300,
                ),
                Inventory(
                    distributor_id=wh_b["distributor_id"],
                    warehouse_id=wh_b["id"],
                    product_id=prod_cross_b.id,
                    available_quantity=10,
                    min_stock_level=40,
                    max_stock_level=200,
                ),
                Inventory(
                    distributor_id=naroda_wh["distributor_id"],
                    warehouse_id=naroda_wh["id"],
                    product_id=prod_intra_a.id,
                    available_quantity=200,
                    min_stock_level=20,
                    max_stock_level=300,
                ),
                Inventory(
                    distributor_id=naroda_wh["distributor_id"],
                    warehouse_id=gota_wh["id"],
                    product_id=prod_intra_a.id,
                    available_quantity=10,
                    min_stock_level=40,
                    max_stock_level=200,
                ),
            ]
        )
        cross_tr = StockTransferRequest(
            transfer_code="TR-2026-ADM1",
            source_distributor_id=naroda_wh["distributor_id"],
            destination_distributor_id=wh_b["distributor_id"],
            source_warehouse_id=naroda_wh["id"],
            destination_warehouse_id=wh_b["id"],
            product_id=prod_cross_a.id,
            sku=prod_cross_a.sku,
            product_name=prod_cross_a.name,
            suggested_quantity=30,
            source_available_excess=180,
            destination_shortage=70,
            source_stock_after=170,
            destination_stock_after=40,
            source_reserve_cover_days=999.0,
            reserve_policy_days=7,
            distance_km=12.0,
            eta_hours=2.1,
            estimated_transport_cost=510.0,
            estimated_purchase_avoided=750.0,
            net_savings=240.0,
            explanation="Admin approval completion verification",
            status="pending",
        )
        intra_tr = StockTransferRequest(
            transfer_code="TR-2026-INT1",
            source_distributor_id=naroda_wh["distributor_id"],
            destination_distributor_id=naroda_wh["distributor_id"],
            source_warehouse_id=naroda_wh["id"],
            destination_warehouse_id=gota_wh["id"],
            product_id=prod_intra_a.id,
            sku=prod_intra_a.sku,
            product_name=prod_intra_a.name,
            suggested_quantity=25,
            source_available_excess=180,
            destination_shortage=70,
            source_stock_after=175,
            destination_stock_after=35,
            source_reserve_cover_days=999.0,
            reserve_policy_days=7,
            distance_km=9.0,
            eta_hours=1.8,
            estimated_transport_cost=460.0,
            estimated_purchase_avoided=875.0,
            net_savings=415.0,
            explanation="Intra-distributor warehouse manager verification",
            status="pending",
        )
        s.add_all([cross_tr, intra_tr])
        s.commit()
        cross_tr_id = cross_tr.id
        intra_tr_id = intra_tr.id

    headers_wh_gota = {"Authorization": f"Bearer {_login(client, 'wh-gota@stockpulse.ai', 'Demo@1234')}"}

    # 2. Admin-approved cross-distributor transfer can be completed by destination distributor
    assert (
        client.post(f"/api/transfers/{cross_tr_id}/complete", headers=headers_b).status_code
        == 403
    )
    adm_approve = client.post(
        f"/api/transfers/{cross_tr_id}/approve",
        json={"reason": "Admin authorized dispatch"},
        headers=headers_admin,
    )
    assert adm_approve.status_code == 200
    assert adm_approve.json()["status"] == "approved"

    dst_complete = client.post(
        f"/api/transfers/{cross_tr_id}/complete",
        json={"reason": "Received after admin approval"},
        headers=headers_b,
    )
    assert dst_complete.status_code == 200, dst_complete.text
    assert dst_complete.json()["status"] == "completed"

    inv_a_cross = next(i for i in client.get("/api/inventory", headers=headers_a).json() if i["sku"] == "TR-ADMIN-AUTH-01")
    inv_b_cross = next(i for i in client.get("/api/inventory", headers=headers_b).json() if i["sku"] == "TR-ADMIN-AUTH-01")
    assert inv_a_cross["available_quantity"] == 170
    assert inv_b_cross["available_quantity"] == 40

    # 3. Intra-distributor transfer (Naroda -> Gota):
    # - Destination manager cannot complete before approval (403)
    assert client.post(f"/api/transfers/{intra_tr_id}/complete", headers=headers_wh_gota).status_code == 403
    # - Source manager cannot approve (403)
    assert client.post(f"/api/transfers/{intra_tr_id}/approve", headers=headers_wh_naroda).status_code == 403

    # - Distributor approves transfer
    intra_approve = client.post(
        f"/api/transfers/{intra_tr_id}/approve",
        json={"reason": "Approved Naroda to Gota transfer"},
        headers=headers_a,
    )
    assert intra_approve.status_code == 200

    # - Source warehouse manager (Naroda) must NOT automatically gain permission to mutate destination (Gota)
    src_mgr_complete = client.post(
        f"/api/transfers/{intra_tr_id}/complete",
        json={"reason": "Source manager attempting intra completion"},
        headers=headers_wh_naroda,
    )
    assert src_mgr_complete.status_code == 403

    # - Destination warehouse manager (Gota) CAN complete the eligible incoming transfer
    dst_mgr_complete = client.post(
        f"/api/transfers/{intra_tr_id}/complete",
        json={"reason": "Gota manager received stock"},
        headers=headers_wh_gota,
    )
    assert dst_mgr_complete.status_code == 200, dst_mgr_complete.text
    assert dst_mgr_complete.json()["status"] == "completed"

    inv_a_after_intra = client.get("/api/inventory", headers=headers_a).json()
    naroda_intra = next(i for i in inv_a_after_intra if i["sku"] == "TR-INTRA-WH-02" and i["warehouse_id"] == naroda_wh["id"])
    gota_intra = next(i for i in inv_a_after_intra if i["sku"] == "TR-INTRA-WH-02" and i["warehouse_id"] == gota_wh["id"])
    assert naroda_intra["available_quantity"] == 175
    assert gota_intra["available_quantity"] == 35


def test_warehouse_manager_audit_issue3_permissions(client_and_session):
    from app.core.security import hash_password
    from app.database.models import User

    client, TestingSession = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_wh = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")

    # Create an unassigned warehouse_manager inside Distributor A
    with TestingSession() as s:
        unassigned_mgr = User(
            email="wh-unassigned@stockpulse.ai",
            full_name="Unassigned Manager",
            hashed_password=hash_password("Demo@1234"),
            role="warehouse_manager",
            distributor_id=naroda_wh["distributor_id"],
            assigned_warehouse_id=None,
            is_active=True,
        )
        s.add(unassigned_mgr)
        s.commit()

    headers_unassigned = {
        "Authorization": f"Bearer {_login(client, 'wh-unassigned@stockpulse.ai', 'Demo@1234')}"
    }

    # 1. Sales uploads, sales records, and upload history scoped to assigned warehouse
    gota_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "STP-1KG-TD,Toor Dal 1 kg,3,2026-08-01,Gota,156.0,ISS3-GOTA-01\n"
    )
    up_gota_by_dist = client.post(
        "/api/sales/upload",
        files={"file": ("iss3_gota_dist.csv", io.BytesIO(gota_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert up_gota_by_dist.status_code == 200
    assert up_gota_by_dist.json()["valid_rows"] == 1
    gota_upload_id = up_gota_by_dist.json()["id"]

    # Naroda manager uploading a Gota CSV row gets row-level scope rejection (not imported)
    gota_csv_wh_attempt = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "STP-1KG-TD,Toor Dal 1 kg,2,2026-08-02,Gota,156.0,ISS3-GOTA-WH-02\n"
    )
    up_gota_by_wh = client.post(
        "/api/sales/upload",
        files={"file": ("iss3_gota_wh_denied.csv", io.BytesIO(gota_csv_wh_attempt.encode("utf-8")), "text/csv")},
        headers=headers_wh,
    )
    assert up_gota_by_wh.status_code == 200
    assert up_gota_by_wh.json()["valid_rows"] == 0
    assert up_gota_by_wh.json()["error_rows"] == 1

    # Naroda manager uploading a Naroda CSV succeeds
    naroda_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,4,2026-08-03,Naroda,34.0,ISS3-NAR-01\n"
    )
    up_naroda_by_wh = client.post(
        "/api/sales/upload",
        files={"file": ("iss3_naroda_wh.csv", io.BytesIO(naroda_csv.encode("utf-8")), "text/csv")},
        headers=headers_wh,
    )
    assert up_naroda_by_wh.status_code == 200
    assert up_naroda_by_wh.json()["valid_rows"] == 1
    naroda_upload_id = up_naroda_by_wh.json()["id"]

    # GET /api/sales scoped for warehouse_manager, 403 on other warehouse
    assert client.get(f"/api/sales?warehouse_id={gota_wh['id']}", headers=headers_wh).status_code == 403
    sales_wh = client.get("/api/sales?limit=200", headers=headers_wh)
    assert sales_wh.status_code == 200
    assert all(row["warehouse_id"] == naroda_wh["id"] for row in sales_wh.json())

    # GET /api/sales/uploads excludes Gota-only upload from Naroda manager, keeps Naroda upload
    uploads_dist = client.get("/api/sales/uploads", headers=headers_a).json()
    assert any(u["id"] == gota_upload_id for u in uploads_dist)
    uploads_wh = client.get("/api/sales/uploads", headers=headers_wh)
    assert uploads_wh.status_code == 200
    upload_ids_wh = {u["id"] for u in uploads_wh.json()}
    assert naroda_upload_id in upload_ids_wh
    assert gota_upload_id not in upload_ids_wh

    # 2. Notifications and activity logs restricted to assigned warehouse
    inv_a = client.get("/api/inventory", headers=headers_a).json()
    gota_item = next(i for i in inv_a if i["warehouse_id"] == gota_wh["id"])
    naroda_item = next(i for i in inv_a if i["warehouse_id"] == naroda_wh["id"])

    # Trigger low-stock notification + audit log at Gota (as distributor) and Naroda (as manager)
    assert (
        client.patch(
            f"/api/inventory/{gota_item['id']}/adjust",
            json={"movement_type": "set", "quantity": gota_item["min_stock_level"], "notes": "Issue3 Gota alert"},
            headers=headers_a,
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/inventory/{naroda_item['id']}/adjust",
            json={"movement_type": "inbound", "quantity": 1, "notes": "Issue3 Naroda audit"},
            headers=headers_wh,
        ).status_code
        == 200
    )
    # Trigger a distributor-wide risk scan notification and a distributor-wide product update audit log
    assert client.post("/api/risks/scan", headers=headers_a).status_code == 200
    prods_a = client.get("/api/products", headers=headers_a).json()
    assert (
        client.patch(
            f"/api/products/{prods_a[0]['id']}",
            json={"brand": "Issue3 Brand Check"},
            headers=headers_a,
        ).status_code
        == 200
    )

    notifs_dist = client.get("/api/notifications?limit=100", headers=headers_a).json()
    gota_notif = next(
        n
        for n in notifs_dist
        if n["related_entity_type"] == "inventory" and n["related_entity_id"] == str(gota_item["id"])
    )
    gota_upload_notif = next(
        n
        for n in notifs_dist
        if n["related_entity_type"] == "sales_upload" and n["related_entity_id"] == str(gota_upload_id)
    )
    risk_scan_notif = next(n for n in notifs_dist if n["related_entity_type"] == "inventory_risk")

    notifs_wh = client.get("/api/notifications?limit=100", headers=headers_wh)
    assert notifs_wh.status_code == 200
    wh_notif_ids = {n["id"] for n in notifs_wh.json()}
    assert gota_notif["id"] not in wh_notif_ids
    assert gota_upload_notif["id"] not in wh_notif_ids
    assert risk_scan_notif["id"] not in wh_notif_ids
    assert any(
        n["related_entity_type"] == "sales_upload" and n["related_entity_id"] == str(naroda_upload_id)
        for n in notifs_wh.json()
    )

    # Cannot mark Gota or distributor-wide notifications read
    assert client.patch(f"/api/notifications/{gota_notif['id']}/read", headers=headers_wh).status_code == 403
    assert client.patch(f"/api/notifications/{risk_scan_notif['id']}/read", headers=headers_wh).status_code == 403

    # read-all as Naroda manager must NOT mark Gota's or distributor-wide notifications read
    read_all_wh = client.post("/api/notifications/read-all", headers=headers_wh)
    assert read_all_wh.status_code == 200
    notifs_dist_after_read_all = client.get("/api/notifications?limit=100", headers=headers_a).json()
    gota_notif_after = next(n for n in notifs_dist_after_read_all if n["id"] == gota_notif["id"])
    assert gota_notif_after["is_read"] is False

    # Activity logs exclude Gota inventory/warehouse updates and distributor-wide product updates
    logs_wh = client.get("/api/notifications/activity?limit=100", headers=headers_wh)
    assert logs_wh.status_code == 200
    logs_wh_rows = logs_wh.json()
    assert not any(a["entity_type"] == "inventory" and a["entity_id"] == str(gota_item["id"]) for a in logs_wh_rows)
    assert not any(a["entity_type"] == "sales_upload" and a["entity_id"] == str(gota_upload_id) for a in logs_wh_rows)
    assert not any(a["entity_type"] == "product" for a in logs_wh_rows)
    assert any(a["entity_type"] == "inventory" and a["entity_id"] == str(naroda_item["id"]) for a in logs_wh_rows)

    # 3. Warehouse modification restrictions: manager cannot alter status, locality, capacity, or coordinates
    for restricted_payload in [
        {"is_active": False},
        {"locality": "Changed"},
        {"capacity_units": 99999},
        {"latitude": 23.1},
        {"longitude": 72.6},
    ]:
        resp = client.patch(
            f"/api/warehouses/{naroda_wh['id']}",
            json=restricted_payload,
            headers=headers_wh,
        )
        assert resp.status_code == 403, f"Expected 403 for {restricted_payload}, got {resp.status_code}"

    # Distributor can still update warehouse capacity cleanly
    orig_cap = naroda_wh["capacity_units"]
    dist_wh_patch = client.patch(
        f"/api/warehouses/{naroda_wh['id']}",
        json={"capacity_units": orig_cap + 100},
        headers=headers_a,
    )
    assert dist_wh_patch.status_code == 200
    assert client.patch(
        f"/api/warehouses/{naroda_wh['id']}",
        json={"capacity_units": orig_cap},
        headers=headers_a,
    ).status_code == 200

    # 4. Warehouse manager risk scan stays scoped to assigned warehouse and triggers no notifications
    notifs_count_before_scan = len(client.get("/api/notifications?limit=100", headers=headers_a).json())
    gota_risks_before_scan = [
        r for r in client.get("/api/risks", headers=headers_a).json() if r["warehouse_id"] == gota_wh["id"]
    ]
    assert len(gota_risks_before_scan) >= 1

    wh_scan = client.post("/api/risks/scan", headers=headers_wh)
    assert wh_scan.status_code == 200
    assert all(r["warehouse_id"] == naroda_wh["id"] for r in wh_scan.json())
    assert client.post(f"/api/risks/scan?warehouse_id={gota_wh['id']}", headers=headers_wh).status_code == 403

    notifs_count_after_scan = len(client.get("/api/notifications?limit=100", headers=headers_a).json())
    assert notifs_count_after_scan == notifs_count_before_scan
    gota_risks_after_scan = [
        r for r in client.get("/api/risks", headers=headers_a).json() if r["warehouse_id"] == gota_wh["id"]
    ]
    assert len(gota_risks_after_scan) == len(gota_risks_before_scan)

    # 5. Unassigned warehouse_manager must fail closed (403) across all scoped endpoints
    assert (
        client.post(
            "/api/sales/upload",
            files={"file": ("unassigned.csv", io.BytesIO(naroda_csv.encode("utf-8")), "text/csv")},
            headers=headers_unassigned,
        ).status_code
        == 403
    )
    assert client.get("/api/sales/uploads", headers=headers_unassigned).status_code == 403
    assert client.get("/api/sales", headers=headers_unassigned).status_code == 403
    assert client.get("/api/notifications", headers=headers_unassigned).status_code == 403
    assert client.patch(f"/api/notifications/{gota_notif['id']}/read", headers=headers_unassigned).status_code == 403
    assert client.post("/api/notifications/read-all", headers=headers_unassigned).status_code == 403
    assert client.get("/api/notifications/activity", headers=headers_unassigned).status_code == 403
    assert client.patch(f"/api/warehouses/{naroda_wh['id']}", json={"name": "Blocked"}, headers=headers_unassigned).status_code == 403
    assert client.get("/api/risks", headers=headers_unassigned).status_code == 403
    assert client.post("/api/risks/scan", headers=headers_unassigned).status_code == 403
    assert client.get("/api/inventory", headers=headers_unassigned).status_code == 403
    assert client.get("/api/dashboard/summary", headers=headers_unassigned).status_code == 403


def test_user_provisioning_update_and_auth_security_issue4(client_and_session):
    from pydantic import ValidationError
    from sqlalchemy import select
    from app.core.config import Settings
    from app.database.models import AuditLog, Warehouse

    client, TestingSession = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_b = {"Authorization": f"Bearer {_login(client, 'dist-b@stockpulse.ai', 'Demo@1234')}"}
    headers_wh = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}
    headers_admin = {"Authorization": f"Bearer {_login(client, 'admin@stockpulse.ai', 'Admin@1234')}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")
    wh_b = client.get("/api/warehouses", headers=headers_b).json()[0]

    # Create an inactive warehouse in Distributor A to verify active-warehouse checks
    inactive_wh_res = client.post(
        "/api/warehouses",
        json={
            "name": "Closed Bopal Hub",
            "address": "10 Closed Rd",
            "locality": "Bopal",
            "city": "Ahmedabad",
            "latitude": 23.03,
            "longitude": 72.46,
            "capacity_units": 1000,
        },
        headers=headers_a,
    )
    assert inactive_wh_res.status_code == 201
    inactive_wh_id = inactive_wh_res.json()["id"]
    assert (
        client.patch(
            f"/api/warehouses/{inactive_wh_id}",
            json={"is_active": False},
            headers=headers_a,
        ).status_code
        == 200
    )

    # 1. POST /api/users provisioning checks
    assert (
        client.post(
            "/api/users",
            json={
                "email": "blocked-wh@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Blocked",
                "role": "warehouse_manager",
                "assigned_warehouse_id": naroda_wh["id"],
            },
            headers=headers_wh,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/users",
            json={
                "email": "no-admin-esc@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Escalate",
                "role": "admin",
            },
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/users",
            json={
                "email": "cross-tenant@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Cross Tenant",
                "role": "warehouse_manager",
                "distributor_id": wh_b["distributor_id"],
                "assigned_warehouse_id": wh_b["id"],
            },
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/users",
            json={
                "email": "cross-wh@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Cross WH",
                "role": "warehouse_manager",
                "assigned_warehouse_id": wh_b["id"],
            },
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/users",
            json={
                "email": "inactive-wh@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Inactive WH",
                "role": "warehouse_manager",
                "assigned_warehouse_id": inactive_wh_id,
            },
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/users",
            json={
                "email": "missing-wh@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Missing WH",
                "role": "warehouse_manager",
            },
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/users",
            json={
                "email": "dist-with-wh@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Dist WH",
                "role": "distributor",
                "assigned_warehouse_id": naroda_wh["id"],
            },
            headers=headers_a,
        ).status_code
        == 400
    )

    created_mgr = client.post(
        "/api/users",
        json={
            "email": "prov-mgr@stockpulse.ai",
            "password": "StrongPassword123",
            "full_name": "Provisioned Manager",
            "role": "warehouse_manager",
            "assigned_warehouse_id": gota_wh["id"],
        },
        headers=headers_a,
    )
    assert created_mgr.status_code == 201, created_mgr.text
    mgr_id = created_mgr.json()["id"]
    assert created_mgr.json()["assigned_warehouse_id"] == gota_wh["id"]
    assert created_mgr.json()["distributor_id"] == naroda_wh["distributor_id"]

    # Duplicate email returns 409
    assert (
        client.post(
            "/api/users",
            json={
                "email": "PROV-MGR@stockpulse.ai",
                "password": "StrongPassword123",
                "full_name": "Duplicate",
                "role": "warehouse_manager",
                "assigned_warehouse_id": gota_wh["id"],
            },
            headers=headers_a,
        ).status_code
        == 409
    )

    # Admin provisioning within target tenant
    created_dist_user = client.post(
        "/api/users",
        json={
            "email": "adm-prov-dist@stockpulse.ai",
            "password": "StrongPassword123",
            "full_name": "Admin Provisioned Owner",
            "role": "distributor",
            "distributor_id": naroda_wh["distributor_id"],
        },
        headers=headers_admin,
    )
    assert created_dist_user.status_code == 201, created_dist_user.text
    dist_user_id = created_dist_user.json()["id"]

    # 2. update_user consistency, active warehouse checks, clearing assigned_warehouse_id, and AuditLog
    assert (
        client.patch(
            f"/api/users/{mgr_id}",
            json={"assigned_warehouse_id": inactive_wh_id},
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/users/{mgr_id}",
            json={"role": "admin"},
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/users/{dist_user_id}",
            json={"assigned_warehouse_id": naroda_wh["id"]},
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/users/{dist_user_id}",
            json={"role": "warehouse_manager"},
            headers=headers_admin,
        ).status_code
        == 400
    )

    # Clearing assigned_warehouse_id explicitly sets None and causes fail-closed on scoped routes
    cleared_mgr = client.patch(
        f"/api/users/{mgr_id}",
        json={"full_name": "Cleared Manager", "assigned_warehouse_id": None},
        headers=headers_a,
    )
    assert cleared_mgr.status_code == 200, cleared_mgr.text
    assert cleared_mgr.json()["assigned_warehouse_id"] is None
    assert cleared_mgr.json()["full_name"] == "Cleared Manager"

    mgr_token = _login(client, "prov-mgr@stockpulse.ai", "StrongPassword123")
    assert client.get("/api/inventory", headers={"Authorization": f"Bearer {mgr_token}"}).status_code == 403

    # Re-assign active warehouse then change role to distributor -> auto-clears assigned_warehouse_id
    reassigned = client.patch(
        f"/api/users/{mgr_id}",
        json={"assigned_warehouse_id": gota_wh["id"]},
        headers=headers_a,
    )
    assert reassigned.status_code == 200
    assert reassigned.json()["assigned_warehouse_id"] == gota_wh["id"]

    promoted = client.patch(
        f"/api/users/{mgr_id}",
        json={"role": "distributor"},
        headers=headers_admin,
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "distributor"
    assert promoted.json()["assigned_warehouse_id"] is None

    # 3. Verify AuditLog records for user.create and user.update
    with TestingSession() as s:
        user_audits = s.scalars(
            select(AuditLog).where(AuditLog.entity_type == "user", AuditLog.entity_id == str(mgr_id))
        ).all()
        actions = {a.action for a in user_audits}
        assert "user.create" in actions
        assert "user.update" in actions

    # 4. Password reset invalidates pre-existing JWT tokens & blocks inactive users
    pre_reset_token = mgr_token
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {pre_reset_token}"}).status_code == 200

    forgot = client.post("/api/auth/forgot-password", json={"email": "prov-mgr@stockpulse.ai"})
    assert forgot.status_code == 200
    raw_reset_tok = forgot.json()["dev_reset_token"]

    reset_ok = client.post(
        "/api/auth/reset-password",
        json={"token": raw_reset_tok, "new_password": "EvenStrongerPassword789"},
    )
    assert reset_ok.status_code == 200
    # Existing JWT obtained before reset must be rejected immediately (401)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {pre_reset_token}"}).status_code == 401
    # New login works cleanly
    new_mgr_token = _login(client, "prov-mgr@stockpulse.ai", "EvenStrongerPassword789")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_mgr_token}"}).status_code == 200

    # Issue a reset token while active, deactivate user, then verify both forgot & reset are blocked
    forgot_before_disable = client.post("/api/auth/forgot-password", json={"email": "prov-mgr@stockpulse.ai"})
    assert forgot_before_disable.status_code == 200
    pending_reset_tok = forgot_before_disable.json()["dev_reset_token"]

    deactivated = client.patch(
        f"/api/users/{mgr_id}",
        json={"is_active": False},
        headers=headers_admin,
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["is_active"] is False

    forgot_while_inactive = client.post("/api/auth/forgot-password", json={"email": "prov-mgr@stockpulse.ai"})
    assert forgot_while_inactive.status_code == 200
    assert "dev_reset_token" not in forgot_while_inactive.json()

    reset_while_inactive = client.post(
        "/api/auth/reset-password",
        json={"token": pending_reset_tok, "new_password": "ShouldNotWorkPassword999"},
    )
    assert reset_while_inactive.status_code == 403

    # 5. Config enforcement outside development: DEBUG=False and strong non-default JWT_SECRET_KEY
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=True,
            JWT_SECRET_KEY="xK9#pL2$vQ7!mR4@zN8^wB5&tY1*cF6%",
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=False,
            JWT_SECRET_KEY="stockpulse-dev-secret-change-in-production-min-32-chars",
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="staging",
            DEBUG=False,
            JWT_SECRET_KEY="short-weak-secret",
        )
    prod_ok = Settings(
        _env_file=None,
        APP_ENV="production",
        DEBUG=False,
        JWT_SECRET_KEY="xK9#pL2$vQ7!mR4@zN8^wB5&tY1*cF6%",
    )
    assert prod_ok.DEBUG is False
    assert prod_ok.APP_ENV == "production"
    _ = Warehouse


def test_capacity_and_stock_bounds_issue5(client_and_session):
    import shutil
    import sqlite3
    from pathlib import Path
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect
    from sqlalchemy.exc import IntegrityError
    from app.database.models import Product, StockTransferRequest, Warehouse

    client, TestingSession = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_b = {"Authorization": f"Bearer {_login(client, 'dist-b@stockpulse.ai', 'Demo@1234')}"}

    # 1. Warehouse capacity_units validation on create & update
    assert (
        client.post(
            "/api/warehouses",
            json={
                "name": "Zero Cap Hub",
                "address": "1 Test Rd",
                "locality": "Paldi",
                "city": "Ahmedabad",
                "latitude": 23.01,
                "longitude": 72.56,
                "capacity_units": 0,
            },
            headers=headers_a,
        ).status_code
        == 422
    )
    wh_cap_res = client.post(
        "/api/warehouses",
        json={
            "name": "Paldi Bounded Hub",
            "address": "10 Paldi Cross Rd",
            "locality": "Paldi",
            "city": "Ahmedabad",
            "latitude": 23.01,
            "longitude": 72.56,
            "capacity_units": 100,
        },
        headers=headers_a,
    )
    assert wh_cap_res.status_code == 201, wh_cap_res.text
    paldi_wh = wh_cap_res.json()
    assert paldi_wh["capacity_units"] == 100

    # Create two products to test inventory min/max bounds & capacity enforcement
    p1 = client.post(
        "/api/products",
        json={
            "sku": "CAP-BND-01",
            "name": "Bounded Cola",
            "category": "Beverages",
            "unit_price": 30.0,
            "cost_price": 20.0,
        },
        headers=headers_a,
    ).json()
    p2 = client.post(
        "/api/products",
        json={
            "sku": "CAP-BND-02",
            "name": "Bounded Chips",
            "category": "Snacks",
            "unit_price": 20.0,
            "cost_price": 12.0,
        },
        headers=headers_a,
    ).json()

    # 2. Enforce min_stock_level <= max_stock_level on creation & updates
    bad_inv_create = client.post(
        "/api/inventory",
        json={
            "warehouse_id": paldi_wh["id"],
            "product_id": p1["id"],
            "available_quantity": 20,
            "min_stock_level": 80,
            "max_stock_level": 40,
        },
        headers=headers_a,
    )
    assert bad_inv_create.status_code == 422

    # Valid equal boundary (min == max) succeeds
    ok_inv = client.post(
        "/api/inventory",
        json={
            "warehouse_id": paldi_wh["id"],
            "product_id": p1["id"],
            "available_quantity": 60,
            "min_stock_level": 40,
            "max_stock_level": 40,
        },
        headers=headers_a,
    )
    assert ok_inv.status_code == 201, ok_inv.text
    inv_id = ok_inv.json()["id"]

    # Invalid update: both provided with min > max -> 422
    assert (
        client.patch(
            f"/api/inventory/{inv_id}/adjust",
            json={"movement_type": "adjustment", "quantity": 0, "min_stock_level": 50, "max_stock_level": 30},
            headers=headers_a,
        ).status_code
        == 422
    )
    # Invalid update: raising min above existing max -> 400
    assert (
        client.patch(
            f"/api/inventory/{inv_id}/adjust",
            json={"movement_type": "adjustment", "quantity": 0, "min_stock_level": 45},
            headers=headers_a,
        ).status_code
        == 400
    )
    # Invalid update: lowering max below existing min -> 400
    assert (
        client.patch(
            f"/api/inventory/{inv_id}/adjust",
            json={"movement_type": "adjustment", "quantity": 0, "max_stock_level": 35},
            headers=headers_a,
        ).status_code
        == 400
    )

    # 3. Capacity enforcement on warehouse shrink, inventory create, adjust, and transfer completion
    assert (
        client.patch(
            f"/api/warehouses/{paldi_wh['id']}",
            json={"capacity_units": 50},
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": paldi_wh["id"],
                "product_id": p2["id"],
                "available_quantity": 50,
                "min_stock_level": 10,
                "max_stock_level": 60,
            },
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/inventory/{inv_id}/adjust",
            json={"movement_type": "inbound", "quantity": 50},
            headers=headers_a,
        ).status_code
        == 400
    )

    # Valid adjustment within remaining capacity (60 + 20 <= 100) succeeds
    ok_adj = client.patch(
        f"/api/inventory/{inv_id}/adjust",
        json={"movement_type": "inbound", "quantity": 20, "max_stock_level": 90},
        headers=headers_a,
    )
    assert ok_adj.status_code == 200
    assert ok_adj.json()["available_quantity"] == 80
    assert ok_adj.json()["max_stock_level"] == 90

    # Transfer completion into Paldi exceeding capacity (80 + 30 > 100) fails cleanly (400)
    wh_b = client.get("/api/warehouses", headers=headers_b).json()[0]
    with TestingSession() as s:
        p1_b = Product(
            distributor_id=wh_b["distributor_id"],
            sku="CAP-BND-01",
            name="Bounded Cola",
            category="Beverages",
            unit_price=30.0,
            cost_price=20.0,
        )
        s.add(p1_b)
        s.flush()
        s.add(
            Inventory(
                distributor_id=wh_b["distributor_id"],
                warehouse_id=wh_b["id"],
                product_id=p1_b.id,
                available_quantity=100,
                min_stock_level=10,
                max_stock_level=150,
            )
        )
        cap_tr = StockTransferRequest(
            transfer_code="TR-2026-CAP1",
            source_distributor_id=wh_b["distributor_id"],
            destination_distributor_id=paldi_wh["distributor_id"],
            source_warehouse_id=wh_b["id"],
            destination_warehouse_id=paldi_wh["id"],
            product_id=p1_b.id,
            sku="CAP-BND-01",
            product_name="Bounded Cola",
            suggested_quantity=30,
            source_available_excess=90,
            destination_shortage=30,
            source_stock_after=70,
            destination_stock_after=110,
            source_reserve_cover_days=999.0,
            reserve_policy_days=7,
            distance_km=10.0,
            eta_hours=1.9,
            estimated_transport_cost=497.0,
            estimated_purchase_avoided=600.0,
            net_savings=103.0,
            explanation="Capacity boundary transfer test",
            status="pending",
        )
        s.add(cap_tr)
        s.commit()
        cap_tr_id = cap_tr.id

    assert client.post(f"/api/transfers/{cap_tr_id}/approve", headers=headers_b).status_code == 200
    over_cap_complete = client.post(f"/api/transfers/{cap_tr_id}/complete", headers=headers_a)
    assert over_cap_complete.status_code == 400

    # 4. DB CheckConstraints enforce bounds at SQLite level too
    with TestingSession() as s:
        bad_wh = Warehouse(
            code="bad-cap-wh",
            distributor_id=paldi_wh["distributor_id"],
            name="Bad Cap",
            address="1 Bad St",
            locality="Paldi",
            city="Ahmedabad",
            latitude=23.0,
            longitude=72.5,
            capacity_units=0,
        )
        s.add(bad_wh)
        with pytest.raises(IntegrityError):
            s.flush()
        s.rollback()

    # 5. Alembic migration compatibility (on isolated temp copies; live DB untouched)
    backend_root = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_root / "migrations"))

    # 5a. Upgrade a fresh copy of existing stockpulse.db (if present) or a 5e5a6c867e90 DB to head and back
    fd_mig, mig_db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd_mig)
    try:
        live_db = backend_root / "stockpulse.db"
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{mig_db_path}")
        if live_db.is_file():
            shutil.copyfile(live_db, mig_db_path)
            command.downgrade(alembic_cfg, "5e5a6c867e90")
        else:
            command.upgrade(alembic_cfg, "5e5a6c867e90")

        # Simulate a legacy out-of-range row prior to upgrading to head
        conn = sqlite3.connect(mig_db_path)
        first_wh_id = conn.execute("SELECT id FROM warehouses LIMIT 1").fetchone()
        if first_wh_id is not None:
            conn.execute("UPDATE warehouses SET capacity_units = 0 WHERE id = ?", (first_wh_id[0],))
            conn.commit()
        conn.close()

        command.upgrade(alembic_cfg, "head")

        mig_engine = create_engine(f"sqlite:///{mig_db_path}", future=True)
        try:
            insp = inspect(mig_engine)
            wh_checks = {ck.get("name") for ck in insp.get_check_constraints("warehouses")}
            inv_checks = {ck.get("name") for ck in insp.get_check_constraints("inventory")}
            assert "ck_warehouse_capacity_positive" in wh_checks
            assert "ck_inv_min_le_max" in inv_checks
        finally:
            mig_engine.dispose()

        conn = sqlite3.connect(mig_db_path)
        if first_wh_id is not None:
            cap_val = conn.execute("SELECT capacity_units FROM warehouses WHERE id = ?", (first_wh_id[0],)).fetchone()[0]
            assert cap_val == 5000
        conn.close()

        command.downgrade(alembic_cfg, "5e5a6c867e90")
        command.upgrade(alembic_cfg, "head")
    finally:
        if os.path.exists(mig_db_path):
            os.remove(mig_db_path)

    # 5b. Test upgrading a legacy DB without capacity_units column
    fd_leg, leg_db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd_leg)
    try:
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{leg_db_path}")
        command.upgrade(alembic_cfg, "5e5a6c867e90")
        conn = sqlite3.connect(leg_db_path)
        conn.execute(
            "CREATE TABLE warehouses_legacy AS SELECT id, code, distributor_id, name, address, locality, city, latitude, longitude, location_geom, is_active, created_at FROM warehouses"
        )
        conn.execute("DROP TABLE warehouses")
        conn.execute("ALTER TABLE warehouses_legacy RENAME TO warehouses")
        conn.commit()
        conn.close()

        command.upgrade(alembic_cfg, "head")
        leg_engine = create_engine(f"sqlite:///{leg_db_path}", future=True)
        try:
            insp = inspect(leg_engine)
            wh_cols = {c["name"] for c in insp.get_columns("warehouses")}
            wh_checks = {ck.get("name") for ck in insp.get_check_constraints("warehouses")}
            assert "capacity_units" in wh_cols
            assert "ck_warehouse_capacity_positive" in wh_checks
        finally:
            leg_engine.dispose()
    finally:
        if os.path.exists(leg_db_path):
            os.remove(leg_db_path)


def test_redistribution_eligibility_and_rollback_issue6(client_and_session):
    from datetime import date, timedelta
    from app.database.models import Product, StockTransferRequest
    from app.ml.redistribution import apply_transfer_decision

    client, TestingSession = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_b = {"Authorization": f"Bearer {_login(client, 'dist-b@stockpulse.ai', 'Demo@1234')}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    wh_b = client.get("/api/warehouses", headers=headers_b).json()[0]
    today = date.today()

    # 1. Expired / imminent-expiry source stock (<= 3 days) must NOT generate recommendations
    exp_a = client.post(
        "/api/products",
        json={
            "sku": "ISS6-EXP-01",
            "name": "Expiring Juice",
            "category": "Beverages",
            "unit_price": 40.0,
            "cost_price": 24.0,
            "expiry_date": (today - timedelta(days=1)).isoformat(),
        },
        headers=headers_a,
    ).json()
    exp_b = client.post(
        "/api/products",
        json={
            "sku": "ISS6-EXP-01",
            "name": "Expiring Juice",
            "category": "Beverages",
            "unit_price": 40.0,
            "cost_price": 24.0,
            "expiry_date": (today + timedelta(days=90)).isoformat(),
        },
        headers=headers_b,
    ).json()
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": naroda_wh["id"],
                "product_id": exp_a["id"],
                "available_quantity": 250,
                "min_stock_level": 20,
                "max_stock_level": 300,
                "expiry_date": (today - timedelta(days=1)).isoformat(),
            },
            headers=headers_a,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": wh_b["id"],
                "product_id": exp_b["id"],
                "available_quantity": 5,
                "min_stock_level": 50,
                "max_stock_level": 200,
            },
            headers=headers_b,
        ).status_code
        == 201
    )

    # 2. Archived destination product must NOT generate recommendations
    arch_a = client.post(
        "/api/products",
        json={
            "sku": "ISS6-ARCH-02",
            "name": "Archived Snack",
            "category": "Snacks",
            "unit_price": 35.0,
            "cost_price": 20.0,
        },
        headers=headers_a,
    ).json()
    arch_b = client.post(
        "/api/products",
        json={
            "sku": "ISS6-ARCH-02",
            "name": "Archived Snack",
            "category": "Snacks",
            "unit_price": 35.0,
            "cost_price": 20.0,
        },
        headers=headers_b,
    ).json()
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": naroda_wh["id"],
                "product_id": arch_a["id"],
                "available_quantity": 250,
                "min_stock_level": 20,
                "max_stock_level": 300,
            },
            headers=headers_a,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": wh_b["id"],
                "product_id": arch_b["id"],
                "available_quantity": 5,
                "min_stock_level": 50,
                "max_stock_level": 200,
            },
            headers=headers_b,
        ).status_code
        == 201
    )
    assert client.delete(f"/api/products/{arch_b['id']}", headers=headers_b).status_code == 200

    # 3. Fresh active pair DOES generate a transfer recommendation
    fresh_a = client.post(
        "/api/products",
        json={
            "sku": "ISS6-FRESH-03",
            "name": "Fresh Water 1L",
            "category": "Beverages",
            "unit_price": 35.0,
            "cost_price": 20.0,
            "expiry_date": (today + timedelta(days=90)).isoformat(),
        },
        headers=headers_a,
    ).json()
    fresh_b = client.post(
        "/api/products",
        json={
            "sku": "ISS6-FRESH-03",
            "name": "Fresh Water 1L",
            "category": "Beverages",
            "unit_price": 35.0,
            "cost_price": 20.0,
            "expiry_date": (today + timedelta(days=90)).isoformat(),
        },
        headers=headers_b,
    ).json()
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": naroda_wh["id"],
                "product_id": fresh_a["id"],
                "available_quantity": 260,
                "min_stock_level": 20,
                "max_stock_level": 300,
                "expiry_date": (today + timedelta(days=90)).isoformat(),
            },
            headers=headers_a,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/inventory",
            json={
                "warehouse_id": wh_b["id"],
                "product_id": fresh_b["id"],
                "available_quantity": 5,
                "min_stock_level": 60,
                "max_stock_level": 200,
            },
            headers=headers_b,
        ).status_code
        == 201
    )

    gen_res = client.post("/api/transfers/recommendations/generate", headers=headers_a)
    assert gen_res.status_code == 200, gen_res.text
    gen_skus = {t["sku"] for t in gen_res.json()}
    assert "ISS6-EXP-01" not in gen_skus
    assert "ISS6-ARCH-02" not in gen_skus
    assert "ISS6-FRESH-03" in gen_skus

    fresh_tr = next(t for t in gen_res.json() if t["sku"] == "ISS6-FRESH-03")
    assert (
        client.post(f"/api/transfers/{fresh_tr['id']}/approve", headers=headers_a).status_code
        == 200
    )

    # 4. Completion re-validates destination product active status & source expiry
    # 4a. Archive destination product after approval -> completion returns 400 and leaves stock unchanged
    assert client.delete(f"/api/products/{fresh_b['id']}", headers=headers_b).status_code == 200
    comp_archived_dst = client.post(f"/api/transfers/{fresh_tr['id']}/complete", headers=headers_a)
    assert comp_archived_dst.status_code == 400

    # Restore active destination product, then expire source stock -> completion returns 400
    with TestingSession() as s:
        p_b_row = s.get(Product, fresh_b["id"])
        assert p_b_row is not None
        p_b_row.is_active = True
        s.commit()

    assert (
        client.patch(
            f"/api/products/{fresh_a['id']}",
            json={"expiry_date": (today + timedelta(days=2)).isoformat()},
            headers=headers_a,
        ).status_code
        == 200
    )
    with TestingSession() as s:
        inv_src = s.query(Inventory).filter(
            Inventory.warehouse_id == naroda_wh["id"],
            Inventory.product_id == fresh_a["id"],
        ).one()
        inv_src.expiry_date = today + timedelta(days=2)
        s.commit()

    comp_expired_src = client.post(f"/api/transfers/{fresh_tr['id']}/complete", headers=headers_a)
    assert comp_expired_src.status_code == 400

    # Restore fresh expiry and verify DB inventory remained untouched through both rejected completions
    with TestingSession() as s:
        inv_src = s.query(Inventory).filter(
            Inventory.warehouse_id == naroda_wh["id"],
            Inventory.product_id == fresh_a["id"],
        ).one()
        inv_dst = s.query(Inventory).filter(
            Inventory.warehouse_id == wh_b["id"],
            Inventory.product_id == fresh_b["id"],
        ).one()
        assert inv_src.available_quantity == 260
        assert inv_dst.available_quantity == 5
        inv_src.expiry_date = today + timedelta(days=90)
        p_a_row = s.get(Product, fresh_a["id"])
        assert p_a_row is not None
        p_a_row.expiry_date = today + timedelta(days=90)
        s.commit()

    # 5. Rollback safety: simulate DB commit failure mid-transfer and verify zero partial inventory update
    with TestingSession() as s:
        tr_row = s.get(StockTransferRequest, fresh_tr["id"])
        assert tr_row is not None
        orig_commit = s.commit

        def failing_commit():
            raise RuntimeError("Simulated commit failure")

        s.commit = failing_commit  # type: ignore[method-assign]
        with pytest.raises(RuntimeError, match="Simulated commit failure"):
            apply_transfer_decision(
                s,
                transfer=tr_row,
                decision="completed",
                actor_user_id=1,
                actor_user_email="dist-a@stockpulse.ai",
                actor_distributor_id=naroda_wh["distributor_id"],
                reason="Rollback test",
            )
        s.commit = orig_commit  # type: ignore[method-assign]

    with TestingSession() as s:
        inv_src_chk = s.query(Inventory).filter(
            Inventory.warehouse_id == naroda_wh["id"],
            Inventory.product_id == fresh_a["id"],
        ).one()
        inv_dst_chk = s.query(Inventory).filter(
            Inventory.warehouse_id == wh_b["id"],
            Inventory.product_id == fresh_b["id"],
        ).one()
        tr_chk = s.get(StockTransferRequest, fresh_tr["id"])
        assert tr_chk is not None
        assert tr_chk.status == "approved"
        assert inv_src_chk.available_quantity == 260
        assert inv_dst_chk.available_quantity == 5

    # Finally, valid completion succeeds cleanly
    final_comp = client.post(f"/api/transfers/{fresh_tr['id']}/complete", headers=headers_a)
    assert final_comp.status_code == 200, final_comp.text
    assert final_comp.json()["status"] == "completed"
    qty_moved = fresh_tr["suggested_quantity"]
    inv_a_final = next(
        i for i in client.get("/api/inventory", headers=headers_a).json() if i["sku"] == "ISS6-FRESH-03"
    )
    inv_b_final = next(
        i for i in client.get("/api/inventory", headers=headers_b).json() if i["sku"] == "ISS6-FRESH-03"
    )
    assert inv_a_final["available_quantity"] == 260 - qty_moved
    assert inv_b_final["available_quantity"] == 5 + qty_moved


def test_forecast_freshness_and_dashboard_selection_issue7(client_and_session):
    from datetime import date, timedelta
    from app.database.models import Forecast

    client, TestingSession = client_and_session
    headers_a = {"Authorization": f"Bearer {_login(client, 'dist-a@stockpulse.ai', 'Demo@1234')}"}
    headers_wh = {"Authorization": f"Bearer {_login(client, 'wh-a@stockpulse.ai', 'Demo@1234')}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")
    prods_a = client.get("/api/products", headers=headers_a).json()
    bev_a = next(p for p in prods_a if p["sku"] == "BEV-500-CL")
    snk_a = next(p for p in prods_a if p["sku"] == "SNK-200-GL")

    inv_a = client.get("/api/inventory", headers=headers_a).json()
    naroda_bev = next(i for i in inv_a if i["sku"] == "BEV-500-CL" and i["warehouse_id"] == naroda_wh["id"])
    gota_items = [i for i in inv_a if i["warehouse_id"] == gota_wh["id"]]
    # Find the stocked Gota item with the lowest product_id (excluding any BEV-500-CL if absent)
    assert all(i["sku"] != "BEV-500-CL" for i in gota_items)
    expected_gota_prod_item = min(gota_items, key=lambda x: x["product_id"])

    # 1. Secondary / single-warehouse / non-14d forecast must NOT hijack dist-a primary_forecast
    gen_secondary = client.post(
        "/api/forecast/generate",
        json={
            "product_id": snk_a["id"],
            "warehouse_id": naroda_wh["id"],
            "horizon_days": 30,
        },
        headers=headers_a,
    )
    assert gen_secondary.status_code == 200

    # Generate matching aggregate 14d forecast for primary product BEV-500-CL
    gen_primary = client.post(
        "/api/forecast/generate",
        json={"product_id": bev_a["id"], "horizon_days": 14},
        headers=headers_a,
    )
    assert gen_primary.status_code == 200
    assert gen_primary.json()["locality"] == "All Localities"
    cached_primary_id = gen_primary.json()["id"]

    dash_dist = client.get("/api/dashboard/summary", headers=headers_a).json()
    assert dash_dist["primary_forecast"] is not None
    assert dash_dist["primary_forecast"]["id"] == cached_primary_id
    assert dash_dist["primary_forecast"]["sku"] == "BEV-500-CL"
    assert dash_dist["primary_forecast"]["locality"] == "All Localities"
    assert dash_dist["primary_forecast"]["horizon_days"] == 14
    assert dash_dist["primary_forecast"]["current_stock"] == naroda_bev["available_quantity"]

    # 2. Dashboard location & search scope select the right stocked product & warehouse scope
    dash_gota = client.get("/api/dashboard/summary?location=Gota", headers=headers_a).json()
    assert dash_gota["primary_forecast"] is not None
    assert dash_gota["primary_forecast"]["locality"] == "Gota"
    assert dash_gota["primary_forecast"]["product_id"] == expected_gota_prod_item["product_id"]
    assert dash_gota["primary_forecast"]["current_stock"] == expected_gota_prod_item["available_quantity"]

    dash_search_oil = client.get("/api/dashboard/summary?search=STP-1L-SO", headers=headers_a).json()
    assert dash_search_oil["primary_forecast"] is not None
    assert dash_search_oil["primary_forecast"]["sku"] == "STP-1L-SO"

    dash_search_none = client.get("/api/dashboard/summary?search=NONEXISTENT-999", headers=headers_a).json()
    assert dash_search_none["primary_forecast"] is None

    # 3. Warehouse manager isolation: receives Naroda forecast only, never Gota or All Localities
    dash_wh = client.get("/api/dashboard/summary", headers=headers_wh).json()
    assert dash_wh["primary_forecast"] is not None
    assert dash_wh["primary_forecast"]["locality"] == "Naroda"
    assert dash_wh["primary_forecast"]["sku"] == "BEV-500-CL"
    assert dash_wh["primary_forecast"]["current_stock"] == naroda_bev["available_quantity"]

    # 4. Inventory adjustment invalidates stale cached forecast & updates dashboard primary_forecast
    new_qty = naroda_bev["available_quantity"] - 25
    adj_res = client.patch(
        f"/api/inventory/{naroda_bev['id']}/adjust",
        json={"movement_type": "set", "quantity": new_qty, "notes": "Issue 7 forecast invalidation check"},
        headers=headers_a,
    )
    assert adj_res.status_code == 200

    history_ids_after_adj = {f["id"] for f in client.get("/api/forecast/history", headers=headers_a).json()}
    assert cached_primary_id not in history_ids_after_adj

    dash_after_adj = client.get("/api/dashboard/summary", headers=headers_a).json()
    assert dash_after_adj["primary_forecast"]["current_stock"] == new_qty
    dash_wh_after_adj = client.get("/api/dashboard/summary", headers=headers_wh).json()
    assert dash_wh_after_adj["primary_forecast"]["current_stock"] == new_qty

    # 5. Re-persist forecast then upload sales CSV (with inventory deduction) -> invalidates stale forecast
    gen_before_sale = client.post(
        "/api/forecast/generate",
        json={"product_id": bev_a["id"], "horizon_days": 14},
        headers=headers_a,
    )
    assert gen_before_sale.status_code == 200
    pre_sale_fc_id = gen_before_sale.json()["id"]
    pre_sale_demand = gen_before_sale.json()["predicted_demand"]

    sale_date = date.today().isoformat()
    surge_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        f"BEV-500-CL,Beverage 500 ml,45,{sale_date},Naroda,34.0,ISS7-SURGE-1\n"
    )
    up_res = client.post(
        "/api/sales/upload?deduct_inventory=true",
        files={"file": ("iss7_surge.csv", io.BytesIO(surge_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert up_res.status_code == 200
    assert up_res.json()["valid_rows"] == 1

    history_ids_after_sale = {f["id"] for f in client.get("/api/forecast/history", headers=headers_a).json()}
    assert pre_sale_fc_id not in history_ids_after_sale

    dash_after_sale = client.get("/api/dashboard/summary", headers=headers_a).json()
    assert dash_after_sale["primary_forecast"]["current_stock"] == new_qty - 45
    assert dash_after_sale["primary_forecast"]["predicted_demand"] != pre_sale_demand

    # 6. Defense-in-depth staleness check: even an un-invalidated DB row with mismatched stock/timestamp is bypassed
    with TestingSession() as s:
        stale_fc = Forecast(
            distributor_id=naroda_wh["distributor_id"],
            warehouse_id=None,
            product_id=bev_a["id"],
            locality="All Localities",
            horizon_days=14,
            model_used="xgboost",
            is_demo_estimate=False,
            history_days_count=35,
            predicted_demand=99999,
            current_stock=new_qty + 500,
            expected_shortage=0,
            expected_excess=0,
            recommended_reorder_qty=0,
            confidence_score=0.9,
            trend_pct=0.0,
            stockout_date=None,
            series_json=[],
            drivers_json=[],
            created_at=date.today() - timedelta(days=5),  # type: ignore[arg-type]
        )
        s.add(stale_fc)
        s.commit()

    dash_defensive = client.get("/api/dashboard/summary", headers=headers_a).json()
    assert dash_defensive["primary_forecast"]["current_stock"] == new_qty - 45
    assert dash_defensive["primary_forecast"]["predicted_demand"] != 99999


def test_sales_csv_reliability_issue8(client_and_session, monkeypatch):
    from datetime import date
    from sqlalchemy import select
    from sqlalchemy.orm import Session
    from app.core.config import get_settings
    from app.database.models import Sale, SalesUpload, Warehouse

    client, SessionLocal = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    token_b = _login(client, "dist-b@stockpulse.ai", "Demo@1234")
    token_wh_a = _login(client, "wh-a@stockpulse.ai", "Demo@1234")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    headers_wh_a = {"Authorization": f"Bearer {token_wh_a}"}

    settings = get_settings()
    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if "naroda" in w["locality"].lower())
    gota_wh = next(w for w in whs_a if "gota" in w["locality"].lower())
    whs_b = client.get("/api/warehouses", headers=headers_b).json()
    dist_b_wh = whs_b[0]

    # 1. Missing warehouse column for multi-warehouse distributor is rejected upfront (no file written)
    before_files = set(settings.upload_path.iterdir())
    no_wh_col_csv = (
        "sku,product_name,quantity_sold,sales_date,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,4,2026-12-21,34.0,ISS8-MISSING-COL-1\n"
    )
    res_no_col = client.post(
        "/api/sales/upload",
        files={"file": ("no_wh_col.csv", io.BytesIO(no_wh_col_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_no_col.status_code == 400, res_no_col.text
    assert "warehouse" in res_no_col.json()["detail"].lower()
    assert set(settings.upload_path.iterdir()) == before_files

    # 2. Blank warehouse cell for multi-warehouse distributor does NOT fall back to warehouses[0]
    blank_wh_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,4,2026-12-21,,34.0,ISS8-BLANK-1\n"
    )
    res_blank = client.post(
        "/api/sales/upload",
        files={"file": ("blank_wh.csv", io.BytesIO(blank_wh_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_blank.status_code == 200, res_blank.text
    blank_body = res_blank.json()
    assert blank_body["valid_rows"] == 0
    assert blank_body["error_rows"] == 1
    assert blank_body["status"] == "failed"
    assert "multiple active warehouses" in blank_body["errors"][0]["reason"].lower()

    # 3. Loose substring matching ("Nar" -> Naroda) is rejected; exact padded/case-normalized match succeeds
    substr_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,3,2026-12-21,Nar,34.0,ISS8-SUBSTR-1\n"
    )
    res_substr = client.post(
        "/api/sales/upload",
        files={"file": ("substr.csv", io.BytesIO(substr_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_substr.status_code == 200, res_substr.text
    assert res_substr.json()["valid_rows"] == 0
    assert res_substr.json()["error_rows"] == 1
    assert "unknown warehouse" in res_substr.json()["errors"][0]["reason"].lower()

    padded_exact_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,3,2026-12-21,  gOtA  ,34.0,ISS8-PADDED-1\n"
    )
    res_padded = client.post(
        "/api/sales/upload",
        files={"file": ("padded.csv", io.BytesIO(padded_exact_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_padded.status_code == 200, res_padded.text
    assert res_padded.json()["valid_rows"] == 1
    assert res_padded.json()["error_rows"] == 0
    with SessionLocal() as s:
        padded_sale = s.scalar(
            select(Sale)
            .where(Sale.upload_id == res_padded.json()["id"])
            .limit(1)
        )
        assert padded_sale is not None
        assert padded_sale.warehouse_id == gota_wh["id"]

    # 4. Ambiguous locality/name is rejected, inactive warehouse is rejected, and retry with unique code works
    with SessionLocal() as s:
        dist_id = naroda_wh["distributor_id"]
        paldi_1 = Warehouse(
            distributor_id=dist_id,
            name="Paldi North Hub",
            code="PALDI-N",
            address="Plot 10, Paldi Cross Road",
            locality="Paldi",
            latitude=23.014,
            longitude=72.563,
            capacity_units=1000,
            is_active=True,
        )
        paldi_2 = Warehouse(
            distributor_id=dist_id,
            name="Paldi South Hub",
            code="PALDI-S",
            address="Plot 22, Paldi Bhattha",
            locality="Paldi",
            latitude=23.010,
            longitude=72.565,
            capacity_units=1000,
            is_active=True,
        )
        inactive_wh = Warehouse(
            distributor_id=dist_id,
            name="Closed Vatva Depot",
            code="VATVA-OFF",
            address="Plot 99, GIDC Vatva",
            locality="Vatva",
            latitude=22.961,
            longitude=72.634,
            capacity_units=500,
            is_active=False,
        )
        s.add_all([paldi_1, paldi_2, inactive_wh])
        s.commit()
        s.refresh(paldi_2)
        s.refresh(inactive_wh)
        paldi_2_id = paldi_2.id
        inactive_wh_id = inactive_wh.id

    ambig_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,2,2026-12-22,Paldi,34.0,ISS8-AMBIG-1\n"
        "BEV-500-CL,Beverage 500 ml,2,2026-12-22,VATVA-OFF,34.0,ISS8-INACT-1\n"
    )
    res_ambig = client.post(
        "/api/sales/upload",
        files={"file": ("ambig_inactive.csv", io.BytesIO(ambig_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_ambig.status_code == 200, res_ambig.text
    ambig_body = res_ambig.json()
    assert ambig_body["valid_rows"] == 0
    assert ambig_body["error_rows"] == 2
    assert ambig_body["status"] == "failed"
    assert "ambiguous" in ambig_body["errors"][0]["reason"].lower()
    assert "inactive" in ambig_body["errors"][1]["reason"].lower()

    # Retrying after failed upload with unique warehouse code succeeds
    exact_code_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,2,2026-12-22,PALDI-S,34.0,ISS8-CODE-1\n"
    )
    res_code = client.post(
        "/api/sales/upload",
        files={"file": ("paldi_code.csv", io.BytesIO(exact_code_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_code.status_code == 200, res_code.text
    assert res_code.json()["valid_rows"] == 1
    with SessionLocal() as s:
        sale_code = s.scalar(select(Sale).where(Sale.upload_id == res_code.json()["id"]))
        assert sale_code is not None
        assert sale_code.warehouse_id == paldi_2_id

    # Explicit inactive warehouse_id param rejected cleanly
    res_inact_param = client.post(
        f"/api/sales/upload?warehouse_id={inactive_wh_id}",
        files={"file": ("inact_param.csv", io.BytesIO(no_wh_col_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_inact_param.status_code == 400
    assert "inactive" in res_inact_param.json()["detail"].lower()

    # 5. Cross-tenant & warehouse_manager unauthorized warehouse checks + explicit warehouse_id support
    res_cross_param = client.post(
        f"/api/sales/upload?warehouse_id={dist_b_wh['id']}",
        files={"file": ("cross_param.csv", io.BytesIO(no_wh_col_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_cross_param.status_code == 403

    cross_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        f"BEV-500-CL,Beverage 500 ml,2,2026-12-22,{dist_b_wh['code']},34.0,ISS8-CROSS-1\n"
    )
    res_cross_row = client.post(
        "/api/sales/upload",
        files={"file": ("cross_row.csv", io.BytesIO(cross_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_cross_row.status_code == 200
    assert res_cross_row.json()["valid_rows"] == 0
    assert res_cross_row.json()["error_rows"] == 1

    # Explicit warehouse_id allows no-warehouse-column upload for multi-warehouse distributor
    res_explicit = client.post(
        f"/api/sales/upload?warehouse_id={naroda_wh['id']}",
        files={"file": ("explicit_naroda.csv", io.BytesIO(no_wh_col_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_explicit.status_code == 200, res_explicit.text
    assert res_explicit.json()["valid_rows"] == 1

    # Conflicting warehouse_id and row warehouse is rejected
    conflict_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,2,2026-12-22,Gota,34.0,ISS8-CONFLICT-1\n"
    )
    res_conflict = client.post(
        f"/api/sales/upload?warehouse_id={naroda_wh['id']}",
        files={"file": ("conflict.csv", io.BytesIO(conflict_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_conflict.status_code == 200
    assert res_conflict.json()["valid_rows"] == 0
    assert res_conflict.json()["error_rows"] == 1
    assert "does not match" in res_conflict.json()["errors"][0]["reason"].lower()

    # Warehouse manager restricted to assigned warehouse (Naroda)
    res_mgr_other_param = client.post(
        f"/api/sales/upload?warehouse_id={gota_wh['id']}",
        files={"file": ("mgr_other.csv", io.BytesIO(no_wh_col_csv.encode("utf-8")), "text/csv")},
        headers=headers_wh_a,
    )
    assert res_mgr_other_param.status_code == 403

    mgr_other_row_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,5,2026-12-23,Gota,34.0,ISS8-MGR-OTHER-ROW-1\n"
    )
    res_mgr_other_row = client.post(
        "/api/sales/upload",
        files={"file": ("mgr_other_row.csv", io.BytesIO(mgr_other_row_csv.encode("utf-8")), "text/csv")},
        headers=headers_wh_a,
    )
    assert res_mgr_other_row.status_code == 200
    assert res_mgr_other_row.json()["valid_rows"] == 0
    assert res_mgr_other_row.json()["error_rows"] == 1
    assert "outside your assigned scope" in res_mgr_other_row.json()["errors"][0]["reason"].lower()

    mgr_no_col_csv = (
        "sku,product_name,quantity_sold,sales_date,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,5,2026-12-23,34.0,ISS8-MGR-NARODA-1\n"
    )
    res_mgr_ok = client.post(
        "/api/sales/upload",
        files={"file": ("mgr_naroda.csv", io.BytesIO(mgr_no_col_csv.encode("utf-8")), "text/csv")},
        headers=headers_wh_a,
    )
    assert res_mgr_ok.status_code == 200, res_mgr_ok.text
    assert res_mgr_ok.json()["valid_rows"] == 1
    with SessionLocal() as s:
        mgr_sale = s.scalar(select(Sale).where(Sale.upload_id == res_mgr_ok.json()["id"]))
        assert mgr_sale is not None
        assert mgr_sale.warehouse_id == naroda_wh["id"]

    # 6. Orphaned file cleanup after DB commit failure (preserving previous completed files)
    with SessionLocal() as s:
        prev_upload = s.get(SalesUpload, res_code.json()["id"])
        assert prev_upload is not None
        from pathlib import Path

        prev_file = Path(prev_upload.stored_path)
        assert prev_file.is_file()

    files_before_fail = set(settings.upload_path.iterdir())
    orig_commit = Session.commit

    def _boom_commit(self):
        raise RuntimeError("simulated database commit failure")

    monkeypatch.setattr(Session, "commit", _boom_commit)
    fail_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "BEV-500-CL,Beverage 500 ml,6,2026-12-24,Gota,34.0,ISS8-COMMIT-FAIL-1\n"
    )
    with pytest.raises(RuntimeError, match="simulated database commit failure"):
        client.post(
            "/api/sales/upload",
            files={"file": ("fail_commit.csv", io.BytesIO(fail_csv.encode("utf-8")), "text/csv")},
            headers=headers_a,
        )
    monkeypatch.setattr(Session, "commit", orig_commit)

    # New orphaned file was removed AND existing completed upload's file survived untouched
    assert prev_file.is_file()
    assert set(settings.upload_path.iterdir()) == files_before_fail

    # Retrying the same file after transient DB commit failure succeeds cleanly
    res_retry_after_fail = client.post(
        "/api/sales/upload",
        files={"file": ("fail_commit.csv", io.BytesIO(fail_csv.encode("utf-8")), "text/csv")},
        headers=headers_a,
    )
    assert res_retry_after_fail.status_code == 200, res_retry_after_fail.text
    assert res_retry_after_fail.json()["valid_rows"] == 1


def test_purchase_orders_and_warehouse_deactivation_issue9(client_and_session, monkeypatch):
    import shutil
    import sqlite3
    from pathlib import Path
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, inspect, select
    from sqlalchemy.orm import Session
    from app.database.models import (
        AuditLog,
        InventoryMovement,
        InventoryRisk,
        Product,
        PurchaseOrder,
        StockTransferRequest,
    )

    client, SessionLocal = client_and_session
    token_a = _login(client, "dist-a@stockpulse.ai", "Demo@1234")
    token_b = _login(client, "dist-b@stockpulse.ai", "Demo@1234")
    token_wh_a = _login(client, "wh-a@stockpulse.ai", "Demo@1234")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    headers_wh_a = {"Authorization": f"Bearer {token_wh_a}"}

    whs_a = client.get("/api/warehouses", headers=headers_a).json()
    naroda_wh = next(w for w in whs_a if w["locality"] == "Naroda")
    gota_wh = next(w for w in whs_a if w["locality"] == "Gota")
    wh_b = client.get("/api/warehouses", headers=headers_b).json()[0]

    # Create a dedicated bounded warehouse + product for exact PO & deactivation tests
    po_wh_res = client.post(
        "/api/warehouses",
        json={
            "name": "Maninagar PO Hub",
            "address": "Plot 44, Maninagar East",
            "locality": "Maninagar",
            "city": "Ahmedabad",
            "latitude": 22.996,
            "longitude": 72.603,
            "capacity_units": 120,
        },
        headers=headers_a,
    )
    assert po_wh_res.status_code == 201, po_wh_res.text
    po_wh = po_wh_res.json()

    po_prod_res = client.post(
        "/api/products",
        json={
            "sku": "ISS9-PO-01",
            "name": "Issue9 Reorder Tea",
            "category": "Beverages",
            "unit_price": 60.0,
            "cost_price": 40.0,
        },
        headers=headers_a,
    )
    assert po_prod_res.status_code == 201, po_prod_res.text
    po_prod = po_prod_res.json()

    inv_init_res = client.post(
        "/api/inventory",
        json={
            "warehouse_id": po_wh["id"],
            "product_id": po_prod["id"],
            "available_quantity": 50,
            "min_stock_level": 20,
            "max_stock_level": 90,
        },
        headers=headers_a,
    )
    assert inv_init_res.status_code == 201, inv_init_res.text
    po_inv_id = inv_init_res.json()["id"]

    # 1. Creation defaults, draft update, and validation guards
    bad_qty_res = client.post(
        "/api/purchase-orders",
        json={"warehouse_id": po_wh["id"], "product_id": po_prod["id"], "quantity": 0},
        headers=headers_a,
    )
    assert bad_qty_res.status_code == 422

    bad_cost_res = client.post(
        "/api/purchase-orders",
        json={"warehouse_id": po_wh["id"], "product_id": po_prod["id"], "quantity": 10, "unit_cost": -5.0},
        headers=headers_a,
    )
    assert bad_cost_res.status_code == 422

    # Cross-tenant creation rejected (dist-b targeting dist-a warehouse)
    assert (
        client.post(
            "/api/purchase-orders",
            json={"warehouse_id": po_wh["id"], "product_id": po_prod["id"], "quantity": 10},
            headers=headers_b,
        ).status_code
        == 403
    )

    po_create_res = client.post(
        "/api/purchase-orders",
        json={
            "warehouse_id": po_wh["id"],
            "product_id": po_prod["id"],
            "quantity": 30,
            "supplier_name": "Gujarat Tea Wholesale",
            "supplier_reference": "SUP-REF-101",
            "notes": "Initial restock order",
        },
        headers=headers_a,
    )
    assert po_create_res.status_code == 201, po_create_res.text
    po_data = po_create_res.json()
    po_id = po_data["id"]
    assert po_data["status"] == "draft"
    assert po_data["unit_cost"] == 40.0
    assert po_data["total_cost"] == 1200.0
    assert po_data["supplier_name"] == "Gujarat Tea Wholesale"
    assert po_data["po_code"].startswith("PO-")

    # Update draft recalculates total_cost
    po_patch_res = client.patch(
        f"/api/purchase-orders/{po_id}",
        json={"quantity": 40, "unit_cost": 42.5},
        headers=headers_a,
    )
    assert po_patch_res.status_code == 200, po_patch_res.text
    assert po_patch_res.json()["quantity"] == 40
    assert po_patch_res.json()["total_cost"] == 1700.0

    # 2. Invalid lifecycle transitions from draft
    assert client.post(f"/api/purchase-orders/{po_id}/approve", headers=headers_a).status_code == 400
    assert client.post(f"/api/purchase-orders/{po_id}/receive", headers=headers_a).status_code == 400

    # Submit draft -> submitted
    sub_res = client.post(f"/api/purchase-orders/{po_id}/submit", headers=headers_a)
    assert sub_res.status_code == 200
    assert sub_res.json()["status"] == "submitted"
    assert sub_res.json()["submitted_at"] is not None

    # Cannot edit or re-submit or directly receive while submitted
    assert client.patch(f"/api/purchase-orders/{po_id}", json={"quantity": 10}, headers=headers_a).status_code == 400
    assert client.post(f"/api/purchase-orders/{po_id}/submit", headers=headers_a).status_code == 400
    assert client.post(f"/api/purchase-orders/{po_id}/receive", headers=headers_a).status_code == 400

    # Tenant isolation: dist-b cannot read/approve/receive/cancel dist-a PO
    assert client.get(f"/api/purchase-orders/{po_id}", headers=headers_b).status_code == 403
    assert client.post(f"/api/purchase-orders/{po_id}/approve", headers=headers_b).status_code == 403
    assert client.post(f"/api/purchase-orders/{po_id}/receive", headers=headers_b).status_code == 403
    assert client.post(f"/api/purchase-orders/{po_id}/cancel", headers=headers_b).status_code == 403

    # Warehouse manager (Naroda) cannot access Maninagar PO or self-approve a Naroda PO
    assert client.get(f"/api/purchase-orders/{po_id}", headers=headers_wh_a).status_code == 403
    assert (
        client.post(
            "/api/purchase-orders",
            json={"warehouse_id": gota_wh["id"], "product_id": po_prod["id"], "quantity": 10},
            headers=headers_wh_a,
        ).status_code
        == 403
    )

    mgr_po_res = client.post(
        "/api/purchase-orders",
        json={
            "warehouse_id": naroda_wh["id"],
            "product_id": po_prod["id"],
            "quantity": 15,
            "submit_immediately": True,
        },
        headers=headers_wh_a,
    )
    assert mgr_po_res.status_code == 201, mgr_po_res.text
    mgr_po_id = mgr_po_res.json()["id"]
    assert mgr_po_res.json()["status"] == "submitted"
    # Manager cannot approve even their own warehouse PO
    assert client.post(f"/api/purchase-orders/{mgr_po_id}/approve", headers=headers_wh_a).status_code == 403
    # Manager CAN cancel their submitted PO; cannot see Maninagar PO in list
    mgr_pos = client.get("/api/purchase-orders", headers=headers_wh_a).json()
    assert all(p["warehouse_id"] == naroda_wh["id"] for p in mgr_pos)
    assert client.post(f"/api/purchase-orders/{mgr_po_id}/cancel", headers=headers_wh_a).status_code == 200

    # Approve Maninagar PO as distributor -> approved
    app_res = client.post(f"/api/purchase-orders/{po_id}/approve", headers=headers_a)
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"
    assert app_res.json()["approved_at"] is not None

    # Test transactional rollback if commit fails during receive
    orig_commit = Session.commit

    def _boom_po_commit(self):
        raise RuntimeError("simulated PO receive commit error")

    monkeypatch.setattr(Session, "commit", _boom_po_commit)
    with pytest.raises(RuntimeError, match="simulated PO receive commit error"):
        client.post(f"/api/purchase-orders/{po_id}/receive", headers=headers_a)
    monkeypatch.setattr(Session, "commit", orig_commit)

    # After rollback, PO stays approved and inventory remains 50
    assert client.get(f"/api/purchase-orders/{po_id}", headers=headers_a).json()["status"] == "approved"
    with SessionLocal() as s:
        inv_chk = s.get(Inventory, po_inv_id)
        assert inv_chk is not None
        assert inv_chk.available_quantity == 50

    # 3. Receive PO successfully -> inventory updates +50->90, movement + audit + notification logged
    rec_res = client.post(
        f"/api/purchase-orders/{po_id}/receive",
        json={"notes": "Dock 2 GRN complete"},
        headers=headers_a,
    )
    assert rec_res.status_code == 200, rec_res.text
    rec_body = rec_res.json()
    assert rec_body["status"] == "received"
    assert rec_body["received_at"] is not None

    with SessionLocal() as s:
        inv_after = s.get(Inventory, po_inv_id)
        assert inv_after is not None
        assert inv_after.available_quantity == 90
        po_movs = s.scalars(
            select(InventoryMovement).where(
                InventoryMovement.reference_type == "purchase_order",
                InventoryMovement.reference_id == rec_body["po_code"],
            )
        ).all()
        assert len(po_movs) == 1
        assert po_movs[0].quantity_delta == 40
        po_audit = s.scalar(
            select(AuditLog).where(
                AuditLog.entity_type == "purchase_order",
                AuditLog.entity_id == rec_body["po_code"],
                AuditLog.action == "purchase_order.receive",
            )
        )
        assert po_audit is not None

    # Re-receiving same PO is rejected (no duplicate inventory addition)
    rec_again = client.post(f"/api/purchase-orders/{po_id}/receive", headers=headers_a)
    assert rec_again.status_code == 400
    assert "already been received" in rec_again.json()["detail"].lower()
    assert client.post(f"/api/purchase-orders/{po_id}/cancel", headers=headers_a).status_code == 400
    with SessionLocal() as s:
        inv_still = s.get(Inventory, po_inv_id)
        assert inv_still is not None
        assert inv_still.available_quantity == 90

    # 4. Capacity validation on PO receive + distributor cancellation of approved PO
    over_cap_po = client.post(
        "/api/purchase-orders",
        json={
            "warehouse_id": po_wh["id"],
            "product_id": po_prod["id"],
            "quantity": 40,  # 90 + 40 = 130 > 120 capacity
            "submit_immediately": True,
        },
        headers=headers_a,
    ).json()
    assert client.post(f"/api/purchase-orders/{over_cap_po['id']}/approve", headers=headers_a).status_code == 200
    over_rec = client.post(f"/api/purchase-orders/{over_cap_po['id']}/receive", headers=headers_a)
    assert over_rec.status_code == 400
    assert "capacity" in over_rec.json()["detail"].lower()
    assert client.get(f"/api/purchase-orders/{over_cap_po['id']}", headers=headers_a).json()["status"] == "approved"

    # Cancel approved PO cleanly -> cancelled, cannot receive afterwards
    cancel_app = client.post(
        f"/api/purchase-orders/{over_cap_po['id']}/cancel",
        json={"reason": "Exceeds bay capacity"},
        headers=headers_a,
    )
    assert cancel_app.status_code == 200
    assert cancel_app.json()["status"] == "cancelled"
    assert client.post(f"/api/purchase-orders/{over_cap_po['id']}/receive", headers=headers_a).status_code == 400

    # 5. Warehouse deactivation lifecycle:
    # 5a. Open transfer blocks deactivation
    with SessionLocal() as s:
        open_tr = StockTransferRequest(
            transfer_code="TR-2026-ISS9",
            source_distributor_id=po_wh["distributor_id"],
            destination_distributor_id=po_wh["distributor_id"],
            source_warehouse_id=po_wh["id"],
            destination_warehouse_id=naroda_wh["id"],
            product_id=po_prod["id"],
            sku=po_prod["sku"],
            product_name=po_prod["name"],
            suggested_quantity=10,
            source_available_excess=20,
            destination_shortage=10,
            source_stock_after=80,
            destination_stock_after=10,
            source_reserve_cover_days=20.0,
            reserve_policy_days=7,
            distance_km=5.0,
            eta_hours=1.4,
            estimated_transport_cost=389.0,
            estimated_purchase_avoided=400.0,
            net_savings=11.0,
            explanation="Open transfer blocking deactivation test",
            status="pending",
        )
        # Also create an unresolved risk row for po_wh
        open_risk = InventoryRisk(
            distributor_id=po_wh["distributor_id"],
            warehouse_id=po_wh["id"],
            product_id=po_prod["id"],
            risk_category="overstock",
            risk_level="medium",
            affected_quantity=10,
            estimated_financial_impact=400.0,
            confidence=0.85,
            days_until_impact=25,
            evidence_json=["Test overstock risk before deactivation"],
            recommended_action="Hold PO",
            is_resolved=False,
        )
        s.add_all([open_tr, open_risk])
        s.commit()
        open_tr_id = open_tr.id
        open_risk_id = open_risk.id

    deact_blocked_tr = client.patch(
        f"/api/warehouses/{po_wh['id']}",
        json={"is_active": False},
        headers=headers_a,
    )
    assert deact_blocked_tr.status_code == 400
    assert "transfer" in deact_blocked_tr.json()["detail"].lower()

    # Reject the open transfer cleanly
    assert client.post(f"/api/transfers/{open_tr_id}/reject", headers=headers_a).status_code == 200

    # 5b. Open PO blocks deactivation
    open_po_res = client.post(
        "/api/purchase-orders",
        json={"warehouse_id": po_wh["id"], "product_id": po_prod["id"], "quantity": 5},
        headers=headers_a,
    )
    assert open_po_res.status_code == 201
    open_po_id = open_po_res.json()["id"]

    deact_blocked_po = client.patch(
        f"/api/warehouses/{po_wh['id']}",
        json={"is_active": False},
        headers=headers_a,
    )
    assert deact_blocked_po.status_code == 400
    assert "purchase order" in deact_blocked_po.json()["detail"].lower()

    # Cancel open PO cleanly
    assert client.post(f"/api/purchase-orders/{open_po_id}/cancel", headers=headers_a).status_code == 200

    # 5c. Now deactivation succeeds, marks unresolved risks resolved, and preserves audit history
    deact_ok = client.patch(
        f"/api/warehouses/{po_wh['id']}",
        json={"is_active": False},
        headers=headers_a,
    )
    assert deact_ok.status_code == 200, deact_ok.text
    assert deact_ok.json()["is_active"] is False

    with SessionLocal() as s:
        risk_after = s.get(InventoryRisk, open_risk_id)
        assert risk_after is not None
        assert risk_after.is_resolved is True
        hist_tr = s.get(StockTransferRequest, open_tr_id)
        assert hist_tr is not None and hist_tr.status == "rejected"
        hist_po = s.get(PurchaseOrder, po_id)
        assert hist_po is not None and hist_po.status == "received"
        hist_audits = s.scalars(
            select(AuditLog).where(
                AuditLog.entity_type == "purchase_order",
                AuditLog.entity_id == rec_body["po_code"],
            )
        ).all()
        assert len(hist_audits) >= 3  # create, approve, receive preserved

    # 5d. Inactive warehouse blocks new inventory ops, POs, sales imports, and transfer approval/completion
    assert (
        client.patch(
            f"/api/inventory/{po_inv_id}/adjust",
            json={"movement_type": "inbound", "quantity": 5},
            headers=headers_a,
        ).status_code
        == 400
    )
    po_prod2 = client.post(
        "/api/products",
        json={"sku": "ISS9-PO-02", "name": "Blocked Inact Item", "category": "Snacks", "unit_price": 20.0, "cost_price": 10.0},
        headers=headers_a,
    ).json()
    assert (
        client.post(
            "/api/inventory",
            json={"warehouse_id": po_wh["id"], "product_id": po_prod2["id"], "available_quantity": 5},
            headers=headers_a,
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/purchase-orders",
            json={"warehouse_id": po_wh["id"], "product_id": po_prod["id"], "quantity": 5},
            headers=headers_a,
        ).status_code
        == 400
    )
    inact_csv = (
        "sku,product_name,quantity_sold,sales_date,warehouse,selling_price,transaction_id\n"
        "ISS9-PO-01,Issue9 Reorder Tea,2,2026-12-25,Maninagar,60.0,ISS9-INACT-SALE-1\n"
    )
    assert (
        client.post(
            f"/api/sales/upload?warehouse_id={po_wh['id']}",
            files={"file": ("inact_wh.csv", io.BytesIO(inact_csv.encode("utf-8")), "text/csv")},
            headers=headers_a,
        ).status_code
        == 400
    )

    with SessionLocal() as s:
        legacy_tr = StockTransferRequest(
            transfer_code="TR-2026-INACT9",
            source_distributor_id=po_wh["distributor_id"],
            destination_distributor_id=po_wh["distributor_id"],
            source_warehouse_id=naroda_wh["id"],
            destination_warehouse_id=po_wh["id"],
            product_id=po_prod["id"],
            sku=po_prod["sku"],
            product_name=po_prod["name"],
            suggested_quantity=5,
            source_available_excess=10,
            destination_shortage=5,
            source_stock_after=5,
            destination_stock_after=95,
            source_reserve_cover_days=10.0,
            reserve_policy_days=7,
            distance_km=5.0,
            eta_hours=1.4,
            estimated_transport_cost=369.0,
            estimated_purchase_avoided=200.0,
            net_savings=-169.0,
            explanation="Legacy transfer targeting inactive warehouse",
            status="pending",
        )
        s.add(legacy_tr)
        s.commit()
        legacy_tr_id = legacy_tr.id
    assert client.post(f"/api/transfers/{legacy_tr_id}/approve", headers=headers_a).status_code == 400

    # 6. Alembic migration verification on an isolated copy of existing stockpulse.db
    backend_root = Path(__file__).resolve().parents[1]
    live_db = backend_root / "stockpulse.db"
    alembic_cfg = Config(str(backend_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_root / "migrations"))

    fd_mig, mig_db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd_mig)
    try:
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{mig_db_path}")
        if live_db.is_file():
            shutil.copyfile(live_db, mig_db_path)
            conn = sqlite3.connect(mig_db_path)
            before_counts = {
                tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                for tbl in ("distributors", "warehouses", "products", "inventory", "sales")
            }
            conn.close()
        else:
            command.upgrade(alembic_cfg, "8b3c1d2e4f5a")
            before_counts = None

        command.upgrade(alembic_cfg, "head")
        mig_engine = create_engine(f"sqlite:///{mig_db_path}", future=True)
        try:
            insp = inspect(mig_engine)
            assert "purchase_orders" in insp.get_table_names()
            po_cols = {c["name"] for c in insp.get_columns("purchase_orders")}
            assert {"po_code", "warehouse_id", "product_id", "quantity", "unit_cost", "total_cost", "status"}.issubset(
                po_cols
            )
            po_checks = {ck.get("name") for ck in insp.get_check_constraints("purchase_orders")}
            assert "ck_po_qty_positive" in po_checks
            assert "ck_po_unit_cost_nonneg" in po_checks
        finally:
            mig_engine.dispose()

        if before_counts is not None:
            conn = sqlite3.connect(mig_db_path)
            after_counts = {
                tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                for tbl in ("distributors", "warehouses", "products", "inventory", "sales")
            }
            conn.close()
            assert after_counts == before_counts

        command.downgrade(alembic_cfg, "8b3c1d2e4f5a")
        mig_engine2 = create_engine(f"sqlite:///{mig_db_path}", future=True)
        try:
            assert "purchase_orders" not in inspect(mig_engine2).get_table_names()
        finally:
            mig_engine2.dispose()
        command.upgrade(alembic_cfg, "head")
    finally:
        if os.path.exists(mig_db_path):
            os.remove(mig_db_path)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
