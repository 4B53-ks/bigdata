from pathlib import Path

import pandas as pd

from config.settings import load_settings
from grid.grid_generator import generate_grid, haversine_km
from analytics.facility_placement import recommend_facilities


def test_haversine_known_distance():
    distance = haversine_km(0, 0, 0, 1)
    assert 111.0 < distance < 112.0


def test_grid_generation(tmp_path):
    population = tmp_path / "population.csv"
    population.write_text(
        "district,population,source,year\n"
        "Dharwad,1000,Synthetic test,2011\n",
        encoding="utf-8",
    )
    frame = generate_grid(load_settings({}), population)
    assert len(frame) > 0
    assert frame["grid_id"].is_unique
    assert abs(frame["population"].sum() - 1000) < 0.01


def test_facility_recommendations(tmp_path):
    source = tmp_path / "accessibility.csv"
    frame = pd.DataFrame(
        [
            {
                "grid_id": "a",
                "grid_latitude": 15.0,
                "grid_longitude": 75.0,
                "population": 100,
                "hospital_distance_km": 10,
                "school_distance_km": 10,
                "bank_distance_km": 10,
                "underserved": 1,
            },
            {
                "grid_id": "b",
                "grid_latitude": 15.1,
                "grid_longitude": 75.1,
                "population": 100,
                "hospital_distance_km": 10,
                "school_distance_km": 10,
                "bank_distance_km": 10,
                "underserved": 1,
            },
        ]
    )
    frame.to_csv(source, index=False)
    output = tmp_path / "recommendations.csv"
    recommendations = recommend_facilities(source, output, count=1)
    assert len(recommendations) == 1
    assert output.is_file()
