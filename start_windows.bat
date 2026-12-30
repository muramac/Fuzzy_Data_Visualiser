@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
if exist "C:\Program Files\Python313\python.exe" (
  "C:\Program Files\Python313\python.exe" -m venv .venv
) else (
  py -3 -m venv .venv || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto fail
:deps
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import streamlit,plotly,pandas,psycopg,PIL" 2>nul || "%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.headless false --browser.gatherUsageStats false
if errorlevel 1 goto fail
exit /b
:fail
echo Check Python 3.12 or 3.13, network and the error message above.
pause
