@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto dependencies
echo Creating a private Python environment for PNEC AI...
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 -m venv .venv
    if not errorlevel 1 goto dependencies
)
python -m venv .venv
if errorlevel 1 goto fail
:dependencies
if exist ".venv\pnec-ready-v3" goto run
echo Installing project packages. Internet is needed for this first step.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto fail
echo ready>".venv\pnec-ready-v3"
:run
echo Opening PNEC AI. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo Setup or launch failed. Use 64-bit Python 3.12 and check the first error above.
echo See README.md for manual setup and the lightweight terminal option.
pause
exit /b 1
