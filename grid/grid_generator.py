import math
from pathlib import Path

import pandas as pd

from config.settings import Settings


EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    d_lat = lat2_r - lat1_r
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(d_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(min(1, math.sqrt(a)))


def grid_steps(latitude: float, cell_km: float) -> tuple[float, float]:
    return (
        cell_km / 111.32,
        cell_km / (111.32 * max(0.01, math.cos(math.radians(latitude)))),
    )


def generate_grid(
    settings: Settings,
    population_csv: Path | None = None,
) -> pd.DataFrame:
    area = settings.study_area
    lat_step, lon_step = grid_steps((area.south + area.north) / 2, 1.0)
    rows = []
    row_index = 0
    latitude = area.south + lat_step / 2
    while latitude < area.north:
        longitude = area.west + lon_step / 2
        col_index = 0
        while longitude < area.east:
            rows.append(
                {
                    "grid_id": f"{row_index}-{col_index}",
                    "row_index": row_index,
                    "column_index": col_index,
                    "latitude": latitude,
                    "longitude": longitude,
                    "population": 0,
                }
            )
            longitude += lon_step
            col_index += 1
        latitude += lat_step
        row_index += 1

    frame = pd.DataFrame(rows)
    if population_csv:
        population_frame = pd.read_csv(population_csv)
        if population_frame.empty:
            raise ValueError("Population CSV contains no rows")
        district_row = population_frame[
            population_frame["district"].str.casefold() == area.district.casefold()
        ]
        if district_row.empty:
            raise ValueError(f"No population row for district {area.district}")
        population = int(district_row.iloc[0]["population"])
        frame["population"] = population / len(frame)
    return frame
