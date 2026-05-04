"""
Dubai Bus Route - Data Ingestion, Merging & Feature Engineering Pipeline
Loads all raw CSVs, merges on Route_ID/Stop_ID/Date, aggregates to route-day,
and engineers ~30 features for ML forecasting.
"""

import pandas as pd
import numpy as np
import json
import os
from pathlib import Path
from datetime import datetime, timedelta

# ─── Paths ────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# ─── UAE Public Holidays (manually curated 2022-2025) ─────────────────────────
UAE_HOLIDAYS = {}
_hol = [
    # 2022
    ("2022-01-01", "New Year", "secular"),
    ("2022-05-02", "Eid Al Fitr", "religious"), ("2022-05-03", "Eid Al Fitr", "religious"),
    ("2022-07-08", "Arafat Day", "religious"),
    ("2022-07-09", "Eid Al Adha", "religious"), ("2022-07-10", "Eid Al Adha", "religious"),
    ("2022-07-11", "Eid Al Adha", "religious"),
    ("2022-07-30", "Islamic New Year", "religious"),
    ("2022-10-08", "Prophet Birthday", "religious"),
    ("2022-11-30", "Commemoration Day", "national"),
    ("2022-12-02", "National Day", "national"), ("2022-12-03", "National Day", "national"),
    # 2023
    ("2023-01-01", "New Year", "secular"),
    ("2023-04-21", "Eid Al Fitr", "religious"), ("2023-04-22", "Eid Al Fitr", "religious"),
    ("2023-04-23", "Eid Al Fitr", "religious"),
    ("2023-06-27", "Arafat Day", "religious"),
    ("2023-06-28", "Eid Al Adha", "religious"), ("2023-06-29", "Eid Al Adha", "religious"),
    ("2023-06-30", "Eid Al Adha", "religious"),
    ("2023-07-19", "Islamic New Year", "religious"),
    ("2023-09-27", "Prophet Birthday", "religious"),
    ("2023-11-30", "Commemoration Day", "national"),
    ("2023-12-02", "National Day", "national"), ("2023-12-03", "National Day", "national"),
    # 2024
    ("2024-01-01", "New Year", "secular"),
    ("2024-04-10", "Eid Al Fitr", "religious"), ("2024-04-11", "Eid Al Fitr", "religious"),
    ("2024-04-12", "Eid Al Fitr", "religious"),
    ("2024-06-15", "Arafat Day", "religious"),
    ("2024-06-16", "Eid Al Adha", "religious"), ("2024-06-17", "Eid Al Adha", "religious"),
    ("2024-06-18", "Eid Al Adha", "religious"),
    ("2024-07-08", "Islamic New Year", "religious"),
    ("2024-09-16", "Prophet Birthday", "religious"),
    ("2024-12-01", "Commemoration Day", "national"),
    ("2024-12-02", "National Day", "national"), ("2024-12-03", "National Day", "national"),
    # 2025
    ("2025-01-01", "New Year", "secular"),
    ("2025-03-30", "Eid Al Fitr", "religious"), ("2025-03-31", "Eid Al Fitr", "religious"),
    ("2025-04-01", "Eid Al Fitr", "religious"),
    ("2025-06-05", "Arafat Day", "religious"),
    ("2025-06-06", "Eid Al Adha", "religious"), ("2025-06-07", "Eid Al Adha", "religious"),
    ("2025-06-08", "Eid Al Adha", "religious"), ("2025-06-09", "Eid Al Adha", "religious"),
    ("2025-06-27", "Islamic New Year", "religious"),
    ("2025-09-05", "Prophet Birthday", "religious"),
    ("2025-11-30", "Commemoration Day", "national"),
    ("2025-12-02", "National Day", "national"), ("2025-12-03", "National Day", "national"),
]
for d, n, t in _hol:
    UAE_HOLIDAYS[d] = (n, t)

