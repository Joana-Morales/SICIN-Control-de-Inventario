@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo ==============================================
echo       LILASTOCK - INVENTARIO PASTEL
echo ==============================================
echo.
where py >nul 2>&1
if not errorlevel 1 (
    py main.py
) else (
    python main.py
)
if errorlevel 1 (
    echo.
    echo No se pudo iniciar la aplicacion.
    echo Verifica tu instalacion de Python con Tkinter.
    pause
)
endlocal
