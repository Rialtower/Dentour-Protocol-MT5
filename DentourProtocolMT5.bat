@echo off
title Dentour Protocol MT5
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] No se encontro el entorno virtual ".venv" en esta carpeta.
    echo Asegurate de que DentourProtocolMT5.bat este junto a app.py.
    echo.
    pause
    exit /b 1
)

echo Iniciando Dentour Protocol MT5...
echo No cierres esta ventana mientras uses la aplicacion.
echo.

:: Abre el navegador automaticamente despues de 3 segundos
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000/welcome"

:: Inicia el servidor FastAPI usando el Python del entorno virtual
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000

echo.
echo El servidor se ha detenido.
pause