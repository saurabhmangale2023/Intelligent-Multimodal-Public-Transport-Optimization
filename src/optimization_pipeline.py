"""
Dubai Bus Route - Fleet Optimization Pipeline
Computes overload scores and solves budget-constrained fleet allocation.
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from scipy.optimize import linprog

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
METRIC_DIR = PROJECT_ROOT / "artifacts" / "metrics"

# Each additional bus provides this many pax/day capacity relief
BUS_CAPACITY_PER_DAY = 350


def compute_overload(df):
    """Compute baseline capacity (H1 2025 p90) and overload for shock + OOT."""
    # Baseline capacity = 90th percentile daily demand in H1 2025 per route
    h1 = df[(df["Date"] >= "2025-01-01") & (df["Date"] < "2025-07-01")]
    baseline = h1.groupby("Route_ID")["Total_Pax"].quantile(0.9).rename("baseline_capacity")

    # Forecast demand = mean predicted in shock + OOT periods per route
    forecast_periods = df[df["period"].isin(["shock", "oot"])]
    forecast = forecast_periods.groupby("Route_ID")["predicted"].mean().rename("forecast_demand")

    ol = pd.DataFrame({"baseline_capacity": baseline, "forecast_demand": forecast})
    ol["demand_gap"] = ol["forecast_demand"] - ol["baseline_capacity"]
    ol["overload_pct"] = (ol["demand_gap"] / ol["baseline_capacity"] * 100).clip(lower=0)
    ol = ol.reset_index()
    return ol


def solve_fleet_allocation(overload_df, budget, bus_cap=BUS_CAPACITY_PER_DAY):
    """Minimize maximum residual overload gap given fleet budget using LP."""
    routes = overload_df["Route_ID"].values
    n = len(routes)
    gaps = overload_df["demand_gap"].values.copy()
    caps = overload_df["baseline_capacity"].values

    # Variables: x[0..n-1] = buses per route, x[n] = z (max residual gap)
    # Minimize z
    c = np.zeros(n + 1)
    c[n] = 1.0

    # Constraints: gap[i] - bus_cap*x[i] <= z  →  -bus_cap*x[i] - z <= -gap[i]
    A_ub = np.zeros((n + 1, n + 1))
    b_ub = np.zeros(n + 1)
    for i in range(n):
        A_ub[i, i] = -bus_cap
        A_ub[i, n] = -1.0
        b_ub[i] = -gaps[i]

    # Budget: sum(x[i]) <= budget
    A_ub[n, :n] = 1.0
    b_ub[n] = budget

    bounds = [(0, None)] * n + [(None, None)]

    result = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not result.success:
        print(f"  WARNING: LP solver failed — {result.message}")
        return None

    allocation = np.ceil(result.x[:n]).astype(int)
    # Adjust to not exceed budget after ceiling
    while allocation.sum() > budget:
        idx = np.argmin(gaps - allocation * bus_cap)
        allocation[idx] = max(0, allocation[idx] - 1)

    residual_gap = gaps - allocation * bus_cap
    residual_overload = np.maximum(0, residual_gap / caps * 100)

    res = overload_df.copy()
    res["buses_allocated"] = allocation
    res["residual_gap"] = residual_gap
    res["residual_overload_pct"] = np.round(residual_overload, 2)
    res["overload_pct"] = np.round(res["overload_pct"], 2)
    return res


def run_pipeline():
    METRIC_DIR.mkdir(parents=True, exist_ok=True)
    print("[OPT 1/3] Loading predictions ...")
    preds = pd.read_csv(PROCESSED_DIR / "predictions.csv", parse_dates=["Date"])

    # Also load the features file for baseline capacity
    df = pd.read_csv(PROCESSED_DIR / "route_day_features.csv", parse_dates=["Date"])
    df = df.merge(
        preds[["Route_ID", "Date", "predicted"]],
        on=["Route_ID", "Date"], how="left",
    )

    print("[OPT 2/3] Computing overload scores ...")
    overload = compute_overload(df)
    overload.to_csv(PROCESSED_DIR / "overload_scores.csv", index=False)
    print(overload[["Route_ID", "baseline_capacity", "forecast_demand", "overload_pct"]]
          .sort_values("overload_pct", ascending=False).to_string(index=False))

    print("\n[OPT 3/3] Running fleet allocation scenarios ...")
    scenarios = {}
    for budget in [30, 60, 90]:
        print(f"\n  ── {budget}-unit scenario ──")
        result = solve_fleet_allocation(overload, budget)
        if result is not None:
            scenarios[budget] = result.to_dict(orient="records")
            stabilized = (result["residual_overload_pct"] <= 5).sum()
            max_resid = result["residual_overload_pct"].max()
            total_alloc = result["buses_allocated"].sum()
            print(f"  Allocated: {total_alloc} buses | Stabilized: {stabilized}/{len(result)} routes")
            print(f"  Max residual overload: {max_resid:.1f}%")
            print(result[["Route_ID", "overload_pct", "buses_allocated",
                          "residual_overload_pct"]].to_string(index=False))

    # ── Recommendations ───────────────────────────────────────────────────────
    rec_scenario = scenarios.get(60, scenarios.get(30, []))
    recommendations = []
    for r in sorted(rec_scenario, key=lambda x: -x["overload_pct"]):
        priority = "CRITICAL" if r["overload_pct"] > 20 else "HIGH" if r["overload_pct"] > 10 else "MODERATE" if r["overload_pct"] > 0 else "OK"
        recommendations.append({
            "Route_ID": r["Route_ID"],
            "priority": priority,
            "overload_pct": r["overload_pct"],
            "buses_recommended": r["buses_allocated"],
            "residual_overload_pct": r["residual_overload_pct"],
            "baseline_capacity": r["baseline_capacity"],
            "forecast_demand": r["forecast_demand"],
        })

    # Save
    with open(METRIC_DIR / "optimization_scenarios.json", "w") as f:
        json.dump({str(k): v for k, v in scenarios.items()}, f, indent=2)
    with open(METRIC_DIR / "recommendations.json", "w") as f:
        json.dump(recommendations, f, indent=2)

    # Sensitivity analysis: higher congestion
    print("\n\n  ── Sensitivity: +15% demand shock ──")
    ol_high = overload.copy()
    ol_high["forecast_demand"] *= 1.15
    ol_high["demand_gap"] = ol_high["forecast_demand"] - ol_high["baseline_capacity"]
    ol_high["overload_pct"] = (ol_high["demand_gap"] / ol_high["baseline_capacity"] * 100).clip(lower=0)
    sens_60 = solve_fleet_allocation(ol_high, 60)
    if sens_60 is not None:
        scenarios["60_high_demand"] = sens_60.to_dict(orient="records")
        print(f"  Max residual overload under +15% demand: {sens_60['residual_overload_pct'].max():.1f}%")

    with open(METRIC_DIR / "optimization_scenarios.json", "w") as f:
        json.dump({str(k): v for k, v in scenarios.items()}, f, indent=2)

    print(f"\nDone — optimization results saved to {METRIC_DIR}")


if __name__ == "__main__":
    run_pipeline()
