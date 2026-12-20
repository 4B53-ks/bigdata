@echo off
setlocal
cd /d "%~dp0.."
python -m pytest tests/test_phase2_config.py -q
exit /b %ERRORLEVEL%
