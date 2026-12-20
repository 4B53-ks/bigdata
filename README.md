# NearMe Index

NearMe Index is a university Big Data Analytics project for studying accessibility to
essential facilities. The implementation is being developed incrementally according
to the project master prompt.

## Phase 1 scope

This repository currently contains:

- project initialization;
- a Windows-compatible environment verification script;
- the initial project layout.

No Hadoop, Hive, Java, Python, or Spark configuration is changed by this phase.

## Environment verification

Run:

```cmd
scripts\verify_environment.cmd
```

The verifier reports required tools, environment variables, Spark/PySpark versions,
and HDFS connectivity. A warning is not necessarily a failure: for example,
`fs.defaultFS` should normally use a reachable name or address rather than
`0.0.0.0` for a client connection.

## Current known environment finding

The installed Hadoop configuration has:

```xml
<name>fs.defaultFS</name>
<value>hdfs://0.0.0.0:19000</value>
```

`0.0.0.0` is appropriate for some listening/binding contexts, but it is not a
reliable client endpoint. The Phase 1 HDFS check can therefore fail even when
Hadoop is otherwise installed. Proposed changes must be made only after confirming
the active NameNode binding and cluster/Docker/VM setup.

## Incremental phases

Implementation proceeds from environment verification through data, HDFS, Spark,
Hive, analytics, benchmarking, dashboard, testing, and documentation. Later phases
will introduce executable modules for each responsibility.

## Phase 2: structure and configuration

Run configuration tests:

```cmd
scripts\verify_phase2.cmd
```

Run a local Spark compatibility check:

```cmd
scripts\run_local_spark_check.cmd
```

Application settings are in `config/settings.py` and Spark settings are in
`config/spark_config.py`. Override defaults without changing Hadoop or Hive
configuration:

```cmd
set NEARME_HDFS_URI=hdfs://your-reachable-namenode:19000
set NEARME_DISTRICT=Dharwad
set NEARME_SPARK_MASTER=local[*]
```

The default HDFS URI is `hdfs://localhost:19000` and is an application fallback,
not a verified cluster endpoint. Replace it with the active, reachable NameNode
address after HDFS connectivity is diagnosed.

The Dharwad bounding box is a configurable working area, not an authoritative
district boundary. Phase 3 or 4 should load and validate an official boundary
before analytical grid generation. Existing Hadoop `core-site.xml` and Hive
configuration are not modified by this project.

## Complete local pipeline

Run the Spark pipeline:

```cmd
python spark\processing_pipeline.py
```

Export processed Parquet to CSV for supporting analytics:

```cmd
python scripts\export_processed.py
```

Run clustering and facility recommendations:

```cmd
scripts\run_advanced_analytics.cmd
```

Run the local benchmark:

```cmd
scripts\run_benchmark.cmd
```

Launch the dashboard (after installing dashboard dependencies):

```cmd
scripts\run_dashboard.cmd
```

Hive SQL is in `hive\create_tables.sql` and `hive\accessibility_queries.sql`.
The installed Hive/HDFS integration should be used only after the active,
reachable NameNode and Hive metastore are verified.

## Phase 3: data collection and preprocessing

Phase 3 processes local facility GeoJSON and district population CSV files without
requiring a live API or HDFS. It can also collect OSM facilities through Overpass.

Required facility GeoJSON format:

- a `FeatureCollection` of `Point` features;
- properties: `facility_id`, `category`, `source`, `district`, and optionally `name`;
- supported categories: `hospital`, `clinic`, `school`, `bank`.

Required population CSV columns:

```text
district,population,source,year
```

Population is treated as source-provided district data. The project does not infer
individual 1 km cell populations or present district totals as cell-accurate values.

Run offline preparation:

```cmd
scripts\prepare_phase3.cmd --facilities C:\path\facilities.geojson ^
  --population C:\path\population.csv ^
  --boundary C:\path\boundary.geojson
```

Collect live OSM facilities and process them:

```cmd
scripts\prepare_phase3.cmd --collect-osm ^
  --bbox 15.0,74.0,16.0,75.0 ^
  --district Dharwad ^
  --categories hospital,school,bank
```

Outputs are written to `data\staging`; raw Overpass responses are written to
`data\raw`. Do not add real facilities or population figures unless their source,
license, attribution, and collection date are documented.
