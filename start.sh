# Tests
python -m pytest tests -q

# Spark processing
python spark/processing_pipeline.py

# Export processed Spark output
python scripts/export_processed.py

# Clustering and facility recommendations
python analytics/clustering.py \
  --input output/grid_accessibility.csv \
  --output output/grid_clusters.csv

python analytics/facility_placement.py \
  --input output/grid_accessibility.csv \
  --output output/facility_recommendations.csv

# Benchmark
python benchmarking/benchmark_runner.py \
  --facilities data/staging/facilities_cleaned.csv \
  --grids data/staging/grid_cells.csv \
  --output output/benchmark_report.json \
  --limit-grids 500

# Dashboard
python -m streamlit run dashboard/app.py

python scripts/verify_environment.py