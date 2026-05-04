"""
Dubai Bus Route Optimization - FastAPI Backend
Serves pre-computed pipeline outputs via REST API.
"""

import json
import pandas as pd
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE = Path(__file__).resolve().parent.parent.parent
PROCESSED = BASE / "data" / "processed"
MAPS = BASE / "artifacts" / "maps"
METRICS = BASE / "artifacts" / "metrics"

# ── Load data once at startup ─────────────────────────────────────────────────
def _load_json(p):
    with open(p) as f:
        return json.load(f)

def _load():
    d = {}
    d["features"] = pd.read_csv(PROCESSED / "route_day_features.csv", parse_dates=["Date"])
    d["predictions"] = pd.read_csv(PROCESSED / "predictions.csv", parse_dates=["Date"])
    d["route_meta"] = pd.read_csv(PROCESSED / "route_metadata.csv")
    d["overload"] = pd.read_csv(PROCESSED / "overload_scores.csv")
    d["routes_geo"] = _load_json(MAPS / "routes.geojson")
    d["stops_geo"] = _load_json(MAPS / "stops.geojson")
    d["network_summary"] = _load_json(MAPS / "network_summary.json")
    d["model_metrics"] = _load_json(METRICS / "model_metrics.json")
    d["feature_importance"] = _load_json(METRICS / "feature_importance.json")
    d["route_metrics"] = _load_json(METRICS / "route_metrics.json")
    d["recommendations"] = _load_json(METRICS / "recommendations.json")
    d["scenarios"] = _load_json(METRICS / "optimization_scenarios.json")
    return d

DATA = _load()

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="Dubai Bus Route Optimization API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "routes": len(DATA["route_meta"])}


# ── Routes ────────────────────────────────────────────────────────────────────
@app.get("/api/routes")
def get_routes():
    meta = DATA["route_meta"].to_dict(orient="records")
    ol = DATA["overload"].set_index("Route_ID")
    for r in meta:
        rid = r["Route_ID"]
        if rid in ol.index:
            row = ol.loc[rid]
            r["baseline_capacity"] = float(row["baseline_capacity"])
            r["forecast_demand"] = float(row["forecast_demand"])
            r["overload_pct"] = float(row["overload_pct"])
        else:
            r["baseline_capacity"] = 0
            r["forecast_demand"] = 0
            r["overload_pct"] = 0
    return meta


@app.get("/api/routes/{route_id}")
def get_route(route_id: int):
    meta = DATA["route_meta"]
    row = meta[meta["Route_ID"] == route_id]
    if row.empty:
        return JSONResponse(status_code=404, content={"error": "Route not found"})
    info = row.iloc[0].to_dict()

    # Stops for this route
    for feat in DATA["routes_geo"]["features"]:
        if feat["properties"]["Route_ID"] == route_id:
            info["stops"] = feat["properties"]["stops"]
            info["geometry"] = feat["geometry"]
            break

    # Overload
    ol = DATA["overload"]
    ol_row = ol[ol["Route_ID"] == route_id]
    if not ol_row.empty:
        info["overload"] = ol_row.iloc[0].to_dict()

    return info


@app.get("/api/routes/{route_id}/forecast")
def get_route_forecast(route_id: int):
    preds = DATA["predictions"]
    sub = preds[preds["Route_ID"] == route_id].sort_values("Date")
    if sub.empty:
        return JSONResponse(status_code=404, content={"error": "No data"})
    records = sub[["Date", "Total_Pax", "predicted", "residual", "period"]].copy()
    records["Date"] = records["Date"].dt.strftime("%Y-%m-%d")
    return records.to_dict(orient="records")


