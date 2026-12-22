<<<<<<< HEAD
from datetime import date, datetime, timedelta, timezone
=======
from datetime import date, timedelta
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
<<<<<<< HEAD
from sqlalchemy import delete, func, or_, select
=======
from sqlalchemy import select
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
from sqlalchemy.orm import Session
from xgboost import XGBRegressor

from app.database.models import Forecast, Inventory, Product, Sale, Warehouse


<<<<<<< HEAD
def _calendar_features(
    d: date,
    roll3: float,
    roll7: float,
    roll14: float,
    lag1: float,
    lag7: float,
) -> list[float]:
=======
def _calendar_features(d: date, idx: int, roll7: float, roll14: float, lag1: float, lag7: float) -> list[float]:
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    dow = d.weekday()
    is_weekend = 1.0 if dow >= 5 else 0.0
    sin_w = math.sin(2 * math.pi * dow / 7.0)
    cos_w = math.cos(2 * math.pi * dow / 7.0)
    dom_sin = math.sin(2 * math.pi * d.day / 30.0)
<<<<<<< HEAD
    dom_cos = math.cos(2 * math.pi * d.day / 30.0)
    return [is_weekend, sin_w, cos_w, dom_sin, dom_cos, roll3, roll7, roll14, lag1, lag7]


def _build_regressor(history_days_count: int):
    if history_days_count >= 21:
        return "xgboost", XGBRegressor(
            n_estimators=45,
            max_depth=2,
            min_child_weight=3,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_alpha=1.0,
            reg_lambda=5.0,
            random_state=42,
            objective="reg:squarederror",
        )
    return "ridge_baseline", Ridge(alpha=2.0)


def _compute_eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    errors = np.abs(y_true - y_pred)
    mae = float(np.mean(errors))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    total_actual = float(np.sum(y_true))
    wape = float(np.sum(errors) / total_actual) if total_actual > 0 else 0.0
    pos_mask = y_true > 0
    mape = float(np.mean(errors[pos_mask] / y_true[pos_mask]) * 100.0) if np.any(pos_mask) else None
    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2) if mape is not None else None,
        "wape": round(wape, 3),
        "validation_days": int(len(y_true)),
    }
=======
    return [float(idx), is_weekend, sin_w, cos_w, dom_sin, roll7, roll14, lag1, lag7]
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477


def generate_demand_forecast(
    db: Session,
    *,
    distributor_id: int,
    product_id: int,
    warehouse_id: int | None = None,
    locality: str | None = None,
    horizon_days: int = 14,
    persist: bool = True,
) -> dict[str, Any]:
    product = db.scalar(
        select(Product).where(Product.id == product_id, Product.distributor_id == distributor_id)
    )
    if product is None:
        raise ValueError("Product not found for this distributor.")

    target_warehouses = db.scalars(
<<<<<<< HEAD
        select(Warehouse)
        .where(Warehouse.distributor_id == distributor_id, Warehouse.is_active.is_(True))
        .order_by(Warehouse.id.asc())
    ).all()
    if not target_warehouses:
        raise ValueError("Distributor has no active warehouses.")

    loc_norm = locality.strip() if locality else ""
    has_explicit_locality = bool(loc_norm and loc_norm.lower() != "all")

    if warehouse_id is not None:
        target_warehouses = [w for w in target_warehouses if w.id == warehouse_id]
        if not target_warehouses:
            raise ValueError("Warehouse not found for this distributor.")
        if has_explicit_locality and target_warehouses[0].locality.strip().lower() != loc_norm.lower():
            raise ValueError(f"Warehouse #{warehouse_id} does not match locality '{loc_norm}'.")
        resolved_locality = target_warehouses[0].locality
    elif has_explicit_locality:
        matched = [w for w in target_warehouses if w.locality.strip().lower() == loc_norm.lower()]
        if not matched:
            raise ValueError(f"No active warehouse found for locality '{loc_norm}'.")
        target_warehouses = matched
        resolved_locality = matched[0].locality
    else:
        distinct_localities = {
            w.locality.strip().lower()
            for w in target_warehouses
            if w.locality and w.locality.strip()
        }
        resolved_locality = target_warehouses[0].locality if len(distinct_localities) == 1 else "All Localities"

    wh_ids = [w.id for w in target_warehouses]
