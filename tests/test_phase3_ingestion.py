import csv
import json

import pytest

from ingestion.census_loader import load_district_population_csv
from ingestion.osm_collector import build_overpass_query
from preprocessing.facility_cleaner import clean_facility_geojson
from preprocessing.geometry_validator import (
    point_in_polygon,
    validate_coordinates,
)


def facility(feature_id, category="hospital", longitude=75.0, latitude=15.0):
    return {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [longitude, latitude],
        },
        "properties": {
            "facility_id": feature_id,
            "category": category,
            "source": "Test",
            "district": "Test",
        },
    }


def test_facility_cleaner(tmp_path):
    source = tmp_path / "facilities.geojson"
    destination = tmp_path / "cleaned.geojson"
    source.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [facility("facility-1")],
            }
        ),
        encoding="utf-8",
    )

    result = clean_facility_geojson(source, destination)

    assert len(result["features"]) == 1
    assert destination.is_file()


def test_duplicate_facility_rejected(tmp_path):
    source = tmp_path / "facilities.geojson"
    source.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [facility("duplicate"), facility("duplicate")],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate"):
        clean_facility_geojson(source, tmp_path / "cleaned.geojson")


def test_invalid_coordinate_rejected():
    with pytest.raises(ValueError):
        validate_coordinates(181, 15)


def test_point_in_polygon():
    polygon = [[[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]]]
    assert point_in_polygon(5, 5, polygon)
    assert not point_in_polygon(15, 5, polygon)


def test_population_csv(tmp_path):
    source = tmp_path / "population.csv"
    with source.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["district", "population", "source", "year"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "district": "Dharwad",
                "population": "1000",
                "source": "Documented test source",
                "year": "2011",
            }
        )

    rows = load_district_population_csv(source)

    assert rows[0]["district"] == "Dharwad"
    assert rows[0]["population"] == 1000


def test_overpass_query():
    query = build_overpass_query((15.0, 74.0, 16.0, 75.0), ("hospital", "bank"))

    assert "[amenity=hospital]" in query
    assert "[amenity=bank]" in query
    assert "nwr" in query
