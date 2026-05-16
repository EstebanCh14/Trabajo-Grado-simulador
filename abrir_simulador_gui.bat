@echo off
REM Abre la interfaz grafica del simulador sin usar virtualenv
py "%~dp0simulador_transacciones.py" --gui %*
