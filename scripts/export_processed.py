import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pyspark.sql import SparkSession

from config.spark_config import build_spark_conf
from config.settings import load_settings


settings = load_settings()
conf = build_spark_conf(settings)
spark = SparkSession.builder.config(conf=conf).getOrCreate()
source = PROJECT_ROOT / "output" / "processed" / "grid_accessibility"
destination = PROJECT_ROOT / "output" / "grid_accessibility.csv"
frame = spark.read.parquet(str(source))
frame.coalesce(1).write.mode("overwrite").option("header", True).csv(
    str(destination) + ".parts"
)
spark.stop()
part = next((destination.parent / (destination.name + ".parts")).glob("part-*.csv"))
part.replace(destination)
