@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   NoteNest - Campus Notes Management System
echo ============================================
where py >nul 2>nul
if %errorlevel%==0 (set PYTHON=py) else (set PYTHON=python)
if not exist .venv\Scripts\python.exe (
  echo Creating Python virtual environment...
  %PYTHON% -m venv .venv
  if errorlevel 1 goto error
)
echo Installing project dependencies...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
echo.
echo Starting NoteNest at http://127.0.0.1:5000
start "NoteNest" http://127.0.0.1:5000
.venv\Scripts\python.exe app.py
goto end
:error
echo.
echo Setup failed. Check that Python 3.10+ is installed and that you have internet access for the first dependency install.
pause
:end
endlocal
