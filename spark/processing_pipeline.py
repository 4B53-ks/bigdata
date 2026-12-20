import argparse
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from config.settings import load_settings
from config.spark_config import build_spark_conf
from config.logging_config import configure_logging
from grid.grid_generator import generate_grid


def haversine_expression(grid_lat, grid_lon, facility_lat, facility_lon):
    return (
        6371.0088
        * 2
        * F.asin(
            F.sqrt(
                F.pow(F.sin(F.radians(facility_lat - grid_lat) / 2), 2)
                + F.cos(F.radians(grid_lat))
                * F.cos(F.radians(facility_lat))
                * F.pow(F.sin(F.radians(facility_lon - grid_lon) / 2), 2)
            )
        )
    )


def run_pipeline(settings, logger, facilities_csv: Path, population_csv: Path):
    conf = build_spark_conf(settings)
    spark = SparkSession.builder.config(conf=conf).getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    output_directory = settings.project_root / "output"
    output_directory.mkdir(parents=True, exist_ok=True)
    grid_frame = generate_grid(settings, population_csv)
    grid_path = settings.project_root / "data" / "staging" / "grid_cells.csv"
    grid_frame.to_csv(grid_path, index=False)

    facilities = (
        spark.read.option("header", True)
        .option("inferSchema", True)
        .csv(str(facilities_csv))
        .select(
            F.col("facility_id"),
            F.lower(F.col("category")).alias("category"),
            F.col("latitude").cast("double").alias("facility_latitude"),
            F.col("longitude").cast("double").alias("facility_longitude"),
        )
        .where(
            F.col("category").isin("hospital", "school", "bank")
            & F.col("facility_latitude").isNotNull()
            & F.col("facility_longitude").isNotNull()
        )
        .cache()
    )

    grids = (
        spark.read.option("header", True)
        .option("inferSchema", True)
        .csv(str(grid_path))
        .withColumn("grid_latitude", F.col("latitude").cast("double"))
        .withColumn("grid_longitude", F.col("longitude").cast("double"))
        .withColumn(
            "bucket_lat",
            F.floor(F.col("grid_latitude") / F.lit(0.1)).cast("int"),
        )
        .withColumn(
            "bucket_lon",
            F.floor(F.col("grid_longitude") / F.lit(0.1)).cast("int"),
        )
        .cache()
    )

    facilities = facilities.withColumn(
        "bucket_lat",
        F.floor(F.col("facility_latitude") / F.lit(0.1)).cast("int"),
    ).withColumn(
        "bucket_lon",
        F.floor(F.col("facility_longitude") / F.lit(0.1)).cast("int"),
    )
    facility_buckets = []
    for lat_offset in (-1, 0, 1):
        for lon_offset in (-1, 0, 1):
            facility_buckets.append(
                facilities
                .withColumn("bucket_lat", F.col("bucket_lat") - F.lit(lat_offset))
                .withColumn("bucket_lon", F.col("bucket_lon") - F.lit(lon_offset))
                .withColumn("search_lat_offset", F.lit(lat_offset))
                .withColumn("search_lon_offset", F.lit(lon_offset))
            )

    candidate_facilities = (
        spark.createDataFrame([], facilities.schema)
        if not facility_buckets
        else None
    )
    candidates = None
    for bucket in facility_buckets:
        candidates = bucket if candidates is None else candidates.unionByName(bucket)

    candidate_matches = (
        grids.join(
            candidates,
            (grids.bucket_lat == candidates.bucket_lat)
            & (grids.bucket_lon == candidates.bucket_lon),
            "inner",
        )
        .withColumn(
            "distance_km",
            haversine_expression(
                F.col("grid_latitude"),
                F.col("grid_longitude"),
                F.col("facility_latitude"),
                F.col("facility_longitude"),
            ),
        )
    )

    nearest = (
        candidate_matches
        .withColumn(
            "_rank",
            F.row_number().over(
                __import__("pyspark").sql.Window.partitionBy(
                    "grid_id", "category"
                ).orderBy(F.col("distance_km").asc())
            ),
        )
        .where(F.col("_rank") == 1)
        .select(
            "grid_id",
            "category",
            "distance_km",
        )
    )

    nearest_pivot = (
        nearest.groupBy("grid_id")
        .pivot("category", ["hospital", "school", "bank"])
        .agg(F.min("distance_km"))
    )
    for category in ("hospital", "school", "bank"):
        if category not in nearest_pivot.columns:
            nearest_pivot = nearest_pivot.withColumn(category, F.lit(None).cast("double"))

    accessibility = (
        grids.dropDuplicates(["grid_id"])
        .join(nearest_pivot, "grid_id", "left")
        .withColumn(
            "hospital_distance_km",
            F.coalesce(F.col("hospital"), F.lit(9999.0)),
        )
        .withColumn(
            "school_distance_km",
            F.coalesce(F.col("school"), F.lit(9999.0)),
        )
        .withColumn(
            "bank_distance_km",
            F.coalesce(F.col("bank"), F.lit(9999.0)),
        )
        .withColumn(
            "accessibility_score",
            F.lit(100.0)
            - F.least(
                F.lit(100.0),
                (
                    F.col("hospital_distance_km")
                    + F.col("school_distance_km")
                    + F.col("bank_distance_km")
                ),
            ),
        )
        .withColumn(
            "underserved",
            F.when(
                F.greatest(
                    "hospital_distance_km",
                    "school_distance_km",
                    "bank_distance_km",
                )
                > F.lit(5.0),
                F.lit(1),
            ).otherwise(F.lit(0)),
        )
        .select(
            "grid_id",
            "row_index",
            "column_index",
            "grid_latitude",
            "grid_longitude",
            "population",
            "hospital_distance_km",
            "school_distance_km",
            "bank_distance_km",
            "accessibility_score",
            "underserved",
        )
    )

    processed_path = output_directory / "processed" / "grid_accessibility"
    accessibility.write.mode("overwrite").partitionBy("underserved").parquet(
        str(processed_path)
    )
    logger.info(
        "Processed %s grid rows; wrote %s",
        accessibility.count(),
        processed_path,
    )
    spark.stop()
    return processed_path


def parse_args():
    parser = argparse.ArgumentParser(description="NearMe Index Spark processing")
    parser.add_argument(
        "--facilities",
        type=Path,
        default=PROJECT_ROOT / "data" / "staging" / "facilities_cleaned.csv",
    )
    parser.add_argument(
        "--population",
        type=Path,
        default=PROJECT_ROOT / "data" / "sample" / "district_population_sample.csv",
    )
    return parser


if __name__ == "__main__":
    args = parse_args().parse_args()
    settings = load_settings()
    logger = configure_logging(settings)
    try:
        run_pipeline(settings, logger, args.facilities, args.population)
    except Exception as exc:
        logger.exception("Spark pipeline failed: %s", exc)
        raise
