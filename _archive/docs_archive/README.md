# Minesweeper Analyzer

A Python application for capturing, analyzing, and solving Minesweeper games through computer vision and AI algorithms.

## 🚨 IMPORTANT: Subagent Tracking

**For Claude Code Sessions**: When using subagents for any task in this project, **ALWAYS** track them using the dashboard system:

```python
from ..claude.dashboard.subagent_tracker import start, complete

# Before launching any subagent:
task_id = start('subagent-type', 'Brief description of task')

# Launch your subagent and do work...

# After completion:
complete(task_id, 'Completion message')
```

This ensures all subagent activity appears in the live dashboard at `../.claude/dashboard/`

**To view the dashboard**: Run `launch_dashboard.bat` from the parent `1m` folder.

---

## Project Overview

This application uses OCR (Optical Character Recognition) and computer vision to:
1. **Capture** screenshots of Minesweeper game boards
2. **Analyze** the board state by extracting cell values (numbers, flags, unrevealed cells)
3. **Solve** the puzzle using constraint satisfaction algorithms
4. **Determine** safe moves or mine locations

## Project Structure

```
Sweeper/
├── README.md                    # This file
├── data/                        # Main application code
│   ├── main.py                 # GUI entry point
│   ├── config.yaml             # Configuration settings
│   ├── requirements.txt        # Python dependencies
│   ├── vision/                 # Computer vision modules
│   │   ├── capture.py         # Screenshot capture
│   │   └── ocr.py             # OCR digit extraction
│   ├── solver/                 # Puzzle solving algorithms
│   │   ├── constraint.py      # Constraint satisfaction solver
│   │   └── probability.py     # Probability-based solver
│   └── ui/                     # User interface components
│       ├── window.py          # Main window
│       └── controls.py        # UI controls
```

## Core Components

### 1. Vision System (`vision/`)

**capture.py**:
- Captures screenshots of the game window
- Detects and crops to the Minesweeper board region
- Handles different screen resolutions and window positions

**ocr.py**:
- Uses Tesseract OCR to extract digits from board cells
- Preprocesses images (grayscale, thresholding, noise reduction)
- Detects cell states: numbers (0-8), flags (F), unrevealed (U)
- Grid detection using Hough line transforms

### 2. Solver System (`solver/`)

**constraint.py**:
- Implements constraint satisfaction algorithm
- Analyzes revealed numbers and their neighboring cells
- Deduces safe cells and mine locations with certainty
- Handles complex multi-cell constraint scenarios

**probability.py**:
- Calculates probability of mines in uncertain cells
- Uses statistical analysis when deterministic solving isn't possible
- Suggests the safest next move based on probabilities

### 3. User Interface (`ui/`)

**window.py**:
- Main application window using tkinter
- Displays the captured board state
- Shows solver recommendations
- Provides status updates and logs

**controls.py**:
- "Capture" button - Takes screenshot and extracts board
- "Analyze" button - Runs OCR to read cell values
- "Determine" button - Executes solver to find safe moves
- Configuration options for grid size and difficulty

## How to Run

### Prerequisites

```bash
# Install Python dependencies
pip install -r data/requirements.txt

# Install Tesseract OCR engine
# Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
# macOS: brew install tesseract
# Linux: sudo apt install tesseract-ocr
```

### Launch Application

```bash
# From the Sweeper directory:
cd data
python main.py
```

Or from parent directory:
```bash
python Sweeper/data/main.py
```

### Usage Workflow

1. **Open Minesweeper** game in a separate window
2. **Click "Capture"** - Screenshots and detects the game board
3. **Click "Analyze"** - Runs OCR to extract all cell values
4. **Review Board** - Check if OCR correctly recognized all cells
5. **Click "Determine"** - Runs solver to find safe moves
6. **Follow Recommendations** - Make moves suggested by the solver

## Configuration

Edit `data/config.yaml` to customize:

