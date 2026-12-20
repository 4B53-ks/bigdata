# NearMe Index - Complete Project Explanation

## 1. Introduction

NearMe Index is a Big Data analytics project for measuring access to hospitals,
schools and banks. It generates an approximately 1 km study grid, finds nearest
facilities with Spark, calculates distances and accessibility, and provides Hive
analytics, clustering, facility recommendations and local benchmarking.

Real OSM facility data can be loaded; no real Census or gridded population data
is fabricated. The default `district_population_sample.csv` is synthetic and
explicitly labeled for pipeline demonstration only.

## 2. Architecture

```mermaid
flowchart LR
  A[Local/OSM/Census/Boundary inputs] --> B[Validation and staging]
  B --> C[Grid generation]
  C --> D[PySpark spatial processing]
  D --> E[Processed Parquet]
  E --> F[Hive external tables]
  E --> G[Clustering and placement]
  E --> H[Dashboard]
  D -. optional .-> I[HDFS]
```

## 3. Technologies

- Hadoop/HDFS: distributed storage integration, when a reachable NameNode exists.
- Spark/PySpark: distributed DataFrame processing and Parquet output.
- Hive: SQL external-table and analytical SQL layer.
- Parquet: partitionable columnar storage.
- Python: data loading, cleaning and supporting analytics.
- scikit-learn: KMeans and standardization.
- Streamlit: dashboard presentation.

## 4. Project folders

`ingestion` loads OSM, population and boundaries. `preprocessing` cleans and
validates. `grid` generates the local supporting grid. `spark` performs
DataFrame processing. `storage` contains HDFS and Parquet interfaces. `hive`
contains SQL. `analytics` performs clustering and placement. `benchmarking`
contains comparisons. `dashboard` presents results.

## 5. Data and limitations

Facilities in `data/staging/facilities_cleaned.csv` are OSM-derived and include
source/provenance fields. Population distribution in the pipeline is an even
district-total estimate only when a population source is supplied. It must not
be represented as accurate gridded population. The default study bounding box is
configurable and not an authoritative Dharwad boundary.

## 6. HDFS

The local pipeline uses `file:///` explicitly. HDFS is only enabled with
`NEARME_HDFS_ENABLED=true` and a confirmed reachable endpoint. The active installed
configuration contains `hdfs://0.0.0.0:19000`; this is not treated as a validated
client endpoint.

`storage/hdfs_manager.py` provides mkdir, upload, download, list and existence
operations. No installed Hadoop or Hive configuration is overwritten.

## 7. Grid generation

The grid uses 1 km latitude and longitude steps in the configured bounding box.
The longitude step compensates for latitude. This is a practical local
approximation rather than a full projected/clip implementation. It is not
clipped to an authoritative district polygon.

## 8. Spatial bucketing

Facilities and grids are assigned 0.1 degree buckets. Adjacent bucket offsets
are considered to reduce full cross joins. Haversine is then calculated for
bucket candidates. A cross-join-free exact candidate validation remains important
for edge cases and missing buckets.

## 9. Haversine

For latitudes $\phi_1,\phi_2$ and longitude difference $\Delta\lambda$:

$$
a=\sin^2((\phi_2-\phi_1)/2)+
\cos\phi_1\cos\phi_2\sin^2(\Delta\lambda/2)
$$

$$
d=2R\arcsin(\sqrt{a}),\quad R=6371.0088\ km
$$

## 10. Spark processing

The pipeline reads CSV staging data, generates grid rows, creates Spark
DataFrames, buckets facilities/grids, joins candidates, computes Haversine,
finds nearest category facilities and writes partitioned Parquet. Local execution
is single-machine and must not be described as a cluster benchmark.

Spark concepts visible in the implementation include lazy transformations,
actions, joins, aggregations, repartitionable partitions and Parquet partition
columns. The pipeline is compatible with later distributed input when Spark is
configured with a valid HDFS URI.

## 11. Hive

`hive/create_tables.sql` creates an external partitioned table over
`/nearme_index/processed/grid_accessibility`. `hive/accessibility_queries.sql`
contains averages, CASE categorization, underserved population, window-ready
worst-grid analysis and aggregate summaries. Actual table location and Hive
metastore must match the deployed cluster.

## 12. Accessibility

The current demonstration score is:

$$
S=\max(0,100-\min(100,d_h+d_s+d_b))
$$

This is a transparent project formula, not a claim of a standardized accessibility
index. A grid is marked underserved in the current pipeline if its greatest
category distance exceeds 5 km.

Population-weighted underserved population is represented from supplied district
population estimates distributed across grid cells. It is not verified
cell-level population.

## 13. KMeans

The clustering module standardizes hospital, school, bank and population features,
runs KMeans and reports silhouette score and cluster labels derived from
underserved ratio and average distance.

## 14. Greedy placement

The placement module ranks underserved candidates and removes grids covered
within the configured radius, preventing duplicate counting in the greedy
selection loop. It is a practical demonstration, not a provably optimal
facility-location solution.

Worked example: if candidate A covers 100 additional people and candidate B
within A's radius covers 60 new people, select A first and count only B's
additional uncovered people.

## 15. Benchmarking

The benchmark measures naive cross-join and bucketed Spark runs on identical
input limits, candidate comparisons and output rows. The latest available local
run used 500 grids and 462 facilities. It reported 231,000 naive candidate
comparisons and 192 bucketed output rows versus 500 naive rows, so **bucket
coverage was not validated as equal and should not be presented as successful
optimization**. This mismatch is an implementation limitation requiring exact
candidate-coverage correction.

## 16. Dashboard

The Streamlit dashboard uses exported pipeline output only. Pages cover overview,
map, district analytics, service deserts and recommendations. It does not display
hardcoded analytical statistics.

## 17. Execution

```cmd
python -m pytest tests -q
python spark\processing_pipeline.py
python scripts\export_processed.py
scripts\run_advanced_analytics.cmd
scripts\run_benchmark.cmd
scripts\run_dashboard.cmd
```

HDFS/Hive:

```cmd
scripts\verify_environment.cmd
scripts\run_hive.cmd
```

Run Hive/HDFS only after endpoints and metastore are verified.

## 18. Tests

Tests cover configuration, OSM query construction, facility cleaning,
duplicates, coordinates, polygon inclusion, population loading, Haversine,
grid generation and facility recommendation. Generated real analytical
HDFS/Hive success must not be claimed until services are verified.

## 19. Limitations

- HDFS endpoint `0.0.0.0` is unresolved.
- Boundary/1 km grid clipping is approximated and not authoritative.
- Local Spark benchmark is single-machine.
- Live Hive external-table execution is not verified.
- Dashboard dependencies may require installation.
- Spatial-bucket benchmark coverage requires correction.

## 20. Future improvements

Use a projected CRS and authoritative boundary polygon, GeoParquet or WKT,
gridded population, robust spatial join libraries, exact nearest-neighbor
validation, HDFS integration tests and a reachable Hive metastore.