# Dubai major events  (start, end, name, category, intensity 1-5)
DUBAI_EVENTS = [
    ("2021-12-15", "2022-01-29", "Dubai Shopping Festival", "commerce", 4),
    ("2022-12-15", "2023-01-29", "Dubai Shopping Festival", "commerce", 4),
    ("2023-12-15", "2024-01-29", "Dubai Shopping Festival", "commerce", 4),
    ("2024-12-15", "2025-01-29", "Dubai Shopping Festival", "commerce", 4),
    ("2022-03-26", "2022-03-26", "Dubai World Cup", "sports", 5),
    ("2023-03-25", "2023-03-25", "Dubai World Cup", "sports", 5),
    ("2024-03-30", "2024-03-30", "Dubai World Cup", "sports", 5),
    ("2025-03-29", "2025-03-29", "Dubai World Cup", "sports", 5),
    ("2022-04-02", "2022-05-01", "Ramadan", "religious", 3),
    ("2023-03-23", "2023-04-20", "Ramadan", "religious", 3),
    ("2024-03-11", "2024-04-09", "Ramadan", "religious", 3),
    ("2025-02-28", "2025-03-29", "Ramadan", "religious", 3),
    ("2022-07-01", "2022-09-04", "Dubai Summer Surprises", "commerce", 3),
    ("2023-06-29", "2023-09-03", "Dubai Summer Surprises", "commerce", 3),
    ("2024-06-28", "2024-09-01", "Dubai Summer Surprises", "commerce", 3),
    ("2025-06-27", "2025-08-31", "Dubai Summer Surprises", "commerce", 3),
]

ZONE_CATEGORY_MAP = {
    "CBD_BusinessBay": "cbd", "CBD_Downtown": "cbd",
    "Coastal_Marina": "tourism", "Core_Deira": "core",
    "Ind_JebelAli": "industrial",
    "Res_AlQusais": "residential", "Res_InternationalCity": "residential",
}


# ─── 1. Loading ───────────────────────────────────────────────────────────────
def load_raw():
    """Load every raw CSV and return dict of DataFrames."""
    data = {
        "routes": pd.read_csv(RAW_DIR / "Bus_Routes.csv"),
        "stops": pd.read_csv(RAW_DIR / "Bus_Stops.csv"),
        "mapping": pd.read_csv(RAW_DIR / "Route_Stop_Mapping.csv"),
        "train_ride": pd.read_csv(RAW_DIR / "Train_Ridership_2022_to_2025H1.csv"),
        "train_traffic": pd.read_csv(RAW_DIR / "Train_Traffic_2022_to_2025H1.csv"),
        "shock_ride": pd.read_csv(RAW_DIR / "Shock_Ridership_2025_Q3.csv"),
        "shock_traffic": pd.read_csv(RAW_DIR / "Shock_Traffic_2025_Q3.csv"),
        "oot_ride": pd.read_csv(RAW_DIR / "OutOfTime_Ridership_2025_Q4.csv"),
        "oot_traffic": pd.read_csv(RAW_DIR / "OutOfTime_Traffic_2025_Q4.csv"),
    }
    # Normalize dates  (OOT files use M/D/YYYY)
    for k in ("train_ride", "train_traffic", "shock_ride", "shock_traffic"):
        data[k]["Date"] = pd.to_datetime(data[k]["Date"])
    for k in ("oot_ride", "oot_traffic"):
        data[k]["Date"] = pd.to_datetime(data[k]["Date"], format="mixed")
    return data


# ─── 2. Combine & Aggregate ──────────────────────────────────────────────────
def combine_and_aggregate(data):
    """Merge ridership periods, compute Total_Pax, aggregate to route-day."""
    cols = ["Route_ID", "Stop_ID", "Date", "Boarding_Count", "Alighting_Count"]
    ride = pd.concat(
        [data["train_ride"][cols], data["shock_ride"][cols], data["oot_ride"][cols]],
        ignore_index=True,
    )
    ride["Total_Pax"] = ride["Boarding_Count"] + ride["Alighting_Count"]

    route_day = (
        ride.groupby(["Route_ID", "Date"])
        .agg(
            Total_Pax=("Total_Pax", "sum"),
            Total_Boarding=("Boarding_Count", "sum"),
            Total_Alighting=("Alighting_Count", "sum"),
            Active_Stops=("Stop_ID", "nunique"),
        )
        .reset_index()
        .sort_values(["Route_ID", "Date"])
    )

    # Combine traffic
    traffic = pd.concat(
        [data["train_traffic"], data["shock_traffic"], data["oot_traffic"]],
        ignore_index=True,
    ).drop_duplicates("Date").sort_values("Date")

    route_day = route_day.merge(traffic, on="Date", how="left")
    return route_day


