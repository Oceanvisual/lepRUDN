from __future__ import annotations

import os
from io import StringIO
from typing import Dict, List, Tuple

import pandas as pd
import requests

OVERPASS_ENDPOINTS = [
    # Порядок важен: приоритет источника от пользователя.
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
NAZRAN_BBOX = (43.18, 44.72, 43.25, 44.80)
FALLBACK_COORDS = [
    # Резервные опоры распределены по городской зоне (не вдоль русла).
    (43.1868, 44.7239),
    (43.1897, 44.7361),
    (43.1949, 44.7264),
    (43.1978, 44.7426),
    (43.2015, 44.7298),
    (43.2032, 44.7482),
    (43.2069, 44.7337),
    (43.2094, 44.7519),
    (43.2128, 44.7391),
    (43.2151, 44.7564),
    (43.2186, 44.7440),
    (43.2219, 44.7603),
    (43.2240, 44.7488),
    (43.2265, 44.7672),
    (43.2291, 44.7560),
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
    endpoint_override = os.environ.get("OVERPASS_URL", "").strip()
    endpoints = [endpoint_override] if endpoint_override else OVERPASS_ENDPOINTS

    try:
        for endpoint in endpoints:
            try:
                response = requests.get(
                    endpoint,
                    params={"data": query},
                    timeout=12,
                )
                response.raise_for_status()
                elements = response.json().get("elements", [])
                if not elements:
                    continue

                towers = [
                    {"lat": el["lat"], "lon": el["lon"]}
                    for el in elements[:limit]
                    if "lat" in el and "lon" in el
                ]
                if len(towers) >= 15:
                    return towers, True
            except Exception:
                continue
        raise ValueError("All Overpass endpoints failed")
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


def _wear_resistance_by_index(index: int, rainfall_mm: int, distance_to_river: int) -> int:
    base = 92 - ((index * 7) % 36)
    rain_penalty = int(rainfall_mm * 0.18)
    river_penalty = max(0, 65 - distance_to_river) // 3
    return max(35, min(98, base - rain_penalty - river_penalty))


def _corrosion_risk_percent(rainfall_mm: int, distance_to_river: int, soil_type: str) -> int:
    soil_factor = {"Ил": 18, "Глина": 14, "Суглинок": 10, "Супесь": 7, "Песок": 5}[soil_type]
    rain_factor = min(45, int(rainfall_mm * 0.85))
    river_factor = max(0, 90 - distance_to_river) // 2
    return max(5, min(100, rain_factor + river_factor + soil_factor))


def _foundation_load_index(rainfall_mm: int, distance_to_river: int, wear_resistance: int) -> int:
    hydro_load = int(rainfall_mm * 1.1)
    river_load = max(0, 80 - distance_to_river)
    wear_penalty = max(0, 100 - wear_resistance) // 2
    return max(10, min(100, hydro_load + river_load + wear_penalty))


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


def _stability_score(vulnerability_index: int, foundation_load_index: int, wear_resistance: int) -> int:
    raw = int((wear_resistance * 0.55) + ((100 - vulnerability_index) * 0.25) + ((100 - foundation_load_index) * 0.20))
    return max(1, min(100, raw))


def _inspection_priority(vulnerability_index: int, corrosion_risk_percent: int, wear_resistance: int) -> int:
    raw = int(vulnerability_index * 0.45 + corrosion_risk_percent * 0.35 + (100 - wear_resistance) * 0.20)
    return max(1, min(100, raw))


def build_tower_dataset(rainfall_mm: int) -> Tuple[List[Dict], bool]:
    towers, live_data_used = fetch_tower_coordinates()
    prepared: List[Dict] = []

    for idx, tower in enumerate(towers, start=1):
        distance_to_river = _distance_by_index(idx - 1)
        soil_type = _soil_type_by_index(idx - 1)
        wear_resistance_percent = _wear_resistance_by_index(idx - 1, rainfall_mm, distance_to_river)
        corrosion_risk_percent = _corrosion_risk_percent(rainfall_mm, distance_to_river, soil_type)
        status = calculate_risk_level(rainfall_mm, distance_to_river)
        vulnerability_index = calculate_vulnerability_index(
            rainfall_mm=rainfall_mm,
            distance_to_river=distance_to_river,
            status=status,
        )
        foundation_load_index = _foundation_load_index(rainfall_mm, distance_to_river, wear_resistance_percent)
        stability_score = _stability_score(vulnerability_index, foundation_load_index, wear_resistance_percent)
        inspection_priority = _inspection_priority(vulnerability_index, corrosion_risk_percent, wear_resistance_percent)
        prepared.append(
            {
                "id": f"OP-{idx:03d}",
                "lat": tower["lat"],
                "lon": tower["lon"],
                "distance_to_river": distance_to_river,
                "soil_type": soil_type,
                "wear_resistance_percent": wear_resistance_percent,
                "corrosion_risk_percent": corrosion_risk_percent,
                "risk_status": status,
                "vulnerability_index": vulnerability_index,
                "foundation_load_index": foundation_load_index,
                "stability_score": stability_score,
                "inspection_priority": inspection_priority,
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
                "wear_resistance_percent",
                "corrosion_risk_percent",
                "risk_status",
                "vulnerability_index",
                "foundation_load_index",
                "stability_score",
                "inspection_priority",
            ]
        )
    csv_buffer = StringIO()
    frame.to_csv(csv_buffer, index=False)
    return csv_buffer.getvalue().encode("utf-8")
