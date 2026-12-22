from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles, resolve_tenant_distributor_id
from app.database.connection import get_db
from app.database.models import Product, User
<<<<<<< HEAD
from app.ml.forecasting import invalidate_forecasts
from app.ml.risk_detector import refresh_inventory_risks
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from app.schemas.inventory import ProductCreate, ProductOut, ProductUpdate
from app.services.audit import log_audit

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=list[ProductOut])
def list_products(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    distributor_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    stmt = select(Product).where(Product.distributor_id == tenant_id, Product.is_active.is_(True))
    if category and category.lower() != "all":
        stmt = stmt.where(Product.category.ilike(category))
    if search:
        q = f"%{search.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(q), Product.sku.ilike(q), Product.brand.ilike(q)))
    return db.scalars(stmt.order_by(Product.id.asc())).all()


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    distributor_id: int | None = Query(default=None),
<<<<<<< HEAD
    current_user: User = Depends(require_roles("admin", "distributor")),
=======
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db: Session = Depends(get_db),
):
    tenant_id = resolve_tenant_distributor_id(current_user, distributor_id)
    sku_norm = payload.sku.strip().upper()
    existing = db.scalar(select(Product).where(Product.distributor_id == tenant_id, Product.sku == sku_norm))
    if existing:
        raise HTTPException(status_code=409, detail=f"Product with SKU '{sku_norm}' already exists.")

    product = Product(
        distributor_id=tenant_id,
        sku=sku_norm,
        name=payload.name.strip(),
        category=payload.category.strip(),
        brand=payload.brand.strip(),
        unit_price=payload.unit_price,
        cost_price=payload.cost_price,
        expiry_date=payload.expiry_date,
    )
    db.add(product)
    db.flush()
    log_audit(
        db,
        action="product.create",
        entity_type="product",
        entity_id=product.id,
        distributor_id=tenant_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details={"sku": product.sku, "name": product.name},
    )
<<<<<<< HEAD
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
=======
    db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(product)
    return product


@router.get("/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found.")
    resolve_tenant_distributor_id(current_user, product.distributor_id)
    return product


@router.patch("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
<<<<<<< HEAD
    current_user: User = Depends(require_roles("admin", "distributor")),
=======
    current_user: User = Depends(require_roles("admin", "distributor", "warehouse_manager")),
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found.")
    resolve_tenant_distributor_id(current_user, product.distributor_id)

<<<<<<< HEAD
    prev_expiry = product.expiry_date
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    updates = payload.model_dump(exclude_unset=True)
    if "sku" in updates and updates["sku"]:
        updates["sku"] = updates["sku"].strip().upper()
    for field, val in updates.items():
        setattr(product, field, val)

    log_audit(
        db,
        action="product.update",
        entity_type="product",
        entity_id=product.id,
        distributor_id=product.distributor_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details=updates,
    )
<<<<<<< HEAD
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    if "expiry_date" in updates and product.expiry_date != prev_expiry:
        refresh_inventory_risks(db, distributor_id=product.distributor_id, notify=False)
=======
    db.commit()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
def delete_product(
    product_id: int,
    current_user: User = Depends(require_roles("admin", "distributor")),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found.")
    resolve_tenant_distributor_id(current_user, product.distributor_id)

    product.is_active = False
<<<<<<< HEAD
    invalidate_forecasts(db, distributor_id=product.distributor_id, product_id=product.id)
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    log_audit(
        db,
        action="product.delete",
        entity_type="product",
        entity_id=product.id,
        distributor_id=product.distributor_id,
        user_id=current_user.id,
        user_email=current_user.email,
        details={"sku": product.sku},
    )
    db.commit()
    return {"message": f"Product '{product.sku}' archived."}
