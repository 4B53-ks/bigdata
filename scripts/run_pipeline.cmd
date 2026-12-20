@echo off
setlocal
cd /d "%~dp0.."
python "%~dp0prepare_phase3.py" --facilities data\staging\facilities_cleaned.geojson --population data\sample\district_population_sample.csv
if errorlevel 1 exit /b %errorlevel%
python "%~dp0..\spark\processing_pipeline.py"
if errorlevel 1 exit /b %errorlevel%
python "%~dp0export_processed.py"
exit /b %errorlevel%
