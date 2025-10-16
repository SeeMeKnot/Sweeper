# Minesweeper Analyzer - Architecture Design Document

## Table of Contents
1. [System Overview](#system-overview)
2. [Module Structure](#module-structure)
3. [Class Design](#class-design)
4. [Data Flow](#data-flow)
5. [Technical Challenges & Solutions](#technical-challenges--solutions)
6. [Library Recommendations](#library-recommendations)
7. [File Structure](#file-structure)
8. [Implementation Roadmap](#implementation-roadmap)

---

## System Overview

The Minesweeper Analyzer is a computer vision-based tool that captures, analyzes, and solves minesweeper boards in real-time. It uses screen capture, image processing, and probability algorithms to provide overlay hints.

**Core Pipeline:**
```
Screen Capture → Image Processing → Board Detection → Probability Solver → Overlay Display
```

---

## Module Structure

### 1. `main.py` (Entry Point)
**Responsibilities:**
- Initialize application
- Create main GUI window
- Coordinate all components
- Handle application lifecycle

**Key Functions:**
- `main()`: Entry point, initializes all components
- Signal handling for clean shutdown

---

### 2. `gui/app_window.py` (Main GUI Controller)
**Responsibilities:**
- Create and manage main application window
- Handle button events (Capture, Analyze, Determine)
- Manage window transparency and click-through
- Display console output

**Key Classes:**
- `AppWindow`: Main tkinter window with controls
  - Methods: `create_widgets()`, `on_capture_click()`, `on_analyze_click()`, `on_determine_click()`
  - Methods: `update_console()`, `set_transparency()`

---

### 3. `gui/overlay_window.py` (Transparent Overlay)
**Responsibilities:**
- Create transparent, click-through overlay window
- Display probability heatmap over game board
- Position overlay at detected board location
- Handle overlay updates

**Key Classes:**
- `OverlayWindow`: Transparent overlay window
  - Methods: `create_overlay()`, `update_probabilities()`, `set_position()`, `make_click_through()`
  - Methods: `draw_heatmap()`, `clear_overlay()`

---

### 4. `capture/screen_capture.py` (Screen Capture Module)
**Responsibilities:**
- Pause application for region selection
- Allow user to draw rectangle on screen
- Capture selected screen region
- Return captured image

**Key Classes:**
- `ScreenCapture`: Handles screen capture operations
  - Methods: `select_region()`, `capture_screen()`, `capture_region()`
  - Uses: PIL/Pillow for screenshots, tkinter for selection UI

**Key Functions:**
- `create_selection_window()`: Full-screen transparent window for drawing
- `get_screenshot()`: Capture entire screen or specific region

---

### 5. `vision/board_detector.py` (Board Detection)
**Responsibilities:**
- Process captured image
- Detect minesweeper grid boundaries
- Identify individual tiles
- Determine grid dimensions

**Key Classes:**
- `BoardDetector`: Main detection class
  - Methods: `detect_grid()`, `find_grid_lines()`, `calculate_tile_positions()`
  - Methods: `estimate_grid_size()`, `validate_grid()`

**Algorithm Approach:**
- Edge detection to find grid lines
- Hough Line Transform for line detection
- Grid intersection analysis
- Template matching for validation

---

### 6. `vision/tile_classifier.py` (Tile Recognition)
**Responsibilities:**
- Classify each tile state
- Recognize numbers (1-8), flags, mines, covered/uncovered tiles
- Handle different visual themes/styles

**Key Classes:**
- `TileClassifier`: Classifies individual tiles
  - Methods: `classify_tile()`, `extract_tile_features()`, `recognize_number()`
  - Methods: `is_covered()`, `is_flagged()`, `is_mine()`

**Recognition Strategy:**
- Color-based classification (covered vs uncovered)
- Template matching for numbers and symbols
- Feature extraction (mean color, edges, patterns)
- Multiple template sets for different themes

---

### 7. `vision/image_preprocessor.py` (Image Preprocessing)
**Responsibilities:**
- Normalize captured images
- Enhance contrast and colors
- Remove noise
- Prepare images for classification

**Key Classes:**
- `ImagePreprocessor`: Image enhancement utilities
  - Methods: `normalize()`, `enhance_contrast()`, `denoise()`, `resize_tile()`

---

### 8. `solver/board_state.py` (Board State Model)
**Responsibilities:**
- Represent the minesweeper board state
- Store tile information (covered, number, flag, etc.)
- Provide board query methods

**Key Classes:**
- `BoardState`: Complete board representation
  - Attributes: `grid` (2D numpy array), `width`, `height`, `mine_count`
  - Methods: `get_tile()`, `set_tile()`, `get_neighbors()`, `is_valid_position()`

**Enums:**
- `TileState`: COVERED, UNCOVERED, FLAGGED, MINE, EXPLODED
- `TileValue`: EMPTY (0), ONE (1), ... EIGHT (8), MINE (-1), UNKNOWN (-2)

---

### 9. `solver/probability_solver.py` (Probability Calculator)
**Responsibilities:**
- Calculate mine probabilities for each covered tile
- Use constraint satisfaction and probability theory
- Handle edge cases (trivial cases, complex scenarios)

**Key Classes:**
- `ProbabilitySolver`: Main solver engine
  - Methods: `calculate_probabilities()`, `find_constraints()`, `solve_constraints()`
  - Methods: `get_trivial_moves()`, `enumerate_solutions()`

**Algorithm:**
1. Find all constraint regions (numbered tiles with covered neighbors)
2. For each region, enumerate valid mine configurations
3. Calculate probability based on configuration frequency
4. Use CSP (Constraint Satisfaction Problem) techniques
5. Apply global mine count constraint

---

### 10. `solver/constraint_solver.py` (CSP Solver)
**Responsibilities:**
- Solve constraint satisfaction problems
- Enumerate valid mine configurations
- Optimize for performance

**Key Classes:**
- `ConstraintSolver`: CSP solver
  - Methods: `add_constraint()`, `solve()`, `enumerate_solutions()`, `backtrack()`

**Optimization Techniques:**
- Partition independent regions
- Early pruning
- Memoization of partial solutions

---

### 11. `utils/config.py` (Configuration)
**Responsibilities:**
- Store application settings
- Color thresholds
- Recognition parameters
- GUI settings

**Key Classes:**
- `Config`: Configuration singleton
  - Attributes: `TRANSPARENCY_LEVEL`, `COLORS`, `THRESHOLDS`, `TEMPLATE_PATHS`

---

### 12. `utils/logger.py` (Logging Utility)
**Responsibilities:**
- Centralized logging
- Console output formatting
- Debug information

**Key Functions:**
- `setup_logger()`: Initialize logging system
- `log_board_state()`: Pretty-print board state

---

### 13. `templates/` (Directory for Template Images)
**Responsibilities:**
- Store template images for matching
- Number templates (1-8)
- Flag, mine, covered tile templates
- Multiple themes if needed

**Structure:**
```
templates/
  classic/
    numbers/
      1.png, 2.png, ..., 8.png
    flag.png
    mine.png
    covered.png
  modern/
    (same structure)
```

---

## Class Design

### Core Classes with Full API

#### 1. AppWindow (gui/app_window.py)
```python
class AppWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.screen_capture = ScreenCapture()
        self.board_detector = BoardDetector()
        self.tile_classifier = TileClassifier()
        self.probability_solver = ProbabilitySolver()
        self.overlay = None
        self.current_board_state = None
        self.captured_region = None

    def create_widgets(self) -> None:
        # Create buttons, console area, transparency controls

    def on_capture_click(self) -> None:
        # Handle capture button: pause, select region, capture

    def on_analyze_click(self) -> None:
        # Handle analyze: detect board, classify tiles, display state

    def on_determine_click(self) -> None:
        # Handle determine: run solver, show probabilities on overlay

    def update_console(self, message: str) -> None:
        # Update console output area

    def set_transparency(self, alpha: float) -> None:
        # Set window transparency (0.0 to 1.0)
```

#### 2. ScreenCapture (capture/screen_capture.py)
```python
class ScreenCapture:
    def __init__(self):
        self.selected_region = None

    def select_region(self) -> tuple[int, int, int, int]:
        # Show fullscreen window, let user draw rectangle
        # Returns (x1, y1, x2, y2)

    def capture_screen(self) -> Image:
        # Capture entire screen

    def capture_region(self, region: tuple[int, int, int, int]) -> Image:
        # Capture specific region

    def _create_selection_overlay(self) -> SelectionWindow:
        # Helper: create transparent selection window
```

#### 3. BoardDetector (vision/board_detector.py)
```python
class BoardDetector:
    def __init__(self, preprocessor: ImagePreprocessor):
        self.preprocessor = preprocessor

    def detect_grid(self, image: np.ndarray) -> GridInfo:
        # Main detection method
        # Returns GridInfo with grid dimensions and tile positions

    def find_grid_lines(self, image: np.ndarray) -> tuple[list, list]:
        # Find horizontal and vertical grid lines
        # Returns (horizontal_lines, vertical_lines)

    def calculate_tile_positions(self, h_lines: list, v_lines: list) -> np.ndarray:
        # Calculate center positions of all tiles
        # Returns 2D array of (x, y) positions

    def estimate_grid_size(self, image: np.ndarray) -> tuple[int, int]:
        # Estimate rows and columns

    def validate_grid(self, grid_info: GridInfo) -> bool:
        # Validate detected grid is reasonable

@dataclass
class GridInfo:
    rows: int
    cols: int
    tile_positions: np.ndarray  # Shape (rows, cols, 2) for (x, y)
    tile_size: tuple[int, int]  # (width, height) of a single tile
```

#### 4. TileClassifier (vision/tile_classifier.py)
```python
class TileClassifier:
    def __init__(self, template_dir: str):
        self.templates = self._load_templates(template_dir)
        self.preprocessor = ImagePreprocessor()

    def classify_tile(self, tile_image: np.ndarray) -> TileInfo:
        # Main classification method
        # Returns TileInfo with state and value

    def is_covered(self, tile_image: np.ndarray) -> bool:
        # Check if tile is covered

    def is_flagged(self, tile_image: np.ndarray) -> bool:
        # Check if tile is flagged

    def recognize_number(self, tile_image: np.ndarray) -> int:
        # Recognize number (0-8), returns -1 if no number

    def extract_tile_features(self, tile_image: np.ndarray) -> dict:
        # Extract features for classification

    def _load_templates(self, template_dir: str) -> dict:
        # Load all template images

@dataclass
class TileInfo:
    state: TileState
    value: int  # 0-8 for numbers, -1 for mine, -2 for unknown
    confidence: float  # 0.0 to 1.0
```

#### 5. BoardState (solver/board_state.py)
```python
class BoardState:
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.grid = np.full((rows, cols), TileValue.UNKNOWN, dtype=int)
        self.states = np.full((rows, cols), TileState.COVERED, dtype=object)
        self.probabilities = np.zeros((rows, cols), dtype=float)

    def get_tile(self, row: int, col: int) -> tuple[TileState, int]:
        # Get tile state and value

    def set_tile(self, row: int, col: int, state: TileState, value: int) -> None:
        # Set tile state and value

    def get_neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        # Get all valid neighbor positions

    def is_valid_position(self, row: int, col: int) -> bool:
        # Check if position is within bounds

    def count_covered_neighbors(self, row: int, col: int) -> int:
        # Count covered tiles around position

    def count_flagged_neighbors(self, row: int, col: int) -> int:
        # Count flagged tiles around position

    def to_string(self) -> str:
        # Convert board to printable string

class TileState(Enum):
    COVERED = "covered"
    UNCOVERED = "uncovered"
    FLAGGED = "flagged"
    MINE = "mine"
    EXPLODED = "exploded"

class TileValue:
    UNKNOWN = -2
    MINE = -1
    EMPTY = 0
    # 1-8 are the numbers
```

#### 6. ProbabilitySolver (solver/probability_solver.py)
```python
class ProbabilitySolver:
    def __init__(self):
        self.constraint_solver = ConstraintSolver()

    def calculate_probabilities(self, board: BoardState) -> np.ndarray:
        # Main solver method
        # Returns 2D array of probabilities (0.0 to 1.0)

    def find_constraints(self, board: BoardState) -> list[Constraint]:
        # Find all constraint regions

    def solve_constraints(self, constraints: list[Constraint]) -> dict:
        # Solve CSP and return probabilities

    def get_trivial_moves(self, board: BoardState) -> list[tuple[int, int, str]]:
        # Find obvious safe/mine tiles
        # Returns list of (row, col, "safe"/"mine")

    def partition_regions(self, constraints: list[Constraint]) -> list[list[Constraint]]:
        # Partition independent constraint regions

@dataclass
class Constraint:
    center: tuple[int, int]  # Position of numbered tile
    number: int  # The number on the tile
    covered_neighbors: list[tuple[int, int]]  # Covered tiles around it
    flagged_count: int  # Already flagged neighbors
```

#### 7. OverlayWindow (gui/overlay_window.py)
```python
class OverlayWindow:
    def __init__(self):
        self.window = None
        self.canvas = None
        self.grid_info = None

    def create_overlay(self, grid_info: GridInfo, screen_region: tuple) -> None:
        # Create transparent overlay window at board position

    def update_probabilities(self, probabilities: np.ndarray) -> None:
        # Update overlay with new probability heatmap

    def draw_heatmap(self, probabilities: np.ndarray) -> None:
        # Draw colored rectangles based on probabilities
        # Red = high probability, Green = low probability

    def set_position(self, x: int, y: int, width: int, height: int) -> None:
        # Position overlay window

    def make_click_through(self) -> None:
        # Platform-specific code to make window click-through

    def clear_overlay(self) -> None:
        # Clear all overlay graphics

    def destroy(self) -> None:
        # Destroy overlay window
```

---

## Data Flow

### Complete Workflow Sequence

```
1. USER CLICKS "CAPTURE"
   ├─> AppWindow.on_capture_click()
   ├─> ScreenCapture.select_region()
   │   ├─> Create fullscreen transparent window
   │   ├─> User draws rectangle
   │   └─> Return region coordinates (x1, y1, x2, y2)
   ├─> ScreenCapture.capture_region(region)
   │   └─> Return PIL Image
   ├─> Store captured_region in AppWindow
   └─> Update console: "Captured region (x1,y1)-(x2,y2)"

2. USER CLICKS "ANALYZE"
   ├─> AppWindow.on_analyze_click()
   ├─> ImagePreprocessor.preprocess(captured_image)
   │   └─> Return normalized numpy array
   ├─> BoardDetector.detect_grid(image)
   │   ├─> find_grid_lines() → horizontal and vertical lines
   │   ├─> calculate_tile_positions() → tile centers
   │   └─> Return GridInfo(rows, cols, positions, tile_size)
   ├─> For each tile position:
   │   ├─> Extract tile sub-image
   │   ├─> TileClassifier.classify_tile(tile_image)
   │   │   ├─> is_covered() → bool
   │   │   ├─> is_flagged() → bool
   │   │   ├─> recognize_number() → int
   │   │   └─> Return TileInfo(state, value, confidence)
   │   └─> BoardState.set_tile(row, col, state, value)
   ├─> Store current_board_state in AppWindow
   ├─> Print board state to console
   └─> Update console: "Board analyzed: {rows}x{cols}"

3. USER CLICKS "DETERMINE"
   ├─> AppWindow.on_determine_click()
   ├─> ProbabilitySolver.calculate_probabilities(board_state)
   │   ├─> find_constraints(board) → list of Constraints
   │   ├─> partition_regions(constraints) → independent groups
   │   ├─> For each region:
   │   │   ├─> ConstraintSolver.solve(region_constraints)
   │   │   ├─> Enumerate valid mine configurations
   │   │   └─> Count frequency of each tile having mine
   │   ├─> Calculate probability = mine_count / total_configs
   │   └─> Return probabilities array (rows x cols)
   ├─> BoardState.probabilities = calculated_probabilities
   ├─> If overlay doesn't exist:
   │   └─> OverlayWindow.create_overlay(grid_info, captured_region)
   ├─> OverlayWindow.update_probabilities(probabilities)
   │   └─> draw_heatmap() with color coding
   ├─> Print probabilities to console
   └─> Update console: "Probabilities calculated and displayed"
```

### Data Structures Flow

```
PIL.Image (raw capture)
    ↓
np.ndarray (preprocessed image)
    ↓
GridInfo (grid structure)
    ↓
List[TileInfo] (classified tiles)
    ↓
BoardState (game state)
    ↓
List[Constraint] (constraint regions)
    ↓
np.ndarray (probabilities)
    ↓
Overlay Display (visual output)
```

---

## Technical Challenges & Solutions

### Challenge 1: Grid Detection Across Different Sizes
**Problem:** Minesweeper can have varying grid sizes (9x9, 16x16, 30x16, custom)

**Solution:**
- Use adaptive edge detection with Canny algorithm
- Apply Hough Line Transform to detect grid lines
- Calculate line spacing to determine tile size
- Validate by checking grid regularity (equal spacing)
- Fallback: Template matching for grid corners

**Implementation:**
```python
# Pseudo-code
edges = cv2.Canny(image, threshold1, threshold2)
lines = cv2.HoughLinesP(edges, rho, theta, threshold)
h_lines = [line for line in lines if is_horizontal(line)]
v_lines = [line for line in lines if is_vertical(line)]
tile_width = calculate_spacing(v_lines)
tile_height = calculate_spacing(h_lines)
```

### Challenge 2: Tile Classification Across Themes
**Problem:** Different Minesweeper versions have different visual styles

**Solution:**
- Use multiple template sets
- Combine template matching with feature-based classification
- Color histogram analysis for covered vs uncovered
- Edge pattern matching for numbers
- Support user-provided templates

**Multi-Strategy Approach:**
```python
def classify_tile(tile_image):
    # Strategy 1: Color-based (fast)
    if is_covered_by_color(tile_image):
        return TileInfo(COVERED, UNKNOWN)

    # Strategy 2: Template matching
    best_match, confidence = match_templates(tile_image)
    if confidence > 0.8:
        return best_match

    # Strategy 3: Feature extraction
    features = extract_features(tile_image)
    return classify_by_features(features)
```

### Challenge 3: Click-Through Overlay on Windows
**Problem:** Making a transparent, click-through window is OS-specific

**Solution:**
- **Windows:** Use `ctypes` to set `WS_EX_LAYERED` and `WS_EX_TRANSPARENT` window styles
- **Linux:** Use `xdotool` or native X11 calls
- **macOS:** Use `pyobjc` with Cocoa framework

**Windows Implementation:**
```python
import ctypes
from ctypes import wintypes

def make_click_through(hwnd):
    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020

    style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
```

### Challenge 4: Constraint Satisfaction Performance
**Problem:** CSP solving can be exponentially complex (2^n configurations)

**Solution:**
- **Partition regions:** Separate independent constraint groups
- **Early pruning:** Eliminate invalid configurations immediately
- **Trivial cases first:** Handle obvious safe/mine tiles
- **Memoization:** Cache partial solutions
- **Limit search:** Cap enumeration at reasonable number (e.g., 10,000)

**Optimization:**
```python
def solve_constraints(constraints):
    # Partition into independent regions
    regions = partition_by_connectivity(constraints)

    results = {}
    for region in regions:
        if is_trivial(region):
            results.update(solve_trivial(region))
        else:
            # Limit enumeration
            configs = enumerate_configs(region, max_configs=10000)
            results.update(calculate_probabilities(configs))

    return results
```

### Challenge 5: Real-Time Performance
**Problem:** Users want fast analysis and updates

**Solution:**
- Use numpy for vectorized operations
- Optimize image processing pipeline
- Cache template matching results
- Use multi-threading for tile classification
- Lazy overlay updates (only redraw changed tiles)

**Parallel Classification:**
```python
from concurrent.futures import ThreadPoolExecutor

def classify_all_tiles(tile_images):
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(classify_tile, tile_images))
    return results
```

### Challenge 6: Handling Partially Visible Boards
**Problem:** User might capture incomplete board

**Solution:**
- Detect grid boundaries and warn if incomplete
- Allow re-capture with feedback
- Gracefully handle edge cases in solver
- Display confidence metrics

---

## Library Recommendations

### Core Libraries

#### 1. **Screen Capture**
- **Primary:** `mss` (fast, cross-platform)
  ```python
  pip install mss
  ```
  - Faster than PIL/Pillow for screenshots
  - Supports multi-monitor
  - Returns numpy arrays directly

- **Alternative:** `PIL.ImageGrab` (built-in with Pillow)
  - Simpler but slower
  - Good for Windows

#### 2. **GUI Framework**
- **Recommended:** `tkinter` (built-in)
  - Pros: No extra dependencies, good for simple GUIs
  - Cons: Limited styling, transparency support varies

- **Alternative:** `PyQt5` or `PySide6`
  - Pros: Better styling, easier transparency, more features
  - Cons: Larger dependency, more complex
  ```python
  pip install PyQt5
  ```

- **Verdict:** Start with tkinter, migrate to PyQt5 if needed

#### 3. **Image Processing**
- **OpenCV** (`cv2`): Core image processing
  ```python
  pip install opencv-python
  ```
  - Edge detection, line detection, template matching
  - Fast numpy operations

- **Pillow** (`PIL`): Image I/O and basic manipulation
  ```python
  pip install Pillow
  ```
  - Screenshot capture
  - Image format conversion

#### 4. **Numerical Operations**
- **NumPy**: Arrays and vectorized operations
  ```python
  pip install numpy
  ```
  - Board state representation
  - Probability calculations

#### 5. **Platform-Specific**
- **ctypes** (built-in): Windows API calls for click-through
- **pywin32** (Windows): Advanced window manipulation
  ```python
  pip install pywin32
  ```

#### 6. **Optional Enhancements**
- **scikit-image**: Advanced image processing
  ```python
  pip install scikit-image
  ```
- **scipy**: Advanced optimization for CSP
  ```python
  pip install scipy
  ```

### Complete Requirements File

```txt
# Core dependencies
numpy>=1.24.0
opencv-python>=4.8.0
Pillow>=10.0.0
mss>=9.0.0

# GUI (choose one)
# tkinter (built-in, no install needed)
# OR
# PyQt5>=5.15.0

# Windows support
pywin32>=306; platform_system=="Windows"

# Optional enhancements
scikit-image>=0.21.0
scipy>=1.11.0
```

---

## File Structure

```
C:\Users\tanea\Desktop\1m\Sweeper\data\
│
├── main.py                          # Entry point
│
├── requirements.txt                 # Dependencies
│
├── config.yaml                      # Configuration file
│
├── gui/
│   ├── __init__.py
│   ├── app_window.py               # Main application window
│   ├── overlay_window.py           # Transparent overlay
│   └── selection_window.py         # Region selection UI
│
├── capture/
│   ├── __init__.py
│   └── screen_capture.py           # Screen capture logic
│
├── vision/
│   ├── __init__.py
│   ├── board_detector.py           # Grid detection
│   ├── tile_classifier.py          # Tile recognition
│   └── image_preprocessor.py       # Image preprocessing
│
├── solver/
│   ├── __init__.py
│   ├── board_state.py              # Board state model
│   ├── probability_solver.py       # Main solver
│   └── constraint_solver.py        # CSP solver
│
├── utils/
│   ├── __init__.py
│   ├── config.py                   # Configuration loader
│   ├── logger.py                   # Logging utilities
│   └── platform_utils.py           # Platform-specific helpers
│
├── templates/                       # Template images
│   ├── classic/
│   │   ├── numbers/
│   │   │   ├── 1.png
│   │   │   ├── 2.png
│   │   │   ├── ...
│   │   │   └── 8.png
│   │   ├── flag.png
│   │   ├── mine.png
│   │   └── covered.png
│   └── modern/
│       └── (same structure)
│
├── tests/                           # Unit tests
│   ├── __init__.py
│   ├── test_board_detector.py
│   ├── test_tile_classifier.py
│   ├── test_probability_solver.py
│   └── test_board_state.py
│
└── assets/                          # Additional assets
    ├── icons/
    └── sample_boards/              # Test images
```

---

## Implementation Roadmap

### Phase 1: Foundation (Week 1)
**Goal:** Basic structure and screen capture

1. **Setup project structure**
   - Create all directories
   - Setup requirements.txt
   - Initialize git repository

2. **Implement screen capture**
   - `capture/screen_capture.py`
   - Basic region selection with tkinter
   - Save captured images for testing

3. **Create basic GUI**
   - `gui/app_window.py`
   - Three buttons (Capture, Analyze, Determine)
   - Console output area
   - Test capture integration

**Deliverable:** Can capture screen regions and display them

### Phase 2: Vision System (Week 2)
**Goal:** Detect and classify minesweeper boards

4. **Image preprocessing**
   - `vision/image_preprocessor.py`
   - Normalization, enhancement, noise removal

5. **Grid detection**
   - `vision/board_detector.py`
   - Implement edge detection
   - Hough Line Transform
   - Grid validation

6. **Tile classification**
   - `vision/tile_classifier.py`
   - Create initial templates (manually crop from screenshots)
   - Implement template matching
   - Test on sample boards

**Deliverable:** Can detect grid and classify tiles with >80% accuracy

### Phase 3: Board State (Week 3)
**Goal:** Complete board representation

7. **Board state model**
   - `solver/board_state.py`
   - Implement BoardState class
   - Neighbor calculations
   - Pretty printing

8. **Integration**
   - Connect vision pipeline to board state
   - Display board state in console
   - Test with various board sizes

**Deliverable:** Complete board analysis with console output

### Phase 4: Solver (Week 4)
**Goal:** Probability calculation

9. **Constraint solver**
   - `solver/constraint_solver.py`
   - Implement basic CSP solver
   - Configuration enumeration

10. **Probability solver**
    - `solver/probability_solver.py`
    - Find constraints
    - Calculate probabilities
    - Handle trivial cases

**Deliverable:** Calculate mine probabilities for any board state

### Phase 5: Overlay (Week 5)
**Goal:** Visual feedback

11. **Overlay window**
    - `gui/overlay_window.py`
    - Create transparent window
    - Implement click-through (Windows)
    - Position over game board

12. **Heatmap visualization**
    - Color coding (red=mine, green=safe)
    - Tile-aligned rectangles
    - Real-time updates

**Deliverable:** Working overlay with probability visualization

### Phase 6: Polish (Week 6)
**Goal:** Refinement and optimization

13. **Performance optimization**
    - Parallel tile classification
    - Solver optimizations
    - Memory management

14. **Error handling**
    - Validation at each stage
    - User-friendly error messages
    - Recovery mechanisms

15. **Testing**
    - Unit tests for core components
    - Integration tests
    - Test with various Minesweeper versions

**Deliverable:** Production-ready prototype

---

## Configuration File (config.yaml)

```yaml
# Application Settings
app:
  name: "Minesweeper Analyzer"
  version: "0.1.0"
  transparency: 0.3  # 30% opacity

# Screen Capture
capture:
  default_monitor: 0
  selection_color: "#00FF00"
  selection_width: 2

# Vision Settings
vision:
  # Edge detection
  canny_threshold1: 50
  canny_threshold2: 150

  # Line detection
  hough_rho: 1
  hough_theta: 0.01745329  # 1 degree in radians
  hough_threshold: 100

  # Tile classification
  template_matching_method: "TM_CCOEFF_NORMED"
  confidence_threshold: 0.7

  # Colors (BGR format for OpenCV)
  covered_color_range:
    lower: [180, 180, 180]
    upper: [210, 210, 210]

# Solver Settings
solver:
  max_configurations: 10000
  partition_regions: true
  enable_trivial_optimization: true

# Overlay Settings
overlay:
  colors:
    safe: "#00FF00"      # Green
    danger: "#FF0000"    # Red
    neutral: "#FFFF00"   # Yellow
  opacity_range:
    min: 0.1
    max: 0.8
  border_width: 1
  border_color: "#FFFFFF"

# Logging
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file: "minesweeper_analyzer.log"

# Template Settings
templates:
  default_theme: "classic"
  available_themes:
    - "classic"
    - "modern"
```

---

## Quick Start Guide

### 1. Initial Setup
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create First Module (main.py)
```python
"""
Minesweeper Analyzer - Main Entry Point
"""
import tkinter as tk
from gui.app_window import AppWindow
from utils.logger import setup_logger

def main():
    logger = setup_logger()
    logger.info("Starting Minesweeper Analyzer")

    root = tk.Tk()
    app = AppWindow(root)
    root.mainloop()

if __name__ == "__main__":
    main()
```

### 3. Build Iteratively
- Start with Phase 1 (screen capture)
- Test each component independently
- Integrate gradually
- Keep main.py simple

---

## Testing Strategy

### Unit Tests
```python
# tests/test_board_state.py
import unittest
from solver.board_state import BoardState, TileState

class TestBoardState(unittest.TestCase):
    def test_initialization(self):
        board = BoardState(9, 9)
        self.assertEqual(board.rows, 9)
        self.assertEqual(board.cols, 9)

    def test_get_neighbors(self):
        board = BoardState(3, 3)
        neighbors = board.get_neighbors(1, 1)
        self.assertEqual(len(neighbors), 8)

    def test_edge_neighbors(self):
        board = BoardState(3, 3)
        neighbors = board.get_neighbors(0, 0)
        self.assertEqual(len(neighbors), 3)
```

### Integration Tests
```python
# tests/test_full_pipeline.py
def test_full_analysis():
    # Load test image
    image = load_test_image("sample_board_9x9.png")

    # Run full pipeline
    detector = BoardDetector()
    classifier = TileClassifier()

    grid_info = detector.detect_grid(image)
    assert grid_info.rows == 9
    assert grid_info.cols == 9

    board_state = classify_board(image, grid_info, classifier)
    assert board_state.is_valid()
```

---

## Performance Targets

- **Screen capture:** < 100ms
- **Grid detection:** < 500ms
- **Tile classification:** < 50ms per tile (parallelized: < 500ms total)
- **Probability calculation:** < 2s for 16x30 board
- **Overlay update:** < 100ms
- **Total pipeline:** < 3s from capture to overlay

---

## Extension Ideas (Post-Prototype)

1. **Auto-play mode:** Automatically click tiles
2. **Recording mode:** Record game sessions
3. **Statistics:** Track win rates, times
4. **Theme creator:** GUI tool to create new templates
5. **Multi-game support:** Detect different Minesweeper variants
6. **Mobile version:** Android/iOS apps

---

## Summary

This architecture provides:
- **Clear separation of concerns:** GUI, capture, vision, solver
- **Modular design:** Easy to test and extend
- **Scalable approach:** Works for any board size
- **Platform considerations:** Windows-specific features with extensibility
- **Performance optimizations:** Parallel processing, caching, partitioning

**Next Steps:**
1. Create the file structure
2. Implement Phase 1 (screen capture)
3. Test with real Minesweeper games
4. Iterate based on results

Good luck building your Minesweeper Analyzer!
