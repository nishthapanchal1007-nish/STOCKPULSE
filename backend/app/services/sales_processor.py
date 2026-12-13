from datetime import date, datetime
import hashlib
import io
from pathlib import Path
from typing import Any
import uuid

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models import Inventory, InventoryMovement, Product, Sale, SalesUpload, Warehouse
from app.services.audit import log_audit

COLUMN_ALIASES: dict[str, list[str]] = {
    "sku": ["sku", "product_sku", "item_sku", "product_code"],
    "product_name": ["product_name", "product", "item_name", "name"],
    "quantity_sold": ["quantity_sold", "quantity", "qty", "units_sold", "units"],
    "sales_date": ["sales_date", "date", "order_date", "transaction_date"],
    "warehouse": ["warehouse", "warehouse_code", "warehouse_name", "locality", "location"],
    "selling_price": ["selling_price", "price", "unit_price", "rate"],
}


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed: dict[str, str] = {}
    lower_cols = {str(c).strip().lower().replace(" ", "_"): c for c in df.columns}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_cols:
                renamed[lower_cols[alias]] = canonical
                break
    return df.rename(columns=renamed)


def _compute_row_hash(
    distributor_id: int,
    warehouse_id: int,
    product_id: int,
    sales_date: date,
    quantity_sold: int,
    selling_price: float,
) -> str:
    raw = f"{distributor_id}|{warehouse_id}|{product_id}|{sales_date.isoformat()}|{quantity_sold}|{selling_price:.2f}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_date(val: Any) -> date | None:
    if pd.isna(val):
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    try:
        parsed = pd.to_datetime(str(val).strip(), dayfirst=False, errors="raise")
        return parsed.date()
    except Exception:
        try:
            parsed = pd.to_datetime(str(val).strip(), dayfirst=True, errors="raise")
            return parsed.date()
        except Exception:
            return None


