from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import Sale, SalesUpload, User, Warehouse
from app.schemas.analytics import SaleOut, SalesUploadOut
from app.services.sales_processor import process_sales_file

router = APIRouter(prefix="/sales", tags=["Sales"])


@router.post("/upload", response_model=SalesUploadOut)
async def upload_sales_file(
    file: UploadFile = File(...),
    deduct_inventory: bool = Query(default=False),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    if not file.filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")

    content = await file.read()
    try:
        upload = process_sales_file(
            db,
            distributor_id=tenant_id,
            user_id=current_user.id,
            user_email=current_user.email,
            filename=file.filename,
            content=content,
            deduct_inventory=deduct_inventory,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return SalesUploadOut(
        id=upload.id,
        filename=upload.filename,
        file_type=upload.file_type,
        total_rows=upload.total_rows,
        valid_rows=upload.valid_rows,
        duplicate_rows=upload.duplicate_rows,
        error_rows=upload.error_rows,
        status=upload.status,
        errors=upload.errors_json or [],
        created_at=upload.created_at,
    )


@router.get("/uploads", response_model=list[SalesUploadOut])
def list_sales_uploads(
    distributor_id: int | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    rows = db.scalars(
        select(SalesUpload)
        .where(SalesUpload.distributor_id == tenant_id)
        .order_by(SalesUpload.created_at.desc(), SalesUpload.id.desc())
        .limit(limit)
    ).all()
    return [
        SalesUploadOut(
            id=u.id,
            filename=u.filename,
            file_type=u.file_type,
            total_rows=u.total_rows,
            valid_rows=u.valid_rows,
            duplicate_rows=u.duplicate_rows,
            error_rows=u.error_rows,
            status=u.status,
            errors=u.errors_json or [],
            created_at=u.created_at,
        )
        for u in rows
    ]


@router.get("", response_model=list[SaleOut])
def list_sales(
    sku: str | None = Query(default=None),
    warehouse_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    stmt = (
        select(Sale, Warehouse.name)
        .join(Warehouse, Sale.warehouse_id == Warehouse.id)
        .where(Sale.distributor_id == tenant_id)
    )
    if sku:
        stmt = stmt.where(Sale.sku.ilike(f"%{sku.strip()}%"))
    if warehouse_id is not None:
        stmt = stmt.where(Sale.warehouse_id == warehouse_id)

    rows = db.execute(stmt.order_by(Sale.sales_date.desc(), Sale.id.desc()).limit(limit)).all()
    return [
        SaleOut(
            id=s.id,
            distributor_id=s.distributor_id,
            upload_id=s.upload_id,
            warehouse_id=s.warehouse_id,
            warehouse_name=wh_name,
            product_id=s.product_id,
            sku=s.sku,
            product_name=s.product_name,
            quantity_sold=s.quantity_sold,
            selling_price=s.selling_price,
            total_revenue=s.total_revenue,
            sales_date=s.sales_date,
            created_at=s.created_at,
        )
        for s, wh_name in rows
    ]
