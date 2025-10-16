@echo off
REM Build script for Minesweeper Analyzer standalone executable
REM This creates a portable .exe that can run on any Windows machine

echo ========================================
echo   Minesweeper Analyzer - Build Script
echo ========================================
echo.

REM Change to the data directory
cd /d "%~dp0"

REM Check if PyInstaller is installed
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo ERROR: PyInstaller is not installed
    echo Installing PyInstaller...
    pip install pyinstaller
    if errorlevel 1 (
        echo Failed to install PyInstaller
        pause
        exit /b 1
    )
)

echo Step 1: Cleaning old build files...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo    - Cleaned build/ and dist/ directories
echo.

echo Step 2: Building executable (this may take 5-15 minutes)...
echo    - Analyzing dependencies...
echo    - Collecting data files...
echo    - Bundling Python packages...
echo    - This will create a ~500MB-1GB executable
echo.

pyinstaller --clean minesweeper_analyzer.spec

if errorlevel 1 (
    echo.
    echo ========================================
    echo   BUILD FAILED
    echo ========================================
    echo Check the error messages above
    pause
    exit /b 1
)

echo.
echo ========================================
echo   BUILD SUCCESSFUL!
echo ========================================
echo.
echo Executable location: dist\MinesweeperAnalyzer\
echo Main executable: dist\MinesweeperAnalyzer\MinesweeperAnalyzer.exe
echo.
echo The entire dist\MinesweeperAnalyzer\ folder is portable
echo Copy it to any Windows machine and run MinesweeperAnalyzer.exe
echo.
echo Size information:
dir "dist\MinesweeperAnalyzer\MinesweeperAnalyzer.exe" | find "MinesweeperAnalyzer.exe"
echo.

pause
