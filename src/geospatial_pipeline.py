"""
Dubai Bus Route - Geospatial Pipeline
Generates GeoJSON files for routes and stops from Route_Stop_Mapping + Bus_Stops.
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT
MAP_DIR = PROJECT_ROOT / "artifacts" / "maps"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

ROUTE_COLORS = {
    101: "#3b82f6", 102: "#6366f1", 103: "#8b5cf6", 104: "#ec4899",
    105: "#ef4444", 106: "#f97316", 107: "#eab308", 108: "#22c55e",
    109: "#14b8a6", 110: "#06b6d4", 111: "#0ea5e9", 112: "#f43f5e",
}


def run_pipeline():
    MAP_DIR.mkdir(parents=True, exist_ok=True)
    print("[GEO 1/3] Loading data ...")
    routes = pd.read_csv(RAW_DIR / "Bus_Routes.csv")
    stops = pd.read_csv(RAW_DIR / "Bus_Stops.csv")
    mapping = pd.read_csv(RAW_DIR / "Route_Stop_Mapping.csv")

    # Try to load overload data if available
    overload = {}
    overload_file = PROCESSED_DIR / "overload_scores.csv"
    if overload_file.exists():
        ol = pd.read_csv(overload_file)
        overload = dict(zip(ol["Route_ID"], ol["overload_pct"]))

    # ── Stops GeoJSON ─────────────────────────────────────────────────────────
    print("[GEO 2/3] Building stops GeoJSON ...")
    stop_features = []
    for _, s in stops.iterrows():
        stop_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [s["Longitude"], s["Latitude"]]},
            "properties": {
                "Stop_ID": int(s["Stop_ID"]),
                "Stop_Name": s["Stop_Name"],
                "Stop_Type": s["Stop_Type"],
                "Zone": s["Zone"],
            },
        })
    stops_geojson = {"type": "FeatureCollection", "features": stop_features}
    with open(MAP_DIR / "stops.geojson", "w") as f:
        json.dump(stops_geojson, f)

    # ── Routes GeoJSON ────────────────────────────────────────────────────────
    print("[GEO 3/3] Building routes GeoJSON ...")
    m = mapping.merge(stops[["Stop_ID", "Latitude", "Longitude", "Zone"]], on="Stop_ID")
    route_features = []
    for rid in sorted(routes["Route_ID"].unique()):
        r_info = routes[routes["Route_ID"] == rid].iloc[0]
        r_stops = m[m["Route_ID"] == rid].sort_values("Stop_Sequence")
        coords = r_stops[["Longitude", "Latitude"]].values.tolist()
        stop_list = []
        for _, rs in r_stops.iterrows():
            stop_list.append({
                "Stop_ID": int(rs["Stop_ID"]),
                "sequence": int(rs["Stop_Sequence"]),
                "lat": rs["Latitude"],
                "lng": rs["Longitude"],
                "zone": rs["Zone"],
                "dwell_time": rs["Dwell_Time_Min"],
            })

        ol_pct = overload.get(rid, 0)
        is_critical = rid in [101, 102, 103, 104, 105, 112]

        route_features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": coords},
            "properties": {
                "Route_ID": int(rid),
                "Route_Code": r_info["Route_Code"],
                "Route_Type": r_info["Route_Type"],
                "Route_Length_km": float(r_info["Route_Length_km"]),
                "Avg_Travel_Time_Min": float(r_info["Avg_Travel_Time_Min"]),
                "color": ROUTE_COLORS.get(rid, "#94a3b8"),
                "overload_pct": round(ol_pct, 1),
                "is_critical": is_critical,
                "stop_count": len(stop_list),
                "stops": stop_list,
            },
        })

    routes_geojson = {"type": "FeatureCollection", "features": route_features}
    with open(MAP_DIR / "routes.geojson", "w") as f:
        json.dump(routes_geojson, f)

    # ── Summary JSON ──────────────────────────────────────────────────────────
    summary = {
        "total_routes": len(routes),
        "total_stops": len(stops),
        "total_mappings": len(mapping),
        "route_types": routes["Route_Type"].value_counts().to_dict(),
        "zones": stops["Zone"].value_counts().to_dict(),
        "center": [stops["Latitude"].mean(), stops["Longitude"].mean()],
    }
    with open(MAP_DIR / "network_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Done — GeoJSON saved to {MAP_DIR}")


if __name__ == "__main__":
    run_pipeline()
