"""
Dubai Bus Route - ML Forecasting Pipeline
Trains baseline (naive, Ridge) and XGBoost models with time-based validation.
Produces predictions, metrics, feature importance.
"""

import pandas as pd
import numpy as np
import json
import joblib
from pathlib import Path
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_DIR = PROJECT_ROOT / "artifacts" / "models"
METRIC_DIR = PROJECT_ROOT / "artifacts" / "metrics"

FEATURE_COLS = [
    "day_of_week", "month", "quarter", "is_weekend", "is_friday",
    "is_peak_season", "time_index",
    "lag_1", "lag_7", "lag_14",
    "rolling_7_mean", "rolling_7_std", "rolling_14_mean",
    "Congestion_Level", "Avg_Speed_kmph", "high_congestion_flag",
    "congestion_delta_vs_h1", "speed_drop_vs_baseline",
    "route_type_code", "route_id_code", "stop_count", "Route_Length_km",
    "pct_stops_cbd", "pct_stops_tourism", "pct_stops_residential",
    "pct_stops_industrial", "pct_stops_core",
    "network_total_demand_lag_1", "network_total_demand_roll_7",
    "route_demand_share_lag_1", "route_demand_share_lag_7",
    "route_demand_share_roll_7",
    "is_public_holiday", "holiday_type", "days_to_holiday", "days_after_holiday",
    "is_major_event_day", "event_category_code", "event_intensity",
    "is_shock_regime", "post_q3_2025", "congestion_regime_band",
]
TARGET = "Total_Pax"


def mape(y_true, y_pred):
    mask = y_true != 0
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100


def evaluate(y_true, y_pred, label=""):
    m = {
        "mae": round(mean_absolute_error(y_true, y_pred), 2),
        "rmse": round(np.sqrt(mean_squared_error(y_true, y_pred)), 2),
        "mape": round(mape(y_true, y_pred), 2),
    }
    print(f"  [{label}]  MAE={m['mae']}  RMSE={m['rmse']}  MAPE={m['mape']}%")
    return m


