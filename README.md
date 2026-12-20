# NearMe Index

NearMe Index is a Python and Apache Spark project that estimates access to
essential facilities in a study area. It generates a 1 km analysis grid,
calculates distances to the nearest hospital, school, and bank, produces an
accessibility score, and supports clustering, facility recommendations,
benchmarking, and dashboard visualization.

The repository is primarily designed for Windows and includes Command Prompt
helpers and sample/local data for running and testing the project.

## Project workflow

1. Prepare and clean facility and population data.
2. Generate a grid for the configured study area.
3. Use Spark/PySpark to calculate nearest-facility distances.
4. Export processed grid results to CSV.
5. Run clustering and facility-placement analysis.
6. View results in the Streamlit dashboard.

## Repository layout

- `ingestion/` - boundary, population, and OpenStreetMap data loaders.
- `preprocessing/` - cleaning and geometry validation.
- `grid/` - study-area grid generation.
- `spark/` - PySpark processing pipeline.
- `analytics/` - clustering and facility recommendations.
- `benchmarking/` - local performance benchmarking.
- `dashboard/` - Streamlit dashboard.
- `storage/` - HDFS and Parquet helpers.
- `hive/` - Hive table and query examples.
- `data/` - raw, staging, and sample data.
- `output/` - generated reports and analysis results.
- `scripts/` - Windows and Python project helpers.
- `tests/` - automated tests.

## Requirements

- Windows Command Prompt
- Python 3 with `pip`
- Java (required by Spark)
- Git (optional)

Hadoop and Hive are optional for the local pipeline. They are only needed when
working with HDFS or Hive integration.

Install Python dependencies:

```cmd
python -m pip install -r requirements.txt
```

If Java or Spark is not detected, install/configure it and verify `java`,
`python`, and (for Hadoop/Hive use) `hadoop`, `hdfs`, and `hive` on `PATH`.

## Quick start

From the project root:

```cmd
python -m pip install -r requirements.txt
python -m pytest tests -q
python spark\processing_pipeline.py
python scripts\export_processed.py
scripts\run_advanced_analytics.cmd
scripts\run_dashboard.cmd
```

The Spark pipeline writes partitioned Parquet under `output\processed`.
`export_processed.py` creates `output\grid_accessibility.csv`, which the
analytics scripts and dashboard use.

Open the Streamlit address printed in the terminal (normally
`http://localhost:8501`) after starting the dashboard.

## Data preparation

Sample data is included in `data\sample` and `data\staging`. To prepare your own
data with the offline/preparation helper:

```cmd
scripts\prepare_phase3.cmd --facilities C:\path\facilities.geojson ^
  --population C:\path\population.csv ^
  --boundary C:\path\boundary.geojson
```

Facility GeoJSON must be a `FeatureCollection` containing `Point` features.
Facility properties should include `facility_id`, `category`, `source`,
`district`, and optionally `name`. The supported categories are `hospital`,
`clinic`, `school`, and `bank`.

Population CSV input should contain:

```text
district,population,source,year
```

To collect OpenStreetMap facilities from Overpass:

```cmd
scripts\prepare_phase3.cmd --collect-osm ^
  --bbox 15.0,74.0,16.0,75.0 ^
  --district Dharwad ^
  --categories hospital,school,bank
```

Raw responses are stored in `data\raw` and prepared outputs in `data\staging`.
Document the source, license, attribution, and collection date for any real-world
data added to the project.

## Windows helpers

The repository provides these Command Prompt helpers:

```text
scripts\verify_environment.cmd       Check installed tools and environment
scripts\verify_phase2.cmd            Run configuration checks
scripts\run_local_spark_check.cmd    Check local Spark/PySpark compatibility
scripts\prepare_phase3.cmd           Prepare or collect input data
scripts\run_pipeline.cmd             Run preparation and the local pipeline
scripts\run_advanced_analytics.cmd   Run clustering and recommendations
scripts\run_benchmark.cmd            Run the local benchmark
scripts\run_dashboard.cmd            Start the dashboard
scripts\run_hive.cmd                 Run the Hive helper
```

Run `scripts\verify_environment.cmd` when diagnosing Java, Hadoop, HDFS, PySpark,
or Hive setup.

## Configuration

Application settings are in `config\settings.py`. Defaults can be overridden
with environment variables, for example:

```cmd
set NEARME_HDFS_URI=hdfs://your-reachable-namenode:19000
set NEARME_DISTRICT=Dharwad
set NEARME_SPARK_MASTER=local[*]
set NEARME_GRID_CELL_SIZE_METERS=1000
```

The default HDFS URI is `hdfs://localhost:19000`; it is an application fallback,
not an assertion that a local NameNode is running or reachable. HDFS is disabled
for the default local pipeline unless integration is explicitly enabled.

The default Dharwad bounding box is a configurable working area, not an
authoritative district boundary. Use a validated official boundary for final
district analysis.

## Tests

Run the full test suite:

```cmd
python -m pytest tests -q
```

## HDFS and Hive

HDFS and Hive SQL are optional. Review `hive\create_tables.sql` and
`hive\accessibility_queries.sql` for examples of external integration.

Before using cluster storage or Hive:

- Confirm the active, reachable NameNode address.
- Confirm HDFS paths and permissions.
- Confirm Hive metastore connectivity.
- Do not assume `0.0.0.0` is a usable client endpoint.

The project does not modify Hadoop `core-site.xml` or Hive configuration.

## Notes and limitations

- Population totals are source-provided district values and are not
  1 km-grid-cell population estimates.
- The study-area boundary and any bounding box should be validated before
  publication or policy use.
- Distances and accessibility scores depend on input facility coverage and
  are not travel-time estimates.
- Live Overpass collection requires network access and may be subject to
  service availability and usage policies.
- HDFS/Hive integration depends on the local or cluster environment and is
  separate from the default local pipeline.

## Additional documentation

- `docs\NearMe_Index_Complete_Project_Explanation.md`
- `docs\NearMe_Index_Viva_Questions.md`
