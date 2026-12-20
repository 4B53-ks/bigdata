import logging
from pathlib import Path

from pyspark.sql import DataFrame


def write_partitioned_parquet(
    dataframe: DataFrame,
    destination: str,
    partition_columns: list[str] | None = None,
    logger: logging.Logger | None = None,
) -> None:
    writer = dataframe.write.mode("overwrite")
    if partition_columns:
        writer = writer.partitionBy(*partition_columns)
    writer.parquet(destination)
    if logger:
        logger.info("Wrote Parquet dataset to %s", destination)


def directory_size_bytes(path: str) -> int:
    location = Path(path)
    if not location.exists():
        return 0
    if location.is_file():
        return location.stat().st_size
    return sum(item.stat().st_size for item in location.rglob("*") if item.is_file())
