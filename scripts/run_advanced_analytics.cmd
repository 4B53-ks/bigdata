@echo off
setlocal
cd /d "%~dp0.."
python analytics\clustering.py --input output\grid_accessibility.csv --output output\grid_clusters.csv
if errorlevel 1 exit /b %errorlevel%
python analytics\facility_placement.py --input output\grid_accessibility.csv --output output\facility_recommendations.csv
exit /b %errorlevel%