# ─── 3. Structural & zone features (static per route) ────────────────────────
def compute_route_features(data):
    """Return DataFrame indexed by Route_ID with structural + zone features."""
    routes = data["routes"].copy()
    mapping = data["mapping"].copy()
    stops = data["stops"].copy()

    # stop count per route
    sc = mapping.groupby("Route_ID")["Stop_ID"].nunique().reset_index(name="stop_count")
    routes = routes.merge(sc, on="Route_ID", how="left")

    # zone composition
    m = mapping.merge(stops[["Stop_ID", "Zone"]], on="Stop_ID")
    m["zone_cat"] = m["Zone"].map(ZONE_CATEGORY_MAP)
    total = m.groupby("Route_ID").size().rename("total_stops")
    zone_cts = m.groupby(["Route_ID", "zone_cat"]).size().unstack(fill_value=0)
    zone_pct = zone_cts.div(total, axis=0).fillna(0)
    for cat in ("cbd", "tourism", "residential", "industrial", "core"):
        if cat not in zone_pct.columns:
            zone_pct[cat] = 0.0
    zone_pct = zone_pct.rename(columns=lambda c: f"pct_stops_{c}").reset_index()

    # dominant zone
    dom = m.groupby(["Route_ID", "Zone"]).size().reset_index(name="cnt")
    dom = dom.loc[dom.groupby("Route_ID")["cnt"].idxmax()][["Route_ID", "Zone"]]
    dom.columns = ["Route_ID", "dominant_zone"]

    routes = routes.merge(zone_pct, on="Route_ID", how="left")
    routes = routes.merge(dom, on="Route_ID", how="left")

    # encode
    rt_map = {"City": 0, "Express": 1, "Feeder": 2, "Intercity": 3}
    routes["route_type_code"] = routes["Route_Type"].map(rt_map)
    routes["route_id_code"] = routes["Route_ID"] - 101

    keep = [
        "Route_ID", "Route_Type", "Route_Length_km", "Avg_Travel_Time_Min",
        "route_type_code", "route_id_code", "stop_count",
        "pct_stops_cbd", "pct_stops_tourism", "pct_stops_residential",
        "pct_stops_industrial", "pct_stops_core", "dominant_zone",
    ]
    return routes[keep]


# ─── 4. Temporal features ────────────────────────────────────────────────────
def add_temporal(df):
    df = df.copy()
    df["day_of_week"] = df["Date"].dt.dayofweek
    df["month"] = df["Date"].dt.month
    df["quarter"] = df["Date"].dt.quarter
    df["year"] = df["Date"].dt.year
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
    df["is_friday"] = (df["day_of_week"] == 4).astype(int)
    df["is_peak_season"] = df["month"].isin([11, 12, 1, 2, 3]).astype(int)
    ref = df["Date"].min()
    df["time_index"] = (df["Date"] - ref).dt.days
    return df


# ─── 5. Lag & rolling features (per route) ───────────────────────────────────
def add_lags(df):
    df = df.sort_values(["Route_ID", "Date"]).copy()
    g = df.groupby("Route_ID")["Total_Pax"]
    df["lag_1"] = g.shift(1)
    df["lag_7"] = g.shift(7)
    df["lag_14"] = g.shift(14)
    df["rolling_7_mean"] = g.transform(lambda x: x.shift(1).rolling(7, min_periods=3).mean())
    df["rolling_7_std"] = g.transform(lambda x: x.shift(1).rolling(7, min_periods=3).std())
    df["rolling_14_mean"] = g.transform(lambda x: x.shift(1).rolling(14, min_periods=5).mean())
    return df


# ─── 6. Congestion features ──────────────────────────────────────────────────
def add_congestion(df):
    df = df.copy()
    df["high_congestion_flag"] = (df["Congestion_Level"] >= 4).astype(int)

    # H1 2025 baselines
    h1 = df[(df["Date"] >= "2025-01-01") & (df["Date"] < "2025-07-01")]
    cong_bl = h1["Congestion_Level"].mean() if len(h1) else 3.0
    speed_bl = h1["Avg_Speed_kmph"].mean() if len(h1) else 30.0
    df["congestion_delta_vs_h1"] = df["Congestion_Level"] - cong_bl
    df["speed_drop_vs_baseline"] = speed_bl - df["Avg_Speed_kmph"]
    return df


# ─── 7. Network-share features ───────────────────────────────────────────────
def add_network_share(df):
    df = df.sort_values(["Route_ID", "Date"]).copy()
    net = df.groupby("Date")["Total_Pax"].sum().rename("network_total")
    df = df.merge(net, on="Date", how="left")
    df["route_share"] = df["Total_Pax"] / df["network_total"].replace(0, np.nan)

    g_net = df.groupby("Route_ID")["network_total"]
    df["network_total_demand_lag_1"] = g_net.shift(1)
    df["network_total_demand_roll_7"] = g_net.transform(
        lambda x: x.shift(1).rolling(7, min_periods=3).mean()
    )
    g_share = df.groupby("Route_ID")["route_share"]
    df["route_demand_share_lag_1"] = g_share.shift(1)
    df["route_demand_share_lag_7"] = g_share.shift(7)
    df["route_demand_share_roll_7"] = g_share.transform(
        lambda x: x.shift(1).rolling(7, min_periods=3).mean()
    )
    df.drop(columns=["network_total", "route_share"], inplace=True)
    return df