=======
        select(Warehouse).where(Warehouse.distributor_id == distributor_id, Warehouse.is_active.is_(True))
    ).all()
    if warehouse_id is not None:
        target_warehouses = [w for w in target_warehouses if w.id == warehouse_id]
    elif locality:
        matched = [w for w in target_warehouses if w.locality.lower() == locality.lower()]
        if matched:
            target_warehouses = matched

    wh_ids = [w.id for w in target_warehouses]
    resolved_locality = locality or (target_warehouses[0].locality if target_warehouses else "Ahmedabad")
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    inv_stmt = select(Inventory).where(
        Inventory.distributor_id == distributor_id,
        Inventory.product_id == product_id,
<<<<<<< HEAD
        Inventory.warehouse_id.in_(wh_ids),
    )
=======
    )
    if wh_ids:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id.in_(wh_ids))
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    inv_rows = db.scalars(inv_stmt).all()
    current_stock = sum(i.available_quantity for i in inv_rows)

    sales_stmt = select(Sale).where(
        Sale.distributor_id == distributor_id,
        Sale.product_id == product_id,
<<<<<<< HEAD
        Sale.warehouse_id.in_(wh_ids),
    )
    sales_rows = db.scalars(sales_stmt.order_by(Sale.sales_date.asc())).all()

    today = date.today()
    eval_metrics: dict[str, Any] | None = None
=======
    )
    if wh_ids:
        sales_stmt = sales_stmt.where(Sale.warehouse_id.in_(wh_ids))
    sales_rows = db.scalars(sales_stmt.order_by(Sale.sales_date.asc())).all()

    today = date.today()
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

    if not sales_rows:
        # Honest fallback when zero historical sales exist
        avg_daily = max(4.0, round(current_stock / 20.0, 1)) if current_stock > 0 else 12.0
        history_days_count = 0
        is_demo_estimate = True
        model_used = "demo_insufficient_data"
        notes = "Insufficient historical sales data (< 7 days). Displaying baseline estimate until sales records are uploaded."
        hist_dates = [today - timedelta(days=14 - i) for i in range(14)]
        hist_vals = [0.0 for _ in hist_dates]
        pred_vals = [avg_daily for _ in range(horizon_days)]
        residual_std = max(2.0, avg_daily * 0.25)
        confidence = 0.52
    else:
        raw_df = pd.DataFrame(
            [{"ds": s.sales_date, "y": float(s.quantity_sold)} for s in sales_rows]
        )
        daily_df = raw_df.groupby("ds", as_index=False)["y"].sum().sort_values("ds")
        start_d = daily_df["ds"].min()
<<<<<<< HEAD
        end_d = daily_df["ds"].max()
=======
        end_d = max(daily_df["ds"].max(), today - timedelta(days=1))
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        full_idx = pd.date_range(start=start_d, end=end_d, freq="D")
        series = (
            daily_df.set_index(pd.to_datetime(daily_df["ds"]))["y"]
            .reindex(full_idx, fill_value=0.0)
        )
        history_days_count = len(series)
        non_zero_days = int((series > 0).sum())
        hist_dates = [d.date() for d in series.index[-28:]]
        hist_vals = [float(v) for v in series.values[-28:]]

<<<<<<< HEAD
        stale_days = (today - end_d).days
        note_parts: list[str] = []
        if stale_days > 2:
            note_parts.append(f"Latest recorded sale is {end_d.isoformat()} ({stale_days}d ago); forecast starts from last recorded sales day.")

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        if history_days_count < 7 or non_zero_days < 3:
            avg_daily = float(series[series > 0].mean()) if non_zero_days > 0 else 8.0
            is_demo_estimate = True
            model_used = "demo_insufficient_data"
<<<<<<< HEAD
            note_parts.append(f"Only {non_zero_days} active sales day(s) available; at least 7 days are recommended for ML forecasting.")
            notes = " ".join(note_parts) if note_parts else None
=======
            notes = f"Only {non_zero_days} active sales day(s) available; at least 7 days are recommended for ML forecasting."
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
            pred_vals = [max(0.0, avg_daily) for _ in range(horizon_days)]
            residual_std = max(2.0, avg_daily * 0.28)
            confidence = 0.58
        else:
            is_demo_estimate = False
<<<<<<< HEAD
            notes = " ".join(note_parts) if note_parts else None
