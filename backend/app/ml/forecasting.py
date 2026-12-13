from datetime import date, timedelta
import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sqlalchemy import select
from sqlalchemy.orm import Session
from xgboost import XGBRegressor

from app.database.models import Forecast, Inventory, Product, Sale, Warehouse


def _calendar_features(d: date, idx: int, roll7: float, roll14: float, lag1: float, lag7: float) -> list[float]:
    dow = d.weekday()
    is_weekend = 1.0 if dow >= 5 else 0.0
    sin_w = math.sin(2 * math.pi * dow / 7.0)
    cos_w = math.cos(2 * math.pi * dow / 7.0)
    dom_sin = math.sin(2 * math.pi * d.day / 30.0)
    return [float(idx), is_weekend, sin_w, cos_w, dom_sin, roll7, roll14, lag1, lag7]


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

    inv_stmt = select(Inventory).where(
        Inventory.distributor_id == distributor_id,
        Inventory.product_id == product_id,
    )
    if wh_ids:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id.in_(wh_ids))
    inv_rows = db.scalars(inv_stmt).all()
    current_stock = sum(i.available_quantity for i in inv_rows)

    sales_stmt = select(Sale).where(
        Sale.distributor_id == distributor_id,
        Sale.product_id == product_id,
    )
    if wh_ids:
        sales_stmt = sales_stmt.where(Sale.warehouse_id.in_(wh_ids))
    sales_rows = db.scalars(sales_stmt.order_by(Sale.sales_date.asc())).all()

    today = date.today()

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
        end_d = max(daily_df["ds"].max(), today - timedelta(days=1))
        full_idx = pd.date_range(start=start_d, end=end_d, freq="D")
        series = (
            daily_df.set_index(pd.to_datetime(daily_df["ds"]))["y"]
            .reindex(full_idx, fill_value=0.0)
        )
        history_days_count = len(series)
        non_zero_days = int((series > 0).sum())
        hist_dates = [d.date() for d in series.index[-28:]]
        hist_vals = [float(v) for v in series.values[-28:]]

        if history_days_count < 7 or non_zero_days < 3:
            avg_daily = float(series[series > 0].mean()) if non_zero_days > 0 else 8.0
            is_demo_estimate = True
            model_used = "demo_insufficient_data"
            notes = f"Only {non_zero_days} active sales day(s) available; at least 7 days are recommended for ML forecasting."
            pred_vals = [max(0.0, avg_daily) for _ in range(horizon_days)]
            residual_std = max(2.0, avg_daily * 0.28)
            confidence = 0.58
        else:
            is_demo_estimate = False
            notes = None
            vals = series.values.astype(float)
            dates = [d.date() for d in series.index]

            X_rows: list[list[float]] = []
            y_rows: list[float] = []
            for idx in range(len(vals)):
                w7 = vals[max(0, idx - 7):idx]
                w14 = vals[max(0, idx - 14):idx]
                roll7 = float(np.mean(w7)) if len(w7) > 0 else float(np.mean(vals[: idx + 1]))
                roll14 = float(np.mean(w14)) if len(w14) > 0 else roll7
                lag1 = float(vals[idx - 1]) if idx >= 1 else roll7
                lag7 = float(vals[idx - 7]) if idx >= 7 else roll7
                X_rows.append(_calendar_features(dates[idx], idx, roll7, roll14, lag1, lag7))
                y_rows.append(float(vals[idx]))

            X = np.array(X_rows, dtype=float)
            y = np.array(y_rows, dtype=float)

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
            pred_vals = []
            last_date = dates[-1]
            for step in range(1, horizon_days + 1):
                fd = last_date + timedelta(days=step)
                idx = len(rolling_buf)
                roll7 = float(np.mean(rolling_buf[-7:]))
                roll14 = float(np.mean(rolling_buf[-14:]))
                lag1 = float(rolling_buf[-1])
                lag7 = float(rolling_buf[-7]) if len(rolling_buf) >= 7 else roll7
                feats = np.array([_calendar_features(fd, idx, roll7, roll14, lag1, lag7)], dtype=float)
                yhat = max(0.0, float(model.predict(feats)[0]))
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
        "points": points,
        "drivers": drivers,
        "created_at": forecast_record.created_at if forecast_record else None,
    }
