import json
import logging
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path
from typing import Sequence


OSM_TAGS = {
    "hospital": "[amenity=hospital]",
    "clinic": "[amenity=clinic]",
    "school": "[amenity=school]",
    "bank": "[amenity=bank]",
}
OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def build_overpass_query(
    bbox: tuple[float, float, float, float],
    categories: Sequence[str] = ("hospital", "school", "bank"),
) -> str:
    south, west, north, east = bbox
    unknown = [category for category in categories if category not in OSM_TAGS]
    if unknown:
        raise ValueError(f"Unsupported OSM categories: {', '.join(sorted(unknown))}")

    statements = []
    for category in categories:
        tag = OSM_TAGS[category]
        statements.append(f"nwr{tag}({south},{west},{north},{east});")
    return "[out:json][timeout:120];(" + "".join(statements) + ");out center tags;"


def fetch_overpass(
    bbox: tuple[float, float, float, float],
    categories: Sequence[str] = ("hospital", "school", "bank"),
    timeout_seconds: int = 120,
    logger: logging.Logger | None = None,
) -> dict:
    query = build_overpass_query(bbox, categories)
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    request = urllib.request.Request(
        OVERPASS_URL,
        data=data,
        headers={"User-Agent": "NearMe-Index university project"},
    )
    log = logger or logging.getLogger(__name__)
    log.info("Requesting OSM facilities from Overpass")
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Overpass request failed: {exc}") from exc
    if not isinstance(payload, dict) or "elements" not in payload:
        raise ValueError("Overpass response does not contain an elements list")
    return payload


def overpass_to_geojson(
    payload: dict,
    district: str,
    collection_date: str,
) -> dict:
    features = []
    for element in payload.get("elements", []):
        tags = element.get("tags") or {}
        category = next(
            (
                name
                for name, tag in OSM_TAGS.items()
                if tag == f"[amenity={tags.get('amenity')}]"
            ),
            None,
        )
        if category is None:
            continue

        if element.get("type") == "node":
            longitude = element.get("lon")
            latitude = element.get("lat")
        else:
            center = element.get("center") or {}
            longitude = center.get("lon")
            latitude = center.get("lat")
        if longitude is None or latitude is None:
            continue

        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [longitude, latitude],
                },
                "properties": {
                    "facility_id": f"osm-{element.get('type')}-{element.get('id')}",
                    "name": tags.get("name") or "",
                    "category": category,
                    "source": "OpenStreetMap/Overpass",
                    "district": district,
                    "collection_date": collection_date,
                },
            }
        )

    return {"type": "FeatureCollection", "features": features}


def save_json(payload: dict, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
