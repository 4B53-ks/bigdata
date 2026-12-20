import csv
import json
from pathlib import Path

from preprocessing.geometry_validator import validate_coordinates


SUPPORTED_CATEGORIES = {"hospital", "clinic", "school", "bank"}


def clean_facility_geojson(source: Path, destination: Path) -> dict:
    if not source.is_file():
        raise FileNotFoundError(f"Facility GeoJSON not found: {source}")
    try:
        with source.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read facility GeoJSON: {exc}") from exc
    if payload.get("type") != "FeatureCollection":
        raise ValueError("Facility input must be a GeoJSON FeatureCollection")

    cleaned = []
    seen_ids = set()
    for index, feature in enumerate(payload.get("features", []), start=1):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        if geometry.get("type") != "Point":
            raise ValueError(f"Feature {index} is not a Point geometry")
        coordinates = geometry.get("coordinates") or []
        if len(coordinates) != 2:
            raise ValueError(f"Feature {index} does not contain two coordinates")
        longitude, latitude = validate_coordinates(coordinates[0], coordinates[1])

        category = (properties.get("category") or "").strip().lower()
        if not category:
            raise ValueError(f"Feature {index} is missing a facility category")
        if category not in SUPPORTED_CATEGORIES:
            raise ValueError(f"Feature {index} has unsupported category: {category}")

        facility_id = (properties.get("facility_id") or "").strip()
        if not facility_id:
            raise ValueError(f"Feature {index} is missing facility_id")
        if facility_id in seen_ids:
            raise ValueError(f"Duplicate facility_id: {facility_id}")
        seen_ids.add(facility_id)

        cleaned.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [longitude, latitude],
                },
                "properties": {
                    **properties,
                    "facility_id": facility_id,
                    "category": category,
                },
            }
        )

    result = {"type": "FeatureCollection", "features": cleaned}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
    return result


def facilities_to_csv(source: Path, destination: Path) -> list[dict]:
    with source.open("r", encoding="utf-8") as file:
        payload = json.load(file)
    fields = [
        "facility_id",
        "name",
        "category",
        "longitude",
        "latitude",
        "source",
        "district",
        "collection_date",
    ]
    rows = []
    for feature in payload.get("features", []):
        properties = feature.get("properties") or {}
        longitude, latitude = feature["geometry"]["coordinates"]
        rows.append(
            {
                "facility_id": properties.get("facility_id", ""),
                "name": properties.get("name", ""),
                "category": properties.get("category", ""),
                "longitude": longitude,
                "latitude": latitude,
                "source": properties.get("source", ""),
                "district": properties.get("district", ""),
                "collection_date": properties.get("collection_date", ""),
            }
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return rows
