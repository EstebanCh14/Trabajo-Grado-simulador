@echo off
REM Ejecuta la aplicación en puerto 5001
py "%~dp0backend_app.py" --port 5001 %*
