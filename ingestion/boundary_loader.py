import json
from pathlib import Path


def load_boundary_geojson(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Boundary GeoJSON not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read boundary GeoJSON: {exc}") from exc

    if payload.get("type") == "FeatureCollection":
        features = payload.get("features")
        if not isinstance(features, list) or not features:
            raise ValueError("Boundary FeatureCollection contains no features")
    elif payload.get("type") == "Feature":
        features = [payload]
    else:
        raise ValueError("Boundary must be a GeoJSON Feature or FeatureCollection")
    if not all(isinstance(feature, dict) for feature in features):
        raise ValueError("Boundary contains an invalid feature")
    return payload
