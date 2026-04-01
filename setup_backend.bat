@echo off
echo Setting up clean Python backend environment...
echo.

REM Step 1: Remove old venv if exists
if exist backend\venv (
    echo Removing old backend\venv...
    rmdir /s /q backend\venv
)

REM Step 2: Create fresh venv
echo Creating new backend\venv...
python -m venv backend\venv

REM Step 3: Activate venv and install dependencies
echo Activating venv and installing dependencies...
call backend\venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements_fixed.txt

echo.
echo ✅ Backend environment setup complete!
echo.
echo To run the server:
echo call backend\venv\Scripts\activate.bat
echo cd backend
echo uvicorn main:app --host 0.0.0.0 --port 8000 --reload
echo.
pause