# ─── 8. Calendar & event features ────────────────────────────────────────────
def add_calendar(df):
    df = df.copy()
    hol_dates = sorted(pd.to_datetime(list(UAE_HOLIDAYS.keys())))

    df["is_public_holiday"] = df["Date"].dt.strftime("%Y-%m-%d").map(
        lambda d: 1 if d in UAE_HOLIDAYS else 0
    )
    df["holiday_type"] = df["Date"].dt.strftime("%Y-%m-%d").map(
        lambda d: {"secular": 1, "religious": 2, "national": 3}.get(
            UAE_HOLIDAYS.get(d, ("", ""))[1], 0
        )
    )

    def nearest_hol_dist(dt):
        dists = [(h - dt).days for h in hol_dates]
        future = [d for d in dists if d >= 0]
        past = [d for d in dists if d <= 0]
        return (min(future) if future else 999, max(past) if past else -999)

    hol_dist = df["Date"].apply(nearest_hol_dist)
    df["days_to_holiday"] = hol_dist.apply(lambda x: x[0])
    df["days_after_holiday"] = hol_dist.apply(lambda x: -x[1])

    # Events
    df["is_major_event_day"] = 0
    df["event_category_code"] = 0
    df["event_intensity"] = 0
    cat_map = {"commerce": 1, "sports": 2, "religious": 3, "tourism": 4}
    for s, e, name, cat, intensity in DUBAI_EVENTS:
        mask = (df["Date"] >= pd.Timestamp(s)) & (df["Date"] <= pd.Timestamp(e))
        df.loc[mask, "is_major_event_day"] = 1
        df.loc[mask, "event_category_code"] = cat_map.get(cat, 0)
        df.loc[mask, "event_intensity"] = max(df.loc[mask, "event_intensity"].max(), intensity)
    return df


# ─── 9. Regime features ──────────────────────────────────────────────────────
def add_regime(df):
    df = df.copy()
    df["is_shock_regime"] = (df["Date"] >= "2025-07-01").astype(int)
    df["post_q3_2025"] = (df["Date"] >= "2025-10-01").astype(int)
    bins = [0, 1, 2, 3, 4, 5, 999]
    labels = [0, 1, 2, 3, 4, 5]
    df["congestion_regime_band"] = pd.cut(
        df["Congestion_Level"], bins=bins, labels=labels, right=True
    ).astype(int)
    return df


# ─── 10. Period label ────────────────────────────────────────────────────────
def add_period_label(df):
    df = df.copy()
    conditions = [
        df["Date"] < "2025-04-01",
        (df["Date"] >= "2025-04-01") & (df["Date"] < "2025-07-01"),
        (df["Date"] >= "2025-07-01") & (df["Date"] < "2025-10-01"),
        df["Date"] >= "2025-10-01",
    ]
    labels = ["train", "val", "shock", "oot"]
    df["period"] = np.select(conditions, labels, default="train")
    return df


# ─── Master pipeline ─────────────────────────────────────────────────────────
def run_pipeline():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    print("[1/8] Loading raw data ...")
    data = load_raw()

    print("[2/8] Combining & aggregating to route-day ...")
    df = combine_and_aggregate(data)

    print("[3/8] Merging route structural features ...")
    route_feats = compute_route_features(data)
    df = df.merge(route_feats, on="Route_ID", how="left")

    print("[4/8] Adding temporal features ...")
    df = add_temporal(df)

    print("[5/8] Adding lag & rolling features ...")
    df = add_lags(df)

    print("[6/8] Adding congestion, network-share, calendar, regime ...")
    df = add_congestion(df)
    df = add_network_share(df)
    df = add_calendar(df)
    df = add_regime(df)
    df = add_period_label(df)

    print("[7/8] Dropping warm-up rows (first 14 days per route) ...")
    df = df.dropna(subset=["lag_14"])

    print("[8/8] Saving processed dataset ...")
    df.to_csv(PROCESSED_DIR / "route_day_features.csv", index=False)
    route_feats.to_csv(PROCESSED_DIR / "route_metadata.csv", index=False)

    print(f"Done — {len(df):,} rows saved to {PROCESSED_DIR / 'route_day_features.csv'}")
    print(f"  Periods: {df['period'].value_counts().to_dict()}")
    return df


if __name__ == "__main__":
    run_pipeline()
