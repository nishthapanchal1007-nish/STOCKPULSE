from datetime import date, timedelta
import hashlib
import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.database.models import (
    Distributor,
    Inventory,
    InventoryMovement,
    Product,
    Sale,
    User,
    Warehouse,
)
from app.ml.forecasting import generate_demand_forecast
from app.ml.redistribution import generate_redistribution_recommendations
from app.ml.risk_detector import refresh_inventory_risks
from app.services.audit import log_audit


def _sale_hash(dist_id: int, wh_id: int, prod_id: int, d: date, qty: int, price: float) -> str:
    raw = f"{dist_id}|{wh_id}|{prod_id}|{d.isoformat()}|{qty}|{price:.2f}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def seed_database(db: Session) -> None:
    if db.scalar(select(Distributor).limit(1)) is not None:
        print("Database already seeded — skipping.")
        return

    today = date.today()

    # 1. Distributors (Ahmedabad cluster)
    dist_a = Distributor(
        code="dist-a",
        name="Distributor A · Patel Distributors",
        locality="Naroda",
        city="Ahmedabad",
        contact_email="dist-a@stockpulse.ai",
        contact_phone="+91-98250-11001",
        share_excess_stock=True,
        reserve_policy_days=7,
    )
    dist_b = Distributor(
        code="dist-b",
        name="Distributor B · Horizon Supply",
        locality="Satellite",
        city="Ahmedabad",
        contact_email="dist-b@stockpulse.ai",
        contact_phone="+91-98250-11002",
        share_excess_stock=True,
        reserve_policy_days=7,
    )
    dist_c = Distributor(
        code="dist-c",
        name="Distributor C · Sabarmati Logistics",
        locality="Chandkheda",
        city="Ahmedabad",
        contact_email="dist-c@stockpulse.ai",
        contact_phone="+91-98250-11003",
        share_excess_stock=True,
        reserve_policy_days=7,
    )
    dist_d = Distributor(
        code="dist-d",
        name="Distributor D · Metro FMCG Hub",
        locality="Maninagar",
        city="Ahmedabad",
        contact_email="dist-d@stockpulse.ai",
        contact_phone="+91-98250-11004",
        share_excess_stock=True,
        reserve_policy_days=7,
    )
    db.add_all([dist_a, dist_b, dist_c, dist_d])
    db.flush()

    # 2. Warehouses with real Ahmedabad WGS-84 coordinates (PostGIS POINT)
    wh_a = Warehouse(
        code="wh-naroda",
        distributor_id=dist_a.id,
        name="Naroda Central DC",
        address="Plot 42, GIDC Phase II, Naroda, Ahmedabad 382330",
        locality="Naroda",
        city="Ahmedabad",
        latitude=23.0745,
        longitude=72.6512,
        location_geom=(23.0745, 72.6512),
        capacity_units=8000,
    )
    wh_a2 = Warehouse(
        code="wh-gota",
        distributor_id=dist_a.id,
        name="Gota North Annex",
        address="18 SG Highway Service Rd, Gota, Ahmedabad 382481",
        locality="Gota",
        city="Ahmedabad",
        latitude=23.1016,
        longitude=72.5407,
        location_geom=(23.1016, 72.5407),
        capacity_units=4500,
    )
    wh_b = Warehouse(
        code="wh-satellite",
        distributor_id=dist_b.id,
        name="Satellite West Hub",
        address="100 Feet Anand Nagar Rd, Satellite, Ahmedabad 380015",
        locality="Satellite",
        city="Ahmedabad",
        latitude=23.0268,
        longitude=72.5177,
        location_geom=(23.0268, 72.5177),
        capacity_units=6000,
    )
    wh_c = Warehouse(
        code="wh-chandkheda",
        distributor_id=dist_c.id,
        name="Chandkheda Distribution Yard",
        address="Visat Gandhinagar Hwy, Chandkheda, Ahmedabad 382424",
        locality="Chandkheda",
        city="Ahmedabad",
        latitude=23.1128,
        longitude=72.5832,
        location_geom=(23.1128, 72.5832),
        capacity_units=5500,
    )
    wh_d = Warehouse(
        code="wh-maninagar",
        distributor_id=dist_d.id,
        name="Maninagar South Depot",
        address="Khokhra Circle Industrial Estate, Maninagar, Ahmedabad 380008",
        locality="Maninagar",
        city="Ahmedabad",
        latitude=22.9962,
        longitude=72.6095,
        location_geom=(22.9962, 72.6095),
        capacity_units=5000,
    )
    db.add_all([wh_a, wh_a2, wh_b, wh_c, wh_d])
    db.flush()

    # 3. Users (Admin, Distributors, Warehouse Manager)
    demo_pw = hash_password("Demo@1234")
    admin_pw = hash_password("Admin@1234")
    users = [
        User(
            email="admin@stockpulse.ai",
            full_name="Aarav Mehta (Admin)",
            hashed_password=admin_pw,
            role="admin",
            distributor_id=dist_a.id,
        ),
        User(
            email="dist-a@stockpulse.ai",
            full_name="Rohan Patel",
            hashed_password=demo_pw,
            role="distributor",
            distributor_id=dist_a.id,
        ),
        User(
            email="wh-a@stockpulse.ai",
            full_name="Karan Desai (Naroda Manager)",
            hashed_password=demo_pw,
            role="warehouse_manager",
            distributor_id=dist_a.id,
            assigned_warehouse_id=wh_a.id,
        ),
        User(
            email="dist-b@stockpulse.ai",
            full_name="Neha Shah",
            hashed_password=demo_pw,
            role="distributor",
            distributor_id=dist_b.id,
        ),
        User(
            email="dist-c@stockpulse.ai",
            full_name="Vikram Joshi",
            hashed_password=demo_pw,
            role="distributor",
            distributor_id=dist_c.id,
        ),
        User(
            email="dist-d@stockpulse.ai",
            full_name="Priya Trivedi",
            hashed_password=demo_pw,
            role="distributor",
            distributor_id=dist_d.id,
        ),
    ]
    db.add_all(users)
    db.flush()

    # 4. FMCG Product Catalog (consistent SKUs across distributors for matching)
    catalog = [
        ("BEV-500-CL", "Beverage 500 ml", "Beverages", "PulseCola", 34.0, 24.0, today + timedelta(days=120)),
        ("BEV-200-BM", "Buttermilk 200 ml", "Beverages", "AmulFresh", 16.0, 11.0, today + timedelta(days=11)),
        ("SNK-200-GL", "Glucose Biscuits 200 g", "Snacks", "ParleGold", 20.0, 14.0, today + timedelta(days=180)),
        ("SNK-070-ND", "Instant Noodles 70 g", "Snacks", "QuickBite", 14.0, 9.5, today + timedelta(days=150)),
        ("HC-1KG-DP", "Detergent Powder 1 kg", "Home Care", "CleanWave", 98.0, 72.0, None),
        ("HC-500-TC", "Toilet Cleaner 500 ml", "Home Care", "SparkHome", 84.0, 56.0, today + timedelta(days=26)),
        ("STP-1L-SO", "Sunflower Oil 1 L", "Staples", "SunDrop", 145.0, 118.0, today + timedelta(days=240)),
        ("STP-1KG-TD", "Toor Dal 1 kg", "Staples", "DesiHarvest", 156.0, 128.0, today + timedelta(days=210)),
    ]

    products_by_dist: dict[int, dict[str, Product]] = {}
    for dist in [dist_a, dist_b, dist_c, dist_d]:
        products_by_dist[dist.id] = {}
        for sku, name, cat, brand, up, cp, exp in catalog:
            p = Product(
                distributor_id=dist.id,
                sku=sku,
                name=name,
                category=cat,
                brand=brand,
                unit_price=up,
                cost_price=cp,
                expiry_date=exp,
            )
            db.add(p)
            products_by_dist[dist.id][sku] = p
    db.flush()

    # 5. Inventory records (including Naroda 300 excess & Satellite 200 shortage scenario)
    # Note: For BEV-500-CL at Naroda, daily vel ~14 -> 7d reserve = 98 -> available 398 => 300 excess!
    # At Satellite, daily vel ~18 -> 14d demand = 252 -> available 50 => ~202 shortage!
    inventory_specs = [
        # Distributor A (Naroda + Gota) — BEV-500-CL has 300 excess units above 100-unit reserve
        (dist_a.id, wh_a.id, "BEV-500-CL", "R-A01", "B2026-NV01", 400, 0, 100, 260, today + timedelta(days=120)),
        (dist_a.id, wh_a.id, "BEV-200-BM", "R-A02", "B2026-BM11", 190, 0, 60, 240, today + timedelta(days=11)),
        (dist_a.id, wh_a.id, "SNK-200-GL", "R-B01", "B2026-GL04", 260, 10, 90, 420, today + timedelta(days=180)),
        (dist_a.id, wh_a.id, "SNK-070-ND", "R-B02", "B2026-ND09", 45, 0, 80, 360, today + timedelta(days=150)),
        (dist_a.id, wh_a.id, "HC-1KG-DP", "R-C01", "B2026-DP02", 210, 0, 60, 320, None),
        (dist_a.id, wh_a.id, "HC-500-TC", "R-C02", "B2026-TC01", 140, 0, 40, 220, today + timedelta(days=26)),
        (dist_a.id, wh_a.id, "STP-1L-SO", "R-D01", "B2026-SO05", 460, 0, 80, 300, today + timedelta(days=240)),
        (dist_a.id, wh_a2.id, "STP-1KG-TD", "R-D02", "B2026-TD03", 185, 0, 70, 320, today + timedelta(days=210)),

        # Distributor B (Satellite) — BEV-500-CL shortage of 200 units
        (dist_b.id, wh_b.id, "BEV-500-CL", "R-A01", "B2026-ST01", 50, 0, 100, 380, today + timedelta(days=110)),
        (dist_b.id, wh_b.id, "SNK-200-GL", "R-B01", "B2026-ST02", 240, 0, 80, 360, today + timedelta(days=175)),
        (dist_b.id, wh_b.id, "HC-1KG-DP", "R-C01", "B2026-ST03", 35, 0, 90, 320, None),
        (dist_b.id, wh_b.id, "STP-1L-SO", "R-D01", "B2026-ST04", 190, 0, 70, 320, today + timedelta(days=200)),

        # Distributor C (Chandkheda) — Balanced
        (dist_c.id, wh_c.id, "BEV-500-CL", "R-A01", "B2026-CH01", 160, 0, 80, 260, today + timedelta(days=115)),
        (dist_c.id, wh_c.id, "SNK-070-ND", "R-B02", "B2026-CH02", 290, 0, 70, 320, today + timedelta(days=140)),
        (dist_c.id, wh_c.id, "STP-1KG-TD", "R-D02", "B2026-CH03", 150, 0, 60, 300, today + timedelta(days=190)),

        # Distributor D (Maninagar) — Slow-moving / Excess Detergent Powder
        (dist_d.id, wh_d.id, "HC-1KG-DP", "R-C01", "B2026-MN01", 420, 0, 60, 240, None),
        (dist_d.id, wh_d.id, "BEV-500-CL", "R-A01", "B2026-MN02", 140, 0, 70, 240, today + timedelta(days=130)),
        (dist_d.id, wh_d.id, "STP-1L-SO", "R-D01", "B2026-MN03", 230, 0, 60, 300, today + timedelta(days=220)),
    ]

    for dist_id, wh_id, sku, rack, batch, avail, res, min_l, max_l, exp in inventory_specs:
        prod = products_by_dist[dist_id][sku]
        inv = Inventory(
            distributor_id=dist_id,
            warehouse_id=wh_id,
            product_id=prod.id,
            rack_code=rack,
            batch_number=batch,
            available_quantity=avail,
            reserved_quantity=res,
            min_stock_level=min_l,
            max_stock_level=max_l,
            expiry_date=exp,
            share_for_transfer=True,
        )
        db.add(inv)
        db.flush()
        db.add(
            InventoryMovement(
                distributor_id=dist_id,
                inventory_id=inv.id,
                warehouse_id=wh_id,
                product_id=prod.id,
                movement_type="inbound",
                quantity_delta=avail,
                previous_quantity=0,
                new_quantity=avail,
                reference_type="seed",
                notes="Initial seeded stock position",
            )
        )

    # 6. 35 days of realistic daily historical sales (so XGBoost activates cleanly!)
    sales_profiles = [
        (dist_a.id, wh_a.id, "BEV-500-CL", 7.0, 0.2),
        (dist_a.id, wh_a.id, "SNK-200-GL", 16.0, 0.2),
        (dist_a.id, wh_a.id, "SNK-070-ND", 19.0, 0.3),
        (dist_a.id, wh_a.id, "BEV-200-BM", 9.0, 0.15),
        (dist_a.id, wh_a.id, "STP-1L-SO", 6.0, 0.1),
        (dist_a.id, wh_a2.id, "STP-1KG-TD", 11.0, 0.2),
        (dist_b.id, wh_b.id, "BEV-500-CL", 15.6, 0.15),
        (dist_b.id, wh_b.id, "SNK-200-GL", 14.0, 0.2),
        (dist_b.id, wh_b.id, "HC-1KG-DP", 12.0, 0.2),
        (dist_c.id, wh_c.id, "BEV-500-CL", 9.8, 0.15),
        (dist_c.id, wh_c.id, "SNK-070-ND", 15.0, 0.25),
        (dist_d.id, wh_d.id, "BEV-500-CL", 8.5, 0.15),
        # Note: HC-1KG-DP at Maninagar intentionally has NO recent sales -> triggers Dead Stock risk!
    ]

    for dist_id, wh_id, sku, base_vel, amp in sales_profiles:
        prod = products_by_dist[dist_id][sku]
        for day_back in range(35, 0, -1):
            sdate = today - timedelta(days=day_back)
            weekend_boost = 1.22 if sdate.weekday() >= 5 else 1.0
            wave = 1.0 + amp * math.sin((35 - day_back) * 0.45)
            trend = 1.0 + (35 - day_back) * 0.004
            qty = max(1, int(round(base_vel * weekend_boost * wave * trend)))
            rhash = _sale_hash(dist_id, wh_id, prod.id, sdate, qty, prod.unit_price)
            db.add(
                Sale(
                    distributor_id=dist_id,
                    warehouse_id=wh_id,
                    product_id=prod.id,
                    sku=prod.sku,
                    product_name=prod.name,
                    quantity_sold=qty,
                    selling_price=prod.unit_price,
                    total_revenue=round(qty * prod.unit_price, 2),
                    sales_date=sdate,
                    row_hash=rhash,
                )
            )

    db.commit()

    # 7. Run ML Risk Scan, OR-Tools Redistribution Engine, and Initial Forecasts
    for d in [dist_a, dist_b, dist_c, dist_d]:
        refresh_inventory_risks(db, distributor_id=d.id)

    generate_redistribution_recommendations(db)

    generate_demand_forecast(
        db,
        distributor_id=dist_a.id,
        product_id=products_by_dist[dist_a.id]["BEV-500-CL"].id,
        warehouse_id=wh_a.id,
        horizon_days=14,
        persist=True,
    )
    generate_demand_forecast(
        db,
        distributor_id=dist_b.id,
        product_id=products_by_dist[dist_b.id]["BEV-500-CL"].id,
        warehouse_id=wh_b.id,
        horizon_days=14,
        persist=True,
    )

    log_audit(
        db,
        action="system.seed",
        entity_type="database",
        entity_id="demo_cluster",
        distributor_id=dist_a.id,
        user_email="system@stockpulse.ai",
        details={"cluster": "Ahmedabad", "distributors": 4},
    )
    db.commit()
    print("Seeded STOCKPULSE AI Ahmedabad demo cluster successfully.")


if __name__ == "__main__":
    from app.main import init_db

    init_db()
    with SessionLocal() as session:
        seed_database(session)
