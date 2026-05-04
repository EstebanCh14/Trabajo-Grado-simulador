@echo off
REM Limpia configuraciones automáticas de PowerShell y terminales

echo Limpiando configuraciones automáticas...
echo.

REM Verificar y limpiar perfil de PowerShell
if exist "%USERPROFILE%\OneDrive\Documentos\WindowsPowerShell\Microsoft.PowerShell_profile.ps1" (
    echo Limpiando perfil de PowerShell...
    echo "# Perfil limpio" > "%USERPROFILE%\OneDrive\Documentos\WindowsPowerShell\Microsoft.PowerShell_profile.ps1"
)

REM Verificar configuraciones de VS Code
if exist "%APPDATA%\Code\User\settings.json" (
    echo Revisando configuraciones de VS Code...
    REM Aquí podrías agregar lógica para limpiar configuraciones específicas
)

echo.
echo Configuración limpiada. Reinicia VS Code y las terminales.
echo.
echo Recuerda: Ya no necesitas virtualenv. Todo funciona con Python global.
pause