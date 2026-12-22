<<<<<<< HEAD
from collections import defaultdict
from datetime import date, datetime
import hashlib
import io
import math
from pathlib import Path
import re
=======
from datetime import date, datetime
import hashlib
import io
from pathlib import Path
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from typing import Any
import uuid

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models import Inventory, InventoryMovement, Product, Sale, SalesUpload, Warehouse
<<<<<<< HEAD
from app.ml.forecasting import invalidate_forecasts
from app.ml.risk_detector import refresh_inventory_risks
from app.services.audit import create_notification, log_audit
=======
from app.services.audit import log_audit
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

COLUMN_ALIASES: dict[str, list[str]] = {
    "sku": ["sku", "product_sku", "item_sku", "product_code"],
    "product_name": ["product_name", "product", "item_name", "name"],
    "quantity_sold": ["quantity_sold", "quantity", "qty", "units_sold", "units"],
    "sales_date": ["sales_date", "date", "order_date", "transaction_date"],
    "warehouse": ["warehouse", "warehouse_code", "warehouse_name", "locality", "location"],
    "selling_price": ["selling_price", "price", "unit_price", "rate"],
<<<<<<< HEAD
    "transaction_id": ["transaction_id", "invoice_id", "invoice_no", "order_id", "bill_no"],
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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


<<<<<<< HEAD
def _normalize_transaction_id(val: Any) -> str | None:
    if val is None or pd.isna(val):
        return None
    if isinstance(val, bool):
        return str(val).upper()
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        if not math.isfinite(val):
            return None
        if val.is_integer():
            return str(int(val))
        return str(val).strip().upper()
    text = re.sub(r"\s+", " ", str(val).strip())
    if not text or text.lower() in {"nan", "none", "null"}:
        return None
    if re.fullmatch(r"\d+\.0+", text):
        return text.split(".", 1)[0]
    return text.upper()


=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
def _compute_row_hash(
    distributor_id: int,
    warehouse_id: int,
    product_id: int,
    sales_date: date,
    quantity_sold: int,
    selling_price: float,
<<<<<<< HEAD
    transaction_id: str | None = None,
    occurrence: int | None = None,
) -> str:
    base = f"{distributor_id}|{warehouse_id}|{product_id}|{sales_date.isoformat()}|{quantity_sold}|{selling_price:.2f}"
    if transaction_id:
        base = f"{base}|{transaction_id}"
    elif occurrence is not None and occurrence > 1:
        base = f"{base}|occ:{occurrence}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def _find_completed_duplicate_upload(
    db: Session,
    *,
    distributor_id: int,
    total_rows: int,
    file_sha256: str,
    restrict_warehouse_id: int | None,
    has_warehouse_col: bool,
) -> SalesUpload | None:
    if total_rows <= 0:
        return None
    prior_uploads = db.scalars(
        select(SalesUpload)
        .where(
            SalesUpload.distributor_id == distributor_id,
            SalesUpload.status == "completed",
            SalesUpload.error_rows == 0,
            SalesUpload.valid_rows > 0,
            SalesUpload.total_rows == total_rows,
        )
        .order_by(SalesUpload.created_at.desc(), SalesUpload.id.desc())
        .limit(100)
    ).all()
    for prev in prior_uploads:
        prev_path = Path(prev.stored_path)
        if not prev_path.is_file():
            continue
        if hashlib.sha256(prev_path.read_bytes()).hexdigest() != file_sha256:
            continue
        if restrict_warehouse_id is not None and not has_warehouse_col:
            same_wh = db.scalar(
                select(Sale.id)
                .where(Sale.upload_id == prev.id, Sale.warehouse_id == restrict_warehouse_id)
                .limit(1)
            )
            if same_wh is None:
                continue
        return prev
    return None


def _normalize_warehouse_key(val: str) -> str:
    return re.sub(r"\s+", " ", val.strip()).lower()


def _resolve_row_warehouse(
    wh_raw: str,
    *,
    active_warehouses: list[Warehouse],
    inactive_warehouses: list[Warehouse],
) -> tuple[Warehouse | None, str | None]:
    wh_key = _normalize_warehouse_key(wh_raw)
    if not wh_key:
        return None, "Missing warehouse value."

    code_matches = [w for w in active_warehouses if _normalize_warehouse_key(w.code) == wh_key]
    if len(code_matches) == 1:
        return code_matches[0], None
    if len(code_matches) > 1:
        return None, f"Ambiguous warehouse '{wh_raw}': matches multiple active warehouse codes."

    name_or_loc_matches = [
        w
        for w in active_warehouses
        if _normalize_warehouse_key(w.name) == wh_key or _normalize_warehouse_key(w.locality) == wh_key
    ]
    if len(name_or_loc_matches) == 1:
        return name_or_loc_matches[0], None
    if len(name_or_loc_matches) > 1:
        return (
            None,
            f"Ambiguous warehouse '{wh_raw}': matches multiple active warehouses. Specify exact warehouse code.",
        )

    inactive_match = next(
        (
            w
            for w in inactive_warehouses
            if _normalize_warehouse_key(w.code) == wh_key
            or _normalize_warehouse_key(w.name) == wh_key
            or _normalize_warehouse_key(w.locality) == wh_key
        ),
        None,
    )
    if inactive_match is not None:
        return None, f"Warehouse '{wh_raw}' is inactive."

    return None, f"Unknown warehouse: '{wh_raw}'"
