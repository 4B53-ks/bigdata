CREATE DATABASE IF NOT EXISTS nearme_index;
USE nearme_index;

CREATE EXTERNAL TABLE IF NOT EXISTS grid_accessibility (
  grid_id STRING,
  row_index INT,
  column_index INT,
  grid_latitude DOUBLE,
  grid_longitude DOUBLE,
  population DOUBLE,
  hospital_distance_km DOUBLE,
  school_distance_km DOUBLE,
  bank_distance_km DOUBLE,
  accessibility_score DOUBLE
)
PARTITIONED BY (underserved INT)
STORED AS PARQUET
LOCATION '/nearme_index/processed/grid_accessibility';

MSCK REPAIR TABLE grid_accessibility;
