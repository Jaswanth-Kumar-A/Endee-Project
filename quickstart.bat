@echo off
REM Quick Start Script for RAG Agent System (Windows)

echo ==================================
echo RAG Agent System - Quick Start
echo ==================================

REM Check Python version
echo.
echo [1/5] Checking Python version...
python --version
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.10+
    exit /b 1
)
echo OK

REM Create virtual environment
echo.
echo [2/5] Setting up virtual environment...
if not exist "venv" (
    python -m venv venv
    echo OK - Virtual environment created
) else (
    echo OK - Virtual environment already exists
)

REM Activate virtual environment
echo.
echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment
    exit /b 1
)
echo OK

REM Install dependencies
echo.
echo [4/5] Installing dependencies...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    exit /b 1
)
echo OK

REM Create data directories
echo.
echo [5/5] Creating data directories...
if not exist "data\documents" mkdir data\documents
if not exist "data\temp_uploads" mkdir data\temp_uploads
echo OK

echo.
echo ==================================
echo Setup Complete!
echo ==================================
echo.
echo Next steps:
echo.
echo 1. Start Ollama (if using local LLM):
echo    ollama serve
echo.
echo 2. In another terminal, start the API:
echo    python api\main.py
echo.
echo 3. In another terminal, start the UI (optional):
echo    streamlit run ui\app.py
echo.
echo 4. Upload documents and start querying!
echo.
pause
