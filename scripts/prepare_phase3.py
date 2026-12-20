import argparse
import logging
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.logging_config import configure_logging
from config.settings import load_settings
from ingestion.boundary_loader import load_boundary_geojson
from ingestion.osm_collector import (
    build_overpass_query,
    fetch_overpass,
    overpass_to_geojson,
    save_json,
)
from preprocessing.facility_cleaner import (
    clean_facility_geojson,
    facilities_to_csv,
)
from preprocessing.geometry_validator import point_in_geometry
from preprocessing.population_cleaner import clean_district_population


def validate_boundary_geometry(payload: dict) -> None:
    features = (
        payload["features"]
        if payload.get("type") == "FeatureCollection"
        else [payload]
    )
    for feature in features:
        geometry = feature.get("geometry") or {}
        if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError("Boundary features must use Polygon or MultiPolygon")
        if not point_in_geometry(0.0, 0.0, geometry) and geometry.get("coordinates"):
            # Empty or invalid boundary rings are handled below.
            pass
        coordinates = geometry.get("coordinates")
        if not coordinates:
            raise ValueError("Boundary geometry contains no coordinates")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="NearMe Index Phase 3 data preparation")
    parser.add_argument("--facilities", type=Path)
    parser.add_argument("--population", type=Path)
    parser.add_argument("--boundary", type=Path)
    parser.add_argument(
        "--collect-osm",
        action="store_true",
        help="Collect facilities from Overpass instead of only processing local GeoJSON",
    )
    parser.add_argument(
        "--bbox",
        help="Overpass bbox as south,west,north,east",
    )
    parser.add_argument(
        "--categories",
        default="hospital,school,bank",
        help="Comma-separated OSM categories",
    )
    parser.add_argument("--district", default="Dharwad")
    parser.add_argument("--collection-date", default=date.today().isoformat())
    return parser.parse_args()


def parse_bbox(value: str | None) -> tuple[float, float, float, float]:
    if not value:
        raise ValueError("--bbox is required with --collect-osm")
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 4:
        raise ValueError("--bbox must contain south,west,north,east")
    try:
        bbox = tuple(float(part) for part in parts)
    except ValueError as exc:
        raise ValueError("--bbox values must be numeric") from exc
    south, west, north, east = bbox
    if not (-90 <= south < north <= 90 and -180 <= west < east <= 180):
        raise ValueError("--bbox bounds are invalid")
    return bbox


def main() -> int:
    args = parse_args()
    settings = load_settings()
    logger = configure_logging(settings)

    try:
        raw_directory = settings.project_root / "data" / "raw"
        staging_directory = settings.project_root / "data" / "staging"
        raw_directory.mkdir(parents=True, exist_ok=True)
        staging_directory.mkdir(parents=True, exist_ok=True)

        if args.collect_osm:
            bbox = parse_bbox(args.bbox)
            categories = [
                category.strip()
                for category in args.categories.split(",")
                if category.strip()
            ]
            build_overpass_query(bbox, categories)
            payload = fetch_overpass(bbox, categories, logger=logger)
            raw_path = raw_directory / f"osm_{args.district.lower()}_{args.collection_date}.json"
            save_json(payload, raw_path)
            geojson = overpass_to_geojson(payload, args.district, args.collection_date)
            facilities_path = staging_directory / f"facilities_{args.district.lower()}.geojson"
            save_json(geojson, facilities_path)
            args.facilities = facilities_path
            logger.info("Collected %s OSM elements", len(payload.get("elements", [])))

        if args.facilities:
            cleaned_path = staging_directory / "facilities_cleaned.geojson"
            cleaned = clean_facility_geojson(args.facilities, cleaned_path)
            facilities_to_csv(cleaned_path, staging_directory / "facilities_cleaned.csv")
            logger.info("Cleaned %s facility features", len(cleaned["features"]))

        if args.population:
            cleaned_population = staging_directory / "district_population_cleaned.csv"
            rows = clean_district_population(args.population, cleaned_population)
            logger.info("Cleaned %s district population rows", len(rows))

        if args.boundary:
            boundary = load_boundary_geojson(args.boundary)
            validate_boundary_geometry(boundary)
            logger.info("Validated boundary: %s", args.boundary)

        if not any((args.facilities, args.population, args.boundary, args.collect_osm)):
            raise ValueError(
                "Provide --facilities, --population, --boundary, or --collect-osm"
            )
        logger.info("Phase 3 data preparation completed")
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        logger.error("Phase 3 data preparation failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
