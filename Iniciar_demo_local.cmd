@echo off
setlocal
cd /d "%~dp0.demo_local\Video-G-G-modelo-v5" || (
  echo Ejecuta primero python preparar_panel.py desde la raiz del proyecto.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Crea el entorno .venv e instala los requisitos segun el README.
  pause
  exit /b 1
)
echo Panel de la demostracion: http://127.0.0.1:5087/
".venv\Scripts\python.exe" arrancar_demo.py --port 5087
if errorlevel 1 pause
