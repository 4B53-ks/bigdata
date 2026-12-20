@echo off
setlocal
cd /d "%~dp0.."
python "%~dp0prepare_phase3.py" %*
exit /b %ERRORLEVEL%
