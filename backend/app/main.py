from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api import (
    auth,
    dashboard,
    distributors,
    forecast,
    inventory,
    notifications,
    products,
<<<<<<< HEAD
    purchase_orders,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    risks,
    sales,
    simulations,
    transfers,
    users,
    warehouses,
)
from app.core.config import get_settings
from app.core.deps import limiter
from app.database.connection import Base, engine

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Inventory & Supply Chain Intelligence Platform API",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error.", "error": str(exc) if settings.DEBUG else "Unexpected error"},
    )


api_router = APIRouter(prefix=settings.API_PREFIX)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(distributors.router)
api_router.include_router(warehouses.router)
api_router.include_router(products.router)
api_router.include_router(inventory.router)
<<<<<<< HEAD
api_router.include_router(purchase_orders.router)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
api_router.include_router(sales.router)
api_router.include_router(forecast.router)
api_router.include_router(risks.router)
api_router.include_router(transfers.router)
api_router.include_router(simulations.router)
api_router.include_router(notifications.router)
api_router.include_router(dashboard.router)

app.include_router(api_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": settings.APP_NAME, "env": settings.APP_ENV}


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