=======
            notes = None
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
            vals = series.values.astype(float)
            dates = [d.date() for d in series.index]

            X_rows: list[list[float]] = []
            y_rows: list[float] = []
<<<<<<< HEAD
            # Start at idx=1 using strictly past values vals[:idx] to avoid target leakage
            for idx in range(1, len(vals)):
                w3 = vals[max(0, idx - 3):idx]
                w7 = vals[max(0, idx - 7):idx]
                w14 = vals[max(0, idx - 14):idx]
                roll3 = float(np.mean(w3))
                roll7 = float(np.mean(w7))
                roll14 = float(np.mean(w14))
                lag1 = float(vals[idx - 1])
                lag7 = float(vals[idx - 7]) if idx >= 7 else roll7
                X_rows.append(_calendar_features(dates[idx], roll3, roll7, roll14, lag1, lag7))
=======
            for idx in range(len(vals)):
                w7 = vals[max(0, idx - 7):idx]
                w14 = vals[max(0, idx - 14):idx]
                roll7 = float(np.mean(w7)) if len(w7) > 0 else float(np.mean(vals[: idx + 1]))
                roll14 = float(np.mean(w14)) if len(w14) > 0 else roll7
                lag1 = float(vals[idx - 1]) if idx >= 1 else roll7
                lag7 = float(vals[idx - 7]) if idx >= 7 else roll7
                X_rows.append(_calendar_features(dates[idx], idx, roll7, roll14, lag1, lag7))
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                y_rows.append(float(vals[idx]))

            X = np.array(X_rows, dtype=float)
            y = np.array(y_rows, dtype=float)

