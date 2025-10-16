# Building Standalone Executable

This document explains how to build a portable standalone executable of Minesweeper Analyzer that can run on any Windows machine without Python installation.

## Quick Build

From the `data/` directory, run:

```bash
cd data
build_executable.bat
```

This will create a standalone executable in `data/dist/MinesweeperAnalyzer/`

## Build Details

### What Gets Built

- **Executable**: `dist/MinesweeperAnalyzer/MinesweeperAnalyzer.exe` (43MB)
- **Total Size**: ~637MB (includes all dependencies)
- **Includes**:
  - All Python packages (OpenCV, NumPy, PyTorch, EasyOCR, etc.)
  - Training data (24 v3.json files)
  - Grid datasets (30 calibrated grids)
  - Configuration files
  - Learning data

### Distribution

The entire `dist/MinesweeperAnalyzer/` folder is portable:

1. Copy the folder to any Windows machine
2. Run `MinesweeperAnalyzer.exe`
3. No Python or dependencies required!

### Build Requirements

- Python 3.8+
- PyInstaller (`pip install pyinstaller`)
- All project dependencies installed

### Build Time

- First build: 10-15 minutes
- Subsequent builds: 5-10 minutes (with cache)

## Technical Details

### PyInstaller Spec File

The build is configured in `minesweeper_analyzer.spec`:

- **Mode**: One-folder (more reliable than one-file)
- **Console**: Enabled (to see error messages)
- **UPX Compression**: Enabled (reduces size)
- **Hidden Imports**: All modules explicitly listed
- **Data Files**: Training data, configs, datasets

### Known Issues

1. **OR-Tools Warning**: OR-Tools may not bundle correctly - this is optional for large constraint regions
2. **File Size**: ~637MB due to PyTorch/EasyOCR (~500MB of that)
3. **First Run**: May be slower as PyTorch initializes

### Reducing Size

To create a smaller executable (~100MB instead of 637MB):

1. Edit `requirements.txt` to remove EasyOCR and PyTorch
2. The app will still work, but without OCR digit recognition
3. Template matching and training data will handle tile classification

## Troubleshooting

### Build Fails

- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Clear old builds: Delete `build/` and `dist/` folders
- Run PyInstaller with verbose: `pyinstaller --log-level DEBUG minesweeper_analyzer.spec`

### Executable Won't Run

- Check Windows Defender/antivirus (may flag as suspicious)
- Run from command line to see error messages
- Ensure all files in the folder are intact (don't move just the .exe)

### Missing Training Data

- Training data should be in `_internal/training_data/`
- If missing, rebuild with `build_executable.bat`

## Alternative: Python Distribution

For smaller downloads, consider distributing source code with:

```bash
git clone https://github.com/SeeMeKnot/Sweeper.git
cd Sweeper/data
pip install -r requirements.txt
python main.py
```

This requires Python but downloads faster (~50MB source + ~2GB dependencies).