=======
) -> str:
    raw = f"{distributor_id}|{warehouse_id}|{product_id}|{sales_date.isoformat()}|{quantity_sold}|{selling_price:.2f}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


def _parse_date(val: Any) -> date | None:
    if pd.isna(val):
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
<<<<<<< HEAD
    text = str(val).strip()
    if not text:
        return None
    # Unambiguous ISO YYYY-MM-DD (with optional time)
    if re.match(r"^\d{4}-\d{2}-\d{2}", text):
        try:
            return pd.to_datetime(text, format="ISO8601", errors="raise").date()
        except Exception:
            pass
    # Prefer Indian DD/MM/YYYY before MM/DD/YYYY
    for dayfirst in (True, False):
        try:
            return pd.to_datetime(text, dayfirst=dayfirst, errors="raise").date()
        except Exception:
            continue
    return None
=======
    try:
        parsed = pd.to_datetime(str(val).strip(), dayfirst=False, errors="raise")
        return parsed.date()
    except Exception:
        try:
            parsed = pd.to_datetime(str(val).strip(), dayfirst=True, errors="raise")
            return parsed.date()
        except Exception:
            return None
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


def process_sales_file(
    db: Session,
    *,
    distributor_id: int,
    user_id: int,
    user_email: str,
    filename: str,
    content: bytes,
    deduct_inventory: bool = False,
<<<<<<< HEAD
    restrict_warehouse_id: int | None = None,
    default_warehouse_id: int | None = None,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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

<<<<<<< HEAD
=======
    stored_name = f"{distributor_id}_{uuid.uuid4().hex[:12]}_{safe_name}"
    stored_path = settings.upload_path / stored_name
    stored_path.write_bytes(content)

>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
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

<<<<<<< HEAD
    all_warehouses = db.scalars(
        select(Warehouse).where(Warehouse.distributor_id == distributor_id)
    ).all()
    warehouses = [w for w in all_warehouses if w.is_active]
    inactive_warehouses = [w for w in all_warehouses if not w.is_active]
    if not warehouses:
        raise ValueError("Distributor has no active warehouses. Create a warehouse before uploading sales.")

    active_by_id = {w.id: w for w in warehouses}
    inactive_by_id = {w.id: w for w in inactive_warehouses}
    for target_wh_id, label in (
        (restrict_warehouse_id, "Assigned warehouse"),
        (default_warehouse_id, "Requested warehouse"),
    ):
        if target_wh_id is not None and target_wh_id not in active_by_id:
            if target_wh_id in inactive_by_id:
                raise ValueError(f"{label} is inactive.")
            raise ValueError(f"{label} was not found for this distributor.")

    fallback_wh: Warehouse | None = None
    if restrict_warehouse_id is not None:
        fallback_wh = active_by_id[restrict_warehouse_id]
    elif default_warehouse_id is not None:
        fallback_wh = active_by_id[default_warehouse_id]
    elif len(warehouses) == 1:
        fallback_wh = warehouses[0]

    has_warehouse_col = "warehouse" in df.columns
    if not has_warehouse_col and fallback_wh is None:
        raise ValueError(
            "Warehouse column or warehouse_id is required when distributor has multiple active warehouses."
        )

    dedup_scope_wh_id = default_warehouse_id if default_warehouse_id is not None else restrict_warehouse_id
    file_sha256 = hashlib.sha256(content).hexdigest()
    dup_upload = _find_completed_duplicate_upload(
        db,
        distributor_id=distributor_id,
        total_rows=len(df),
        file_sha256=file_sha256,
        restrict_warehouse_id=dedup_scope_wh_id,
        has_warehouse_col=has_warehouse_col,
    )
    if dup_upload is not None:
        upload = SalesUpload(
            distributor_id=distributor_id,
            uploaded_by_user_id=user_id,
            filename=safe_name,
            file_type=ext.lstrip("."),
            stored_path=dup_upload.stored_path,
            total_rows=len(df),
            valid_rows=0,
            duplicate_rows=len(df),
            error_rows=0,
            status="completed",
            errors_json=[],
        )
        db.add(upload)
        db.flush()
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
                "valid_rows": 0,
                "duplicate_rows": len(df),
                "error_rows": 0,
                "duplicate_file": True,
                "matched_upload_id": dup_upload.id,
            },
        )
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(upload)
        return upload

    # Persist file only after structural validation and file-dedup check pass
    stored_name = f"{distributor_id}_{uuid.uuid4().hex[:12]}_{safe_name}"
    stored_path = settings.upload_path / stored_name
    stored_path.write_bytes(content)

    try:
        products = db.scalars(
            select(Product).where(Product.distributor_id == distributor_id, Product.is_active.is_(True))
        ).all()
        prod_by_sku = {p.sku.strip().lower(): p for p in products}
        prod_by_name = {p.name.strip().lower(): p for p in products}

        parsed_dates = [d for d in (_parse_date(v) for v in df["sales_date"].tolist()) if d is not None]
        if parsed_dates:
            min_d, max_d = min(parsed_dates), max(parsed_dates)
            existing_hashes = set(
                db.scalars(
                    select(Sale.row_hash).where(
                        Sale.distributor_id == distributor_id,
                        Sale.sales_date >= min_d,
                        Sale.sales_date <= max_d,
                    )
                ).all()
            )
        else:
            existing_hashes = set()
        seen_hashes_in_file: set[str] = set()
        tuple_occurrences: defaultdict[tuple[int, int, date, int, str], int] = defaultdict(int)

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
        affected_pairs: set[tuple[int, int]] = set()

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

            wh_raw = str(row["warehouse"]).strip() if has_warehouse_col and not pd.isna(row["warehouse"]) else ""
            if wh_raw:
                warehouse, wh_err = _resolve_row_warehouse(
                    wh_raw,
                    active_warehouses=warehouses,
                    inactive_warehouses=inactive_warehouses,
                )
                if warehouse is None:
                    error_rows += 1
                    errors.append({"row": row_num, "reason": wh_err or f"Unknown warehouse: '{wh_raw}'"})
                    continue
            elif fallback_wh is not None:
                warehouse = fallback_wh
            else:
                error_rows += 1
                errors.append(
                    {
                        "row": row_num,
                        "reason": "Warehouse is required when distributor has multiple active warehouses.",
                    }
                )
                continue

            if restrict_warehouse_id is not None and warehouse.id != restrict_warehouse_id:
                error_rows += 1
                errors.append({"row": row_num, "reason": f"Warehouse '{warehouse.name}' is outside your assigned scope."})
                continue
            if default_warehouse_id is not None and warehouse.id != default_warehouse_id:
                error_rows += 1
                errors.append(
                    {
                        "row": row_num,
                        "reason": f"Warehouse '{warehouse.name}' does not match selected warehouse_id ({default_warehouse_id}).",
                    }
                )
                continue

            try:
                qty_float = float(row["quantity_sold"])
                if pd.isna(qty_float) or not math.isfinite(qty_float) or qty_float <= 0 or int(qty_float) != qty_float:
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
                    if not math.isfinite(price) or price < 0:
                        raise ValueError
                except Exception:
                    error_rows += 1
                    errors.append({"row": row_num, "reason": f"Invalid selling_price: '{row.get('selling_price')}'"})
                    continue
            else:
                price = float(product.unit_price)

            txn_id = (
                _normalize_transaction_id(row["transaction_id"])
                if "transaction_id" in df.columns
                else None
            )
            occurrence: int | None = None
            if txn_id is None:
                occ_key = (warehouse.id, product.id, parsed_date, qty, f"{price:.2f}")
                tuple_occurrences[occ_key] += 1
                occurrence = tuple_occurrences[occ_key]
            rhash = _compute_row_hash(
                distributor_id,
                warehouse.id,
                product.id,
                parsed_date,
                qty,
                price,
                transaction_id=txn_id,
                occurrence=occurrence,
            )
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
            affected_pairs.add((warehouse.id, product.id))

            if deduct_inventory:
                inv = db.scalar(
                    select(Inventory).where(
                        Inventory.warehouse_id == warehouse.id,
                        Inventory.product_id == product.id,
                    )
                )
                unreserved = (inv.available_quantity - inv.reserved_quantity) if inv else 0
                if inv and unreserved >= qty:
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
                else:
                    errors.append(
                        {
                            "row": row_num,
                            "reason": f"Inventory deduction skipped for {product.sku}: insufficient unreserved stock ({unreserved} available).",
                        }
                    )

        upload.valid_rows = valid_rows
        upload.duplicate_rows = duplicate_rows
        upload.error_rows = error_rows
        upload.errors_json = errors[:100]
        upload.status = "failed" if valid_rows == 0 and error_rows > 0 else ("partial" if error_rows > 0 else "completed")

        if valid_rows > 0:
            create_notification(
                db,
                distributor_id=distributor_id,
                category="sales_upload",
                title=f"Sales upload processed: {valid_rows} rows",
                message=f"{safe_name} ingested ({duplicate_rows} duplicates skipped, {error_rows} row errors).",
                severity="info",
                related_entity_type="sales_upload",
                related_entity_id=upload.id,
            )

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
        if affected_pairs:
            invalidate_forecasts(db, distributor_id=distributor_id, affected_pairs=affected_pairs)
        db.commit()
    except Exception:
        db.rollback()
        stored_path.unlink(missing_ok=True)
        raise

    if valid_rows > 0:
        refresh_inventory_risks(db, distributor_id=distributor_id)
=======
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
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    db.refresh(upload)
    return upload