def process_sales_file(
    db: Session,
    *,
    distributor_id: int,
    user_id: int,
    user_email: str,
    filename: str,
    content: bytes,
    deduct_inventory: bool = False,
) -> SalesUpload:
    settings = get_settings()
    safe_name = Path(filename).name
    ext = Path(safe_name).suffix.lower()
    if ext not in {".csv", ".xlsx"}:
        raise ValueError("Unsupported file format. Please upload a .csv or .xlsx file.")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")
    if len(content) == 0:
        raise ValueError("Uploaded file is empty.")

    stored_name = f"{distributor_id}_{uuid.uuid4().hex[:12]}_{safe_name}"
    stored_path = settings.upload_path / stored_name
    stored_path.write_bytes(content)

    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content), engine="openpyxl")
    except Exception as exc:
        raise ValueError(f"Failed to parse {ext} file: {exc}") from exc

    df = _normalize_columns(df)
    df = df.dropna(how="all")

    required_cols = {"quantity_sold", "sales_date"}
    missing = [c for c in required_cols if c not in df.columns]
    if missing or ("sku" not in df.columns and "product_name" not in df.columns):
        raise ValueError(
            "Missing required columns. Expected sku (or product_name), quantity_sold, and sales_date."
        )

    warehouses = db.scalars(
        select(Warehouse).where(Warehouse.distributor_id == distributor_id, Warehouse.is_active.is_(True))
    ).all()
    if not warehouses:
        raise ValueError("Distributor has no active warehouses. Create a warehouse before uploading sales.")

    wh_lookup: dict[str, Warehouse] = {}
    for w in warehouses:
        wh_lookup[w.code.lower()] = w
        wh_lookup[w.name.lower()] = w
        wh_lookup[w.locality.lower()] = w
    default_wh = warehouses[0]

    products = db.scalars(
        select(Product).where(Product.distributor_id == distributor_id, Product.is_active.is_(True))
    ).all()
    prod_by_sku = {p.sku.strip().lower(): p for p in products}
    prod_by_name = {p.name.strip().lower(): p for p in products}

    existing_hashes = set(
        db.scalars(select(Sale.row_hash).where(Sale.distributor_id == distributor_id)).all()
    )
    seen_hashes_in_file: set[str] = set()

    upload = SalesUpload(
        distributor_id=distributor_id,
        uploaded_by_user_id=user_id,
        filename=safe_name,
        file_type=ext.lstrip("."),
        stored_path=str(stored_path),
        total_rows=len(df),
        status="completed",
    )
    db.add(upload)
    db.flush()

    errors: list[dict[str, Any]] = []
    valid_rows = 0
    duplicate_rows = 0
    error_rows = 0

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # 1-based + header
        sku_raw = str(row["sku"]).strip() if "sku" in df.columns and not pd.isna(row["sku"]) else ""
        name_raw = str(row["product_name"]).strip() if "product_name" in df.columns and not pd.isna(row["product_name"]) else ""

        product = prod_by_sku.get(sku_raw.lower()) if sku_raw else None
        if product is None and name_raw:
            product = prod_by_name.get(name_raw.lower())
        if product is None:
            error_rows += 1
            errors.append({"row": row_num, "reason": f"Unmatched SKU/product: '{sku_raw or name_raw}'"})
            continue

        wh_raw = str(row["warehouse"]).strip().lower() if "warehouse" in df.columns and not pd.isna(row["warehouse"]) else ""
        warehouse = wh_lookup.get(wh_raw) if wh_raw else default_wh
        if warehouse is None:
            # Partial locality match fallback
            warehouse = next((w for w in warehouses if wh_raw in w.locality.lower() or wh_raw in w.name.lower()), None)
        if warehouse is None:
            error_rows += 1
            errors.append({"row": row_num, "reason": f"Unknown warehouse: '{wh_raw}'"})
            continue

        try:
            qty_float = float(row["quantity_sold"])
            if pd.isna(qty_float) or qty_float <= 0 or int(qty_float) != qty_float:
                raise ValueError
            qty = int(qty_float)
        except Exception:
            error_rows += 1
            errors.append({"row": row_num, "reason": f"Invalid quantity_sold: '{row.get('quantity_sold')}'"})
            continue

        parsed_date = _parse_date(row["sales_date"])
        if parsed_date is None:
            error_rows += 1
            errors.append({"row": row_num, "reason": f"Invalid sales_date: '{row.get('sales_date')}'"})
            continue

        if "selling_price" in df.columns and not pd.isna(row["selling_price"]):
            try:
                price = float(row["selling_price"])
                if price < 0:
                    raise ValueError
            except Exception:
                error_rows += 1
                errors.append({"row": row_num, "reason": f"Invalid selling_price: '{row.get('selling_price')}'"})
                continue
        else:
            price = float(product.unit_price)

        rhash = _compute_row_hash(distributor_id, warehouse.id, product.id, parsed_date, qty, price)
        if rhash in existing_hashes or rhash in seen_hashes_in_file:
            duplicate_rows += 1
            continue
        seen_hashes_in_file.add(rhash)

        sale = Sale(
            distributor_id=distributor_id,
            upload_id=upload.id,
            warehouse_id=warehouse.id,
            product_id=product.id,
            sku=product.sku,
            product_name=product.name,
            quantity_sold=qty,
            selling_price=price,
            total_revenue=round(qty * price, 2),
            sales_date=parsed_date,
            row_hash=rhash,
        )
        db.add(sale)
        valid_rows += 1

        if deduct_inventory:
            inv = db.scalar(
                select(Inventory).where(
                    Inventory.warehouse_id == warehouse.id,
                    Inventory.product_id == product.id,
                )
            )
            if inv and inv.available_quantity >= qty:
                prev = inv.available_quantity
                inv.available_quantity = prev - qty
                db.add(
                    InventoryMovement(
                        distributor_id=distributor_id,
                        inventory_id=inv.id,
                        warehouse_id=warehouse.id,
                        product_id=product.id,
                        movement_type="sale",
                        quantity_delta=-qty,
                        previous_quantity=prev,
                        new_quantity=inv.available_quantity,
                        reference_type="sales_upload",
                        reference_id=str(upload.id),
                        notes=f"Deducted from sales upload {safe_name}",
                        created_by_user_id=user_id,
                    )
                )

    upload.valid_rows = valid_rows
    upload.duplicate_rows = duplicate_rows
    upload.error_rows = error_rows
    upload.errors_json = errors[:100]
    upload.status = "failed" if valid_rows == 0 and error_rows > 0 else ("partial" if error_rows > 0 else "completed")

    log_audit(
        db,
        action="sales.upload",
        entity_type="sales_upload",
        entity_id=upload.id,
        distributor_id=distributor_id,
        user_id=user_id,
        user_email=user_email,
        details={
            "filename": safe_name,
            "total_rows": upload.total_rows,
            "valid_rows": valid_rows,
            "duplicate_rows": duplicate_rows,
            "error_rows": error_rows,
        },
    )
    db.commit()
    db.refresh(upload)
    return upload
