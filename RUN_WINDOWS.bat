@echo off
setlocal
set "ROOT=%~dp0"
echo ASTROCARE AI / SITARAX local demo
set "BACKEND_PYTHON=%ROOT%.venv\Scripts\python.exe"
if not exist "%BACKEND_PYTHON%" set "BACKEND_PYTHON=%ROOT%backend\.venv\Scripts\python.exe"
if not exist "%BACKEND_PYTHON%" (
 echo Create Python environment first. See docs\UPGRADE_VERIFICATION.md
 pause
 exit /b 1
)
start "ASTROCARE FastAPI" /D "%ROOT%backend" "%BACKEND_PYTHON%" -m uvicorn app.main:app --reload
start "ASTROCARE Vite" /D "%ROOT%frontend" cmd /k npm run dev
echo Backend http://localhost:8000/docs
 echo Frontend http://localhost:5173
pause
