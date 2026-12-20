@echo off
setlocal
cd /d "%~dp0.."
python -c "from pyspark.sql import SparkSession; spark=(SparkSession.builder.master('local[*]').appName('NearMeIndexPhase2').getOrCreate()); print('Spark', spark.version); print('rows', spark.range(3).count()); spark.stop()"
exit /b %ERRORLEVEL%