# ── Network ───────────────────────────────────────────────────────────────────
@app.get("/api/network/overview")
def network_overview():
    df = DATA["features"]
    preds = DATA["predictions"]
    ol = DATA["overload"]

    # KPIs
    total_routes = int(df["Route_ID"].nunique())
    total_stops = int(DATA["network_summary"]["total_stops"])
    avg_daily_demand = float(df.groupby("Date")["Total_Pax"].sum().mean())
    overloaded_routes = int((ol["overload_pct"] > 0).sum())
    max_overload = float(ol["overload_pct"].max())

    # Growth: compare 2024 vs 2023 avg daily demand
    y23 = df[df["year"] == 2023].groupby("Date")["Total_Pax"].sum().mean()
    y24 = df[df["year"] == 2024].groupby("Date")["Total_Pax"].sum().mean()
    yoy_growth = float((y24 - y23) / y23 * 100) if y23 > 0 else 0

    # Model performance
    model_mape = DATA["model_metrics"].get("xgb_enhanced_oot", {}).get("mape", 0)

    # Top overloaded routes
    top_overload = ol.nlargest(6, "overload_pct")[
        ["Route_ID", "overload_pct", "baseline_capacity", "forecast_demand"]
    ].to_dict(orient="records")

    # Route type distribution
    route_types = DATA["network_summary"]["route_types"]

    return {
        "total_routes": total_routes,
        "total_stops": total_stops,
        "avg_daily_demand": round(avg_daily_demand),
        "overloaded_routes": overloaded_routes,
        "max_overload_pct": round(max_overload, 1),
        "yoy_growth_pct": round(yoy_growth, 1),
        "model_mape": model_mape,
        "top_overloaded": top_overload,
        "route_types": route_types,
    }


@app.get("/api/network/map")
def network_map():
    return DATA["routes_geo"]


@app.get("/api/network/stops")
def network_stops():
    return DATA["stops_geo"]


# ── Analytics ─────────────────────────────────────────────────────────────────
@app.get("/api/analytics/demand")
def demand_analytics():
    df = DATA["features"]

    # Monthly network demand
    monthly = df.groupby([df["Date"].dt.to_period("M")])["Total_Pax"].sum().reset_index()
    monthly["Date"] = monthly["Date"].astype(str)
    monthly_data = monthly.to_dict(orient="records")

    # Weekday vs Weekend
    wd = df.groupby("is_weekend")["Total_Pax"].mean().to_dict()
    weekday_weekend = {"weekday": round(wd.get(0, 0)), "weekend": round(wd.get(1, 0))}

    # By route type
    by_type = df.groupby("Route_Type")["Total_Pax"].mean().round().to_dict()

    # Congestion vs demand correlation
    cong_demand = df.groupby("Congestion_Level")["Total_Pax"].mean().round().to_dict()
    cong_demand = {str(k): v for k, v in cong_demand.items()}

    # Seasonal (monthly avg across years)
    seasonal = df.groupby("month")["Total_Pax"].mean().round().to_dict()
    seasonal = {str(k): v for k, v in seasonal.items()}

    # Per route daily avg by year
    route_yearly = df.groupby(["Route_ID", "year"])["Total_Pax"].mean().round()
    route_yearly = route_yearly.reset_index()
    route_yearly_data = route_yearly.to_dict(orient="records")

    return {
        "monthly_demand": monthly_data,
        "weekday_weekend": weekday_weekend,
        "by_route_type": by_type,
        "congestion_demand": cong_demand,
        "seasonal_pattern": seasonal,
        "route_yearly": route_yearly_data,
    }


# ── Forecast ──────────────────────────────────────────────────────────────────
@app.get("/api/forecast")
def forecast_overview():
    return {
        "model_metrics": DATA["model_metrics"],
        "route_metrics": DATA["route_metrics"],
    }


@app.get("/api/features/importance")
def feature_importance():
    return DATA["feature_importance"]


# ── Optimization ──────────────────────────────────────────────────────────────
@app.get("/api/optimization/scenarios")
def get_scenarios():
    return {"available": list(DATA["scenarios"].keys())}


@app.get("/api/optimization/results")
def get_optimization(budget: str = Query("60")):
    scenario = DATA["scenarios"].get(budget)
    if not scenario:
        return JSONResponse(status_code=404, content={"error": f"Scenario {budget} not found"})
    return {"budget": budget, "allocations": scenario}


@app.get("/api/recommendations")
def get_recommendations():
    return DATA["recommendations"]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
