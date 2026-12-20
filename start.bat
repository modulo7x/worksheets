@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Setting up a virtual environment...
    py -3 -m venv .venv 2>nul || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Could not create a virtual environment. Is Python 3 installed?
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo Failed to install the requirements.
    pause
    exit /b 1
)

if not exist "static\mathjax\tex-svg.js" (
    echo Downloading a local copy of MathJax - needs internet, first run only...
    ".venv\Scripts\python.exe" fetch_mathjax.py
)

echo Starting the worksheet app at http://127.0.0.1:5000 - close this window to stop it.
".venv\Scripts\python.exe" app.py
pause
