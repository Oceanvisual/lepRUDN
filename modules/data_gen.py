from __future__ import annotations

from io import StringIO
from typing import Dict, List, Tuple

import pandas as pd
import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
NAZRAN_BBOX = (43.18, 44.72, 43.25, 44.80)
FALLBACK_COORDS = [
    (43.1912, 44.7311),
    (43.1927, 44.7349),
    (43.1940, 44.7392),
    (43.1964, 44.7420),
    (43.1981, 44.7453),
    (43.2002, 44.7480),
    (43.2036, 44.7514),
    (43.2051, 44.7542),
    (43.2088, 44.7578),
    (43.2114, 44.7611),
    (43.2140, 44.7646),
    (43.2173, 44.7680),
    (43.2205, 44.7711),
    (43.2231, 44.7745),
    (43.2260, 44.7780),
]


def fetch_tower_coordinates(limit: int = 60) -> Tuple[List[Dict], bool]:
    south, west, north, east = NAZRAN_BBOX
    query = f"""
    [out:json][timeout:25];
    (
      node["power"="tower"]({south},{west},{north},{east});
    );
    out body;
    """
    try:
        response = requests.get(
            OVERPASS_URL,
            params={"data": query},
            timeout=12,
        )
        response.raise_for_status()
        elements = response.json().get("elements", [])
        if not elements:
            raise ValueError("Empty OSM response")

        towers = [
            {"lat": el["lat"], "lon": el["lon"]}
            for el in elements[:limit]
            if "lat" in el and "lon" in el
        ]
        if len(towers) < 15:
            raise ValueError("Too few OSM towers")
        return towers, True
    except Exception:
        fallback_towers = [{"lat": lat, "lon": lon} for lat, lon in FALLBACK_COORDS]
        return fallback_towers, False


def _distance_by_index(index: int) -> int:
    critical_band = [22, 28, 34, 41, 47]
    if index < len(critical_band):
        return critical_band[index]
    return 60 + ((index * 17) % 160)


def _soil_type_by_index(index: int) -> str:
    soils = ["Суглинок", "Песок", "Глина", "Ил", "Супесь"]
    return soils[index % len(soils)]


def calculate_risk_level(rainfall_mm: int, distance_to_river: int) -> str:
    if rainfall_mm > 40 and distance_to_river < 50:
        return "critical"
    if rainfall_mm > 20:
        return "warning"
    return "safe"


def calculate_vulnerability_index(
    rainfall_mm: int, distance_to_river: int, status: str
) -> int:
    distance_factor = max(0, 60 - distance_to_river)
    rain_factor = min(80, rainfall_mm)
    status_boost = {"critical": 35, "warning": 15, "safe": 5}[status]
    return min(100, rain_factor + distance_factor + status_boost)


def build_tower_dataset(rainfall_mm: int) -> Tuple[List[Dict], bool]:
    towers, live_data_used = fetch_tower_coordinates()
    prepared: List[Dict] = []

    for idx, tower in enumerate(towers, start=1):
        distance_to_river = _distance_by_index(idx - 1)
        soil_type = _soil_type_by_index(idx - 1)
        status = calculate_risk_level(rainfall_mm, distance_to_river)
        vulnerability_index = calculate_vulnerability_index(
            rainfall_mm=rainfall_mm,
            distance_to_river=distance_to_river,
            status=status,
        )
        prepared.append(
            {
                "id": f"OP-{idx:03d}",
                "lat": tower["lat"],
                "lon": tower["lon"],
                "distance_to_river": distance_to_river,
                "soil_type": soil_type,
                "risk_status": status,
                "vulnerability_index": vulnerability_index,
            }
        )
    return prepared, live_data_used


def count_critical(towers: List[Dict]) -> int:
    return sum(1 for tower in towers if tower["risk_status"] == "critical")


def estimate_water_level_m(rainfall_mm: int) -> float:
    return round(1.4 + rainfall_mm * 0.028, 2)


def critical_towers_csv(towers: List[Dict]) -> bytes:
    critical_rows = [row for row in towers if row["risk_status"] == "critical"]
    if not critical_rows:
        critical_rows = []
    frame = pd.DataFrame(critical_rows)
    if frame.empty:
        frame = pd.DataFrame(
            columns=[
                "id",
                "lat",
                "lon",
                "distance_to_river",
                "soil_type",
                "risk_status",
                "vulnerability_index",
            ]
        )
    csv_buffer = StringIO()
    frame.to_csv(csv_buffer, index=False)
    return csv_buffer.getvalue().encode("utf-8")