```yaml
grid:
  rows: 9          # Beginner: 9x9, Intermediate: 16x16, Expert: 16x30
  cols: 9
  mines: 10        # Number of mines in the game

ocr:
  psm_mode: 10     # Tesseract page segmentation mode (10 = single character)
  confidence: 0.6  # Minimum confidence threshold for OCR results
  preprocessing: aggressive  # Image preprocessing level

solver:
  algorithm: constraint  # 'constraint' or 'probability'
  max_depth: 5          # Maximum recursion depth for solver
```

## Key Technologies

- **Python 3.8+**
- **OpenCV** (`cv2`) - Image processing and computer vision
- **Tesseract OCR** (`pytesseract`) - Optical character recognition
- **PIL/Pillow** - Image manipulation
- **NumPy** - Numerical computations
- **tkinter** - GUI framework

## Known Issues & Limitations

1. **OCR Accuracy**:
   - Digit recognition can fail with poor image quality
   - Different Minesweeper implementations may use different fonts
   - Current accuracy: ~80-90% (needs improvement to 95%+)

2. **Grid Detection**:
   - Hough line detection can fail with faint or anti-aliased grid lines
   - Needs fallback strategies for different game versions

3. **Solver Limitations**:
   - Some advanced patterns require probability analysis
   - End-game scenarios with few clues may need guessing

## Improvement Roadmap

### Priority 1 (Critical)
- [ ] Improve OCR preprocessing pipeline (adaptive thresholding, CLAHE)
- [ ] Add robust multi-strategy grid detection
- [ ] Implement retry mechanisms for low-confidence OCR results
- [ ] Add comprehensive error handling and logging

### Priority 2 (Important)
- [ ] Implement parallel cell processing for speed
- [ ] Add template matching as OCR alternative
- [ ] Improve cell state classification (mines, explosions)
- [ ] Add confidence visualization in UI

### Priority 3 (Nice to Have)
- [ ] Support multiple Minesweeper game versions
- [ ] Add ML-based digit recognition as fallback
- [ ] Implement auto-play mode
- [ ] Add statistics and success rate tracking

## Development Guidelines

### For Claude Code Sessions

When working on this project:

1. **Always use subagent tracking** (see top of README)
2. **Use appropriate subagents**:
   - `python-ocr-specialist` - For OCR/vision work
   - `python-expert` - For solver algorithms and Python optimization
   - `debugger` - For troubleshooting issues
   - `code-reviewer` - After significant changes
3. **Test changes** with the demo/test suite before marking complete
4. **Document** all configuration changes in config.yaml

### Code Style

- Follow PEP 8 style guidelines
- Use type hints for function signatures
- Add docstrings to all classes and methods
- Keep functions focused and under 50 lines
- Use meaningful variable names

### Testing

```bash
# Run OCR tests
python -m pytest vision/test_ocr.py

# Run solver tests
python -m pytest solver/test_constraint.py

# Run full integration test
python test_integration.py
```

## Related Files

- **OCR Subagent Definition**: `../subagentOCR-D.txt`
- **Dashboard System**: `../.claude/dashboard/`
- **Project Root**: `../` (1m folder)

## Troubleshooting

### "Tesseract not found" error
- Ensure Tesseract is installed and in PATH
- On Windows, add Tesseract install directory to system PATH
- Test: `tesseract --version`

### OCR returning wrong digits
1. Check preprocessed image quality (save debug images)
2. Adjust preprocessing parameters in config.yaml
3. Try different PSM modes (6, 10, 11)
4. Verify character whitelist is correct

### Grid detection failing
1. Ensure game window is fully visible
2. Check if grid lines are clear and high-contrast
3. Try adjusting Hough line detection parameters
4. Use fallback manual grid specification

### Solver not finding moves
1. Verify OCR extracted correct cell values
2. Check if board state is consistent (numbers match flags)
3. Some positions require probability analysis
4. End-game may require guessing

## Support & Contributions

This is a personal project for learning computer vision and AI algorithms. Feel free to modify and extend it for your own use.

**Current Focus**: Improving OCR accuracy from 80% to 95%+ through better preprocessing and multi-strategy recognition.

---

**Last Updated**: 2025-10-13
**Version**: 1.0 (Development)
**Status**: Active Development - Core features working, optimization in progress
