@echo off
setlocal
cd /d "%~dp0.."
if not defined HIVE_HOME (
  echo HIVE_HOME is not set.
  exit /b 1
)
call "%HIVE_HOME%\bin\hive.cmd" -f "%CD%\hive\create_tables.sql"
if errorlevel 1 exit /b %errorlevel%
call "%HIVE_HOME%\bin\hive.cmd" -f "%CD%\hive\accessibility_queries.sql"
exit /b %errorlevel%
