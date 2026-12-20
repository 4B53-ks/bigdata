@echo off
setlocal
cd /d "%~dp0.."
python benchmarking\benchmark_runner.py ^
  --facilities data\staging\facilities_cleaned.csv ^
  --grids data\staging\grid_cells.csv ^
  --output output\benchmark_report.json ^
  --limit-grids 500
exit /b %errorlevel%
