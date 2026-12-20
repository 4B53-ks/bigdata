@echo off
setlocal
python "%~dp0verify_environment.py"
exit /b %ERRORLEVEL%