<<<<<<< HEAD
            # Out-of-sample walk-forward holdout validation on recent window
            val_len = min(7, max(3, len(X) // 5))
            if len(X) > val_len + 5:
                train_X, train_y = X[:-val_len], y[:-val_len]
                val_y = y[-val_len:]
                model_used, eval_model = _build_regressor(history_days_count)
                eval_model.fit(train_X, train_y)

                # Iterative multi-step prediction over validation window (no future peeking)
                val_buf = list(vals[: len(vals) - val_len])
                val_preds_list: list[float] = []
                val_start_idx = len(vals) - val_len
                for step in range(val_len):
                    d_val = dates[val_start_idx + step]
                    r3 = float(np.mean(val_buf[-3:]))
                    r7 = float(np.mean(val_buf[-7:]))
                    r14 = float(np.mean(val_buf[-14:]))
                    l1 = float(val_buf[-1])
                    l7 = float(val_buf[-7]) if len(val_buf) >= 7 else r7
                    v_feats = np.array([_calendar_features(d_val, r3, r7, r14, l1, l7)], dtype=float)
                    v_hat = max(0.0, float(eval_model.predict(v_feats)[0]))
                    val_preds_list.append(v_hat)
                    val_buf.append(v_hat)

                val_preds = np.array(val_preds_list, dtype=float)
                eval_metrics = _compute_eval_metrics(val_y, val_preds)
                residual_std = max(1.5, float(eval_metrics["rmse"]))
                wape = float(eval_metrics["wape"])
                confidence = round(max(0.40, min(0.93, 1.0 - wape * 0.75 - horizon_days * 0.002)), 2)
            else:
                model_used, _ = _build_regressor(history_days_count)
                residual_std = max(2.0, float(np.std(y)) * 0.5)
                confidence = 0.62

            # Fit final model on all historical observations
            model_used, model = _build_regressor(history_days_count)
            model.fit(X, y)

            rolling_buf = list(vals)
            recent_anchor = float(np.mean(vals[-7:]))
=======
            if history_days_count >= 21:
                model_used = "xgboost"
                model = XGBRegressor(
                    n_estimators=90,
                    max_depth=3,
                    learning_rate=0.08,
                    subsample=0.9,
                    colsample_bytree=0.9,
                    random_state=42,
                    objective="reg:squarederror",
                )
                model.fit(X, y)
                preds_in = model.predict(X)
            else:
                model_used = "ridge_baseline"
                model = Ridge(alpha=1.5)
                model.fit(X, y)
                preds_in = model.predict(X)

            residuals = y - preds_in
            residual_std = max(2.0, float(np.std(residuals)))
            mae = float(np.mean(np.abs(residuals)))
            mean_y = max(1.0, float(np.mean(y)))
            confidence = round(max(0.62, min(0.95, 1.0 - (mae / (mean_y * 2.5)) - horizon_days * 0.002)), 2)

            rolling_buf = list(vals)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
            pred_vals = []
            last_date = dates[-1]
            for step in range(1, horizon_days + 1):
                fd = last_date + timedelta(days=step)
<<<<<<< HEAD
                roll3 = float(np.mean(rolling_buf[-3:]))
=======
                idx = len(rolling_buf)
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                roll7 = float(np.mean(rolling_buf[-7:]))
                roll14 = float(np.mean(rolling_buf[-14:]))
                lag1 = float(rolling_buf[-1])
                lag7 = float(rolling_buf[-7]) if len(rolling_buf) >= 7 else roll7
<<<<<<< HEAD
                feats = np.array([_calendar_features(fd, roll3, roll7, roll14, lag1, lag7)], dtype=float)
                yhat = max(0.0, float(model.predict(feats)[0]))
                # Damp recursive drift on shorter histories
                if history_days_count < 45:
                    yhat = 0.75 * yhat + 0.25 * recent_anchor
=======
                feats = np.array([_calendar_features(fd, idx, roll7, roll14, lag1, lag7)], dtype=float)
                yhat = max(0.0, float(model.predict(feats)[0]))
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                pred_vals.append(yhat)
                rolling_buf.append(yhat)

    # Build time-series payload matching frontend ForecastPoint shape
    points: list[dict[str, Any]] = []
    hist_len = len(hist_dates)
    for i, (d, v) in enumerate(zip(hist_dates, hist_vals)):
        day_offset = i - hist_len
        points.append(
            {
                "day": day_offset,
                "label": d.strftime("%d %b"),
                "historical": int(round(v)),
            }
        )

    if points:
        last_hist = points[-1]["historical"]
        points[-1]["predicted"] = last_hist
        points[-1]["lower"] = last_hist
        points[-1]["upper"] = last_hist

    pred_start = (hist_dates[-1] + timedelta(days=1)) if hist_dates else today
    cumulative = 0
    stockout_date: str | None = None
    total_predicted = 0

    for step, pv in enumerate(pred_vals):
        d = pred_start + timedelta(days=step)
        pred_int = max(0, int(round(pv)))
        band = max(2, int(round(residual_std * (1.0 + step / max(horizon_days, 1) * 0.8))))
        total_predicted += pred_int
        cumulative += pred_int
        label = d.strftime("%d %b")
        if stockout_date is None and cumulative > current_stock:
            stockout_date = label
        points.append(
            {
                "day": step,
                "label": label,
                "predicted": pred_int,
                "lower": max(0, pred_int - band),
                "upper": pred_int + band,
            }
        )

    recent_7_avg = float(np.mean(hist_vals[-7:])) if hist_vals else 1.0
    pred_avg = total_predicted / max(horizon_days, 1)
    if recent_7_avg > 0:
        trend_pct = round(((pred_avg - recent_7_avg) / recent_7_avg) * 100.0, 1)
    else:
        trend_pct = 0.0

    expected_shortage = max(0, total_predicted - current_stock)
    expected_excess = max(0, current_stock - int(round(total_predicted * 1.25)))
    safety_target = int(round(total_predicted * 1.15))
    recommended_reorder_qty = max(0, safety_target - current_stock)

    drivers = [
        {
            "label": "Historical velocity",
            "detail": f"{round(recent_7_avg, 1)} u/day recent 7d average ({history_days_count}d series)",
            "impact": "up" if trend_pct > 4 else ("down" if trend_pct < -4 else "neutral"),
        },
        {
            "label": "Weekly seasonality",
            "detail": "Weekend & intra-week demand rhythm modeled",
            "impact": "up" if trend_pct > 0 else "neutral",
        },
        {
            "label": "Stock coverage",
            "detail": f"{current_stock} u on hand · {'shortfall projected' if expected_shortage > 0 else 'covered in window'}",
            "impact": "down" if expected_shortage > 0 else "neutral",
        },
        {
            "label": "Model engine",
            "detail": "XGBoost Regressor" if model_used == "xgboost" else ("Ridge Regression baseline" if model_used == "ridge_baseline" else "Demo baseline (low history)"),
            "impact": "neutral",
        },
    ]

    forecast_record: Forecast | None = None
    if persist:
        forecast_record = Forecast(
            distributor_id=distributor_id,
            warehouse_id=target_warehouses[0].id if len(target_warehouses) == 1 else None,
            product_id=product.id,
            locality=resolved_locality,
            horizon_days=horizon_days,
            model_used=model_used,
            is_demo_estimate=is_demo_estimate,
            history_days_count=history_days_count,
            predicted_demand=total_predicted,
            current_stock=current_stock,
            expected_shortage=expected_shortage,
            expected_excess=expected_excess,
            recommended_reorder_qty=recommended_reorder_qty,
            confidence_score=confidence,
            trend_pct=trend_pct,
            stockout_date=stockout_date,
            series_json=points,
            drivers_json=drivers,
            notes=notes,
        )
        db.add(forecast_record)
        db.commit()
        db.refresh(forecast_record)

    return {
        "id": forecast_record.id if forecast_record else None,
        "source": "illustrative" if is_demo_estimate else "live",
        "model_used": model_used,
        "is_demo_estimate": is_demo_estimate,
        "history_days_count": history_days_count,
        "locality": resolved_locality,
        "product_id": product.id,
        "product_name": product.name,
        "sku": product.sku,
        "horizon_days": horizon_days,
        "predicted_demand": total_predicted,
        "current_stock": current_stock,
        "expected_shortage": expected_shortage,
        "expected_excess": expected_excess,
        "recommended_reorder_qty": recommended_reorder_qty,
        "confidence_score": confidence,
        "trend_pct": trend_pct,
        "stockout_date": stockout_date,
        "notes": notes,
<<<<<<< HEAD
        "eval_metrics": eval_metrics,
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
        "points": points,
        "drivers": drivers,
        "created_at": forecast_record.created_at if forecast_record else None,
    }
<<<<<<< HEAD


def invalidate_forecasts(
    db: Session,
    *,
    distributor_id: int,
    affected_pairs: set[tuple[int, int]] | None = None,
    product_id: int | None = None,
    warehouse_id: int | None = None,
) -> None:
    """Invalidate cached persisted forecasts whose underlying sales, stock, or entities changed."""
    if product_id is not None:
        db.execute(
            delete(Forecast).where(
                Forecast.distributor_id == distributor_id,
                Forecast.product_id == product_id,
            )
        )
    if warehouse_id is not None:
        db.execute(
            delete(Forecast).where(
                Forecast.distributor_id == distributor_id,
                or_(Forecast.warehouse_id == warehouse_id, Forecast.warehouse_id.is_(None)),
            )
        )
    if affected_pairs:
        for wh_id, prod_id in affected_pairs:
            db.execute(
                delete(Forecast).where(
                    Forecast.distributor_id == distributor_id,
                    Forecast.product_id == prod_id,
                    or_(Forecast.warehouse_id == wh_id, Forecast.warehouse_id.is_(None)),
                )
            )


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_forecast_fresh(
    db: Session,
    forecast: Forecast,
    *,
    warehouse_ids: list[int],
) -> bool:
    """Verify a cached Forecast still matches current stock and post-dates latest sales/inventory updates."""
    if not warehouse_ids:
        return False

    live_stock = int(
        db.scalar(
            select(func.coalesce(func.sum(Inventory.available_quantity), 0)).where(
                Inventory.distributor_id == forecast.distributor_id,
                Inventory.product_id == forecast.product_id,
                Inventory.warehouse_id.in_(warehouse_ids),
            )
        )
        or 0
    )
    if live_stock != forecast.current_stock:
        return False

    fc_created = _to_utc(forecast.created_at)
    latest_sale_at = db.scalar(
        select(func.max(Sale.created_at)).where(
            Sale.distributor_id == forecast.distributor_id,
            Sale.product_id == forecast.product_id,
            Sale.warehouse_id.in_(warehouse_ids),
        )
    )
    if latest_sale_at is not None and _to_utc(latest_sale_at) > fc_created:
        return False

    latest_inv_at = db.scalar(
        select(func.max(Inventory.last_updated)).where(
            Inventory.distributor_id == forecast.distributor_id,
            Inventory.product_id == forecast.product_id,
            Inventory.warehouse_id.in_(warehouse_ids),
        )
    )
    if latest_inv_at is not None and _to_utc(latest_inv_at) > fc_created:
        return False

    return True
=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
