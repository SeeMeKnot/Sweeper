@echo off
REM Minesweeper Analyzer Launcher
REM Launches the main application from the Sweeper root directory

echo ========================================
echo   Minesweeper Analyzer v2.0
echo   Learning-Enhanced Edition
echo ========================================
echo.

REM Change to the data directory
cd /d "%~dp0data"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from https://www.python.org/
    pause
    exit /b 1
)

REM Launch the application
echo Starting Minesweeper Analyzer...
echo.
python main.py

REM If the program exits with an error, pause to see the error message
if errorlevel 1 (
    echo.
    echo ========================================
    echo   Application exited with an error
    echo ========================================
    pause
)
