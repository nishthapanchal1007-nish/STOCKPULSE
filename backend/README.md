# STOCKPULSE AI — Backend API & ML Engine

FastAPI + SQLAlchemy + Alembic + PostgreSQL/PostGIS + ML (`XGBoost`, `Scikit-learn`, `Pandas`) + `Google OR-Tools` backend for **STOCKPULSE AI**.

## Directory Structure

```text
backend/
  app/
    main.py                 # FastAPI app, CORS, rate limiting, Swagger (/docs)
    core/
      config.py             # Environment settings (.env)
      security.py           # bcrypt password hashing, JWT, reset tokens
      deps.py               # JWT bearer dependency, RBAC, tenant isolation
    database/
      connection.py         # SQLAlchemy 2.0 engine & session
      models.py             # 14 ORM models + PostGIS GeoPoint column
      seed.py               # Synthetic Ahmedabad cluster demo data
    schemas/                # Pydantic v2 request/response schemas
    api/                    # 13 modular REST routers (/api/*)
    services/
      sales_processor.py    # CSV/Excel validation, cleaning, SKU match, dedupe
      audit.py              # Audit logs & notifications helper
    ml/
      forecasting.py        # XGBoost / Ridge demand forecasting (7/14/30d)
      risk_detector.py      # Stockout, Overstock, Expiry & Dead-stock scanner
      redistribution.py     # OR-Tools Min-Cost Flow + human approval workflow
      simulator.py          # Non-mutating What-If simulator
    utils/geo.py            # Distance calculations
  migrations/               # Alembic migrations
  tests/                    # Pytest API & end-to-end workflow tests
  docker-compose.yml        # PostgreSQL + PostGIS container
  sample_sales_upload.csv   # Sample CSV for testing uploads
```

## Quick Start (Local Development)

1. **Create & activate Python virtual environment** (Python 3.13):
   ```powershell
   cd "c:\STOCKPULSE AI\backend"
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Database Configuration**:
   - **Option A (PostgreSQL + PostGIS via Docker)**:
     ```powershell
     docker compose up -d
     # Update backend/.env:
     # DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/stockpulse
     ```
   - **Option B (Zero-setup local SQLite fallback)**:
     Already configured in `backend/.env` (`DATABASE_URL=sqlite:///./stockpulse.db`).

3. **Run Migrations & Seed Demo Data**:
   ```powershell
   alembic upgrade head
   python -m app.database.seed
   ```

4. **Start FastAPI Server**:
   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```
   - Swagger UI: http://127.0.0.1:8000/docs
   - Health check: http://127.0.0.1:8000/health

5. **Run Automated Tests**:
   ```powershell
   pytest -v
   ```

## Demo Credentials
- **Distributor A (Naroda · 300 excess units)**: `dist-a@stockpulse.ai` / `Demo@1234`
- **Distributor B (Satellite · 200 units shortage)**: `dist-b@stockpulse.ai` / `Demo@1234`
- **Distributor C (Chandkheda)**: `dist-c@stockpulse.ai` / `Demo@1234`
- **Distributor D (Maninagar)**: `dist-d@stockpulse.ai` / `Demo@1234`
- **Warehouse Manager (Naroda DC)**: `wh-a@stockpulse.ai` / `Demo@1234`
- **Admin**: `admin@stockpulse.ai` / `Admin@1234`
