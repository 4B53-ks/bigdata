import argparse
import json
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


EARTH_RADIUS_KM = 6371.0088


def distance_expression(glat, glon, flat, flon):
    glat = F.col(glat) if isinstance(glat, str) else glat
    glon = F.col(glon) if isinstance(glon, str) else glon
    flat = F.col(flat) if isinstance(flat, str) else flat
    flon = F.col(flon) if isinstance(flon, str) else flon
    return (
        EARTH_RADIUS_KM
        * 2
        * F.asin(
            F.sqrt(
                F.pow(F.sin(F.radians(flat - glat) / 2), 2)
                + F.cos(F.radians(glat))
                * F.cos(F.radians(flat))
                * F.pow(F.sin(F.radians(flon - glon) / 2), 2)
            )
        )
    )


def run_benchmark(
    facilities_csv: Path,
    grids_csv: Path,
    output: Path,
    limit_grids: int = 500,
):
    settings = load_settings()
    spark = SparkSession.builder.config(conf=build_spark_conf(settings)).getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    facilities = (
        spark.read.option("header", True).option("inferSchema", True).csv(str(facilities_csv))
        .select(F.col("facility_id"), F.col("latitude").alias("facility_latitude"), F.col("longitude").alias("facility_longitude"))
    )
    grids = (
        spark.read.option("header", True).option("inferSchema", True).csv(str(grids_csv))
        .select("grid_id", F.col("latitude").alias("grid_latitude"), F.col("longitude").alias("grid_longitude"))
        .limit(limit_grids)
    )
    grid_count = grids.count()
    facility_count = facilities.count()

    start = time.perf_counter()
    naive = (
        grids.crossJoin(facilities)
        .withColumn("distance_km", distance_expression("grid_latitude", "grid_longitude", "facility_latitude", "facility_longitude"))
        .groupBy("grid_id").agg(F.min("distance_km").alias("distance_km"))
    )
    naive_count = naive.count()
    naive_seconds = time.perf_counter() - start

    start = time.perf_counter()
    grids_bucketed = grids.withColumn("bucket_lat", F.floor(F.col("grid_latitude") / 0.1).cast("int")).withColumn("bucket_lon", F.floor(F.col("grid_longitude") / 0.1).cast("int"))
    facilities_bucketed = facilities.withColumn("bucket_lat", F.floor(F.col("facility_latitude") / 0.1).cast("int")).withColumn("bucket_lon", F.floor(F.col("facility_longitude") / 0.1).cast("int"))
    bucket_parts = []
    for lat_offset in (-1, 0, 1):
        for lon_offset in (-1, 0, 1):
            bucket_parts.append(
                facilities_bucketed
                .withColumn("bucket_lat", F.col("bucket_lat") - lat_offset)
                .withColumn("bucket_lon", F.col("bucket_lon") - lon_offset)
            )
    candidates = bucket_parts[0]
    for part in bucket_parts[1:]:
        candidates = candidates.unionByName(part)
    optimized = (
        grids_bucketed.join(candidates, ["bucket_lat", "bucket_lon"], "inner")
        .withColumn("distance_km", distance_expression("grid_latitude", "grid_longitude", "facility_latitude", "facility_longitude"))
        .groupBy("grid_id").agg(F.min("distance_km").alias("distance_km"))
    )
    optimized_count = optimized.count()
    optimized_seconds = time.perf_counter() - start

    mismatches = naive.alias("n").join(
        optimized.alias("o"), F.col("n.grid_id") == F.col("o.grid_id")
    ).where(
        F.abs(F.col("n.distance_km") - F.col("o.distance_km")) > 0.0001
    )
    report = {
        "grid_count": grid_count,
        "facility_count": facility_count,
        "naive_seconds": naive_seconds,
        "optimized_seconds": optimized_seconds,
        "naive_output_rows": naive_count,
        "optimized_output_rows": optimized_count,
        "naive_candidate_comparisons": grid_count * facility_count,
        "spark_partitions": grids.rdd.getNumPartitions(),
        "output_mismatch_rows": mismatches.count(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    spark.stop()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--facilities", type=Path, required=True)
    parser.add_argument("--grids", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit-grids", type=int, default=500)
    args = parser.parse_args()
    print(json.dumps(run_benchmark(args.facilities, args.grids, args.output, args.limit_grids), indent=2))
