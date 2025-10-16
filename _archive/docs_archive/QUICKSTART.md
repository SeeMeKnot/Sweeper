# Quick Start Guide - Minesweeper Analyzer

## Installation (5 minutes)

### Step 1: Install Python
- Download Python 3.8+ from python.org
- Check installation: `python --version`

### Step 2: Install Dependencies
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
pip install -r requirements.txt
```

### Step 3: Test Run
```bash
python main.py
```

You should see the main window with three buttons.

## Building Step-by-Step

Follow the implementation roadmap in ARCHITECTURE.md:

### Week 1: Foundation
**Files to implement first:**
1. `utils/logger.py` (DONE)
2. `utils/config.py` (DONE)
3. `gui/selection_window.py` (DONE)
4. `capture/screen_capture.py` (DONE)
5. `gui/app_window.py` (DONE - basic version)
6. `main.py` (DONE)

**Test**: Run the app and verify you can select a screen region.

```bash
python main.py
# Click "Capture"
# Draw rectangle
# Check console output shows region coordinates
```

### Week 2: Vision System
**Files to implement:**
1. `vision/image_preprocessor.py` (DONE - skeleton)
2. `vision/board_detector.py` (DONE - skeleton)
3. `vision/tile_classifier.py` (DONE - skeleton)

**Actions needed:**
1. Open a Minesweeper game (or screenshot)
2. Capture it with your tool
3. Manually test grid detection:
   ```python
   from vision.board_detector import BoardDetector
   from PIL import Image

   img = Image.open("captured_board.png")
   detector = BoardDetector()
   grid_info = detector.detect_grid(img)
   print(f"Detected: {grid_info.rows}x{grid_info.cols}")
   ```

4. Create templates:
   - Screenshot individual tiles (numbers 1-8, flag, mine, covered)
   - Save to `templates/classic/numbers/`
   - Test classification

### Week 3: Board State
**Files to implement:**
1. `solver/board_state.py` (DONE - complete)

**Test:**
```python
from solver.board_state import BoardState, TileState

board = BoardState(9, 9)
board.set_tile(0, 0, TileState.UNCOVERED, 1)
board.set_tile(0, 1, TileState.COVERED, -2)
print(board.to_string())
```

**Integration:**
- Connect vision pipeline to board state
- Update `gui/app_window.py` analyze button
- Display board in console

### Week 4: Solver
**Files to implement:**
1. `solver/constraint_solver.py` (DONE - skeleton)
2. `solver/probability_solver.py` (DONE - skeleton)

**Test with known board:**
```python
from solver.probability_solver import ProbabilitySolver
from solver.board_state import BoardState, TileState

# Create test board
board = BoardState(3, 3)
board.set_tile(1, 1, TileState.UNCOVERED, 1)
board.set_tile(0, 0, TileState.COVERED, -2)
# ... set other tiles

solver = ProbabilitySolver()
probs = solver.calculate_probabilities(board)
print(probs)
```

### Week 5: Overlay
**Files to implement:**
1. `gui/overlay_window.py` (DONE - skeleton)
2. `utils/platform_utils.py` (DONE)

**Test:**
1. Create overlay at specific position
2. Test click-through functionality
3. Display test heatmap
4. Verify colors map correctly to probabilities

### Week 6: Polish
**Tasks:**
1. Add error handling everywhere
2. Optimize tile classification (parallel processing)
3. Optimize solver (partitioning, memoization)
4. Write tests in `tests/`
5. Test with different Minesweeper versions
6. Tune parameters in config.yaml

## Development Tips

### Debugging Grid Detection

If grid detection fails, save intermediate images:

```python
# In board_detector.py
cv2.imwrite("debug_edges.png", edges)
cv2.imwrite("debug_lines.png", line_image)
```

### Creating Templates

1. Capture a clear board
2. Use the detected grid to extract individual tiles
3. Save each tile type as PNG
4. Organize in `templates/classic/`

Example script:
```python
from vision.board_detector import BoardDetector
from PIL import Image
import cv2

img = Image.open("board.png")
detector = BoardDetector()
grid_info = detector.detect_grid(img)

# Extract tile at row 0, col 0
x, y = grid_info.tile_positions[0, 0]
w, h = grid_info.tile_size
tile = img.crop((x - w//2, y - h//2, x + w//2, y + h//2))
tile.save("templates/classic/covered.png")
```

### Testing Probability Solver

Create simple test cases:

```python
# Test case: One tile, one mine
#   ?
#   1
# Probability of ? being mine = 100%

board = BoardState(2, 1)
board.set_tile(1, 0, TileState.UNCOVERED, 1)
board.set_tile(0, 0, TileState.COVERED, -2)

solver = ProbabilitySolver()
probs = solver.calculate_probabilities(board)
assert probs[0, 0] == 1.0  # Should be 100% mine
```

### Performance Profiling

Use Python's profiler:

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here
solver.calculate_probabilities(board)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)
```

## Common Issues

### Import Errors
- Make sure you're in the right directory
- Check `__init__.py` files exist
- Verify module names match file names

### OpenCV Installation Issues
```bash
pip uninstall opencv-python
pip install opencv-python-headless
```

### mss Permission Errors (macOS)
- Grant screen recording permissions in System Preferences

### Tkinter Not Found
- Windows: Reinstall Python with tkinter option
- Linux: `sudo apt-get install python3-tk`
- macOS: Should be included with Python

## Next Steps After Prototype

1. **Machine Learning Integration**
   - Train CNN for tile classification
   - More robust than template matching
   - Handles different themes automatically

2. **Auto-Play**
   - Use `pyautogui` to click tiles
   - Implement safe playing strategy
   - Add delay between moves

3. **Statistics**
   - Track win/loss rate
   - Record solve times
   - Analyze difficult patterns

4. **Multi-Game Support**
   - Detect game automatically
   - Load appropriate templates
   - Adjust parameters per game

## Resources

- OpenCV Documentation: https://docs.opencv.org/
- NumPy Documentation: https://numpy.org/doc/
- Minesweeper Strategies: https://minesweepergame.com/strategy/

## Support

If you get stuck:
1. Check ARCHITECTURE.md for detailed design
2. Review skeleton code comments
3. Test each component independently
4. Use print statements and logging liberally

Good luck building your Minesweeper Analyzer!