def run_pipeline():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    METRIC_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/6] Loading processed data ...")
    df = pd.read_csv(PROCESSED_DIR / "route_day_features.csv", parse_dates=["Date"])
    df = df.dropna(subset=FEATURE_COLS + [TARGET])

    train = df[df["period"] == "train"]
    val = df[df["period"] == "val"]
    shock = df[df["period"] == "shock"]
    oot = df[df["period"] == "oot"]

    X_train, y_train = train[FEATURE_COLS], train[TARGET]
    X_val, y_val = val[FEATURE_COLS], val[TARGET]
    X_shock, y_shock = shock[FEATURE_COLS], shock[TARGET]
    X_oot, y_oot = oot[FEATURE_COLS], oot[TARGET]

    all_metrics = {}

    # ── Naive baseline (lag-7) ────────────────────────────────────────────────
    print("\n[2/6] Naive lag-7 baseline ...")
    for name, X_e, y_e in [("val", X_val, y_val), ("shock", X_shock, y_shock), ("oot", X_oot, y_oot)]:
        pred = X_e["lag_7"].values
        all_metrics[f"naive_{name}"] = evaluate(y_e.values, pred, f"Naive-{name}")

    # ── Ridge baseline ────────────────────────────────────────────────────────
    print("\n[3/6] Ridge regression baseline ...")
    ridge = Ridge(alpha=1.0)
    ridge.fit(X_train, y_train)
    for name, X_e, y_e in [("val", X_val, y_val), ("shock", X_shock, y_shock), ("oot", X_oot, y_oot)]:
        pred = ridge.predict(X_e)
        all_metrics[f"ridge_{name}"] = evaluate(y_e.values, pred, f"Ridge-{name}")
    joblib.dump(ridge, MODEL_DIR / "ridge_model.joblib")

    # ── XGBoost (base — trained on pre-shock only) ────────────────────────────
    print("\n[4/6] XGBoost base model (pre-shock training) ...")
    xgb_base = XGBRegressor(
        n_estimators=500, max_depth=7, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        min_child_weight=5, reg_alpha=0.1, reg_lambda=1.0,
        random_state=42, n_jobs=-1,
    )
    xgb_base.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )
    for name, X_e, y_e in [("val", X_val, y_val), ("shock", X_shock, y_shock), ("oot", X_oot, y_oot)]:
        pred = xgb_base.predict(X_e)
        all_metrics[f"xgb_base_{name}"] = evaluate(y_e.values, pred, f"XGB-base-{name}")
    joblib.dump(xgb_base, MODEL_DIR / "xgb_base.joblib")

    # ── XGBoost (enhanced — trained with shock data + regime features) ────────
    print("\n[5/6] XGBoost enhanced model (shock-aware) ...")
    X_enhanced = pd.concat([X_train, X_val, X_shock])
    y_enhanced = pd.concat([y_train, y_val, y_shock])
    xgb_enh = XGBRegressor(
        n_estimators=600, max_depth=7, learning_rate=0.04,
        subsample=0.8, colsample_bytree=0.8,
        min_child_weight=5, reg_alpha=0.1, reg_lambda=1.0,
        random_state=42, n_jobs=-1,
    )
    xgb_enh.fit(X_enhanced, y_enhanced, verbose=False)
    pred_oot = xgb_enh.predict(X_oot)
    all_metrics["xgb_enhanced_oot"] = evaluate(y_oot.values, pred_oot, "XGB-enhanced-OOT")

    # Also predict on shock & val for comparison plots
    pred_shock_enh = xgb_enh.predict(X_shock)
    pred_val_enh = xgb_enh.predict(X_val)
    all_metrics["xgb_enhanced_shock"] = evaluate(y_shock.values, pred_shock_enh, "XGB-enhanced-shock")
    all_metrics["xgb_enhanced_val"] = evaluate(y_val.values, pred_val_enh, "XGB-enhanced-val")

    joblib.dump(xgb_enh, MODEL_DIR / "xgb_enhanced.joblib")

    # ── Feature importance ────────────────────────────────────────────────────
    print("\n[6/6] Computing feature importance & saving outputs ...")
    importance = dict(zip(FEATURE_COLS, xgb_enh.feature_importances_.tolist()))
    importance = dict(sorted(importance.items(), key=lambda x: -x[1]))

    # Save metrics
    with open(METRIC_DIR / "model_metrics.json", "w") as f:
        json.dump(all_metrics, f, indent=2)
    with open(METRIC_DIR / "feature_importance.json", "w") as f:
        json.dump(importance, f, indent=2)

    # Save predictions for all periods using enhanced model
    preds_df = df[["Route_ID", "Date", "Total_Pax", "period"]].copy()
    preds_df["predicted"] = xgb_enh.predict(df[FEATURE_COLS])
    preds_df["residual"] = preds_df["Total_Pax"] - preds_df["predicted"]
    preds_df.to_csv(PROCESSED_DIR / "predictions.csv", index=False)

    # Per-route metrics
    route_metrics = {}
    for rid in df["Route_ID"].unique():
        rm = {}
        for period in ["val", "shock", "oot"]:
            mask = (preds_df["Route_ID"] == rid) & (preds_df["period"] == period)
            sub = preds_df[mask]
            if len(sub) > 0:
                rm[period] = {
                    "mae": round(mean_absolute_error(sub["Total_Pax"], sub["predicted"]), 2),
                    "mape": round(mape(sub["Total_Pax"].values, sub["predicted"].values), 2),
                }
        route_metrics[int(rid)] = rm
    with open(METRIC_DIR / "route_metrics.json", "w") as f:
        json.dump(route_metrics, f, indent=2)

    print(f"\nDone — models saved to {MODEL_DIR}")
    print(f"       metrics saved to {METRIC_DIR}")
    print(f"       predictions saved to {PROCESSED_DIR / 'predictions.csv'}")


if __name__ == "__main__":
    run_pipeline()
