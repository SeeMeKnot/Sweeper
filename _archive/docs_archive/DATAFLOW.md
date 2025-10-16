# Minesweeper Analyzer - Data Flow Diagrams

## High-Level System Flow

```
┌─────────────┐
│    USER     │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────────────┐
│              Main GUI (AppWindow)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ Capture  │  │ Analyze  │  │Determine │         │
│  └──────────┘  └──────────┘  └──────────┘         │
└────┬─────────────────┬───────────────────┬─────────┘
     │                 │                   │
     ▼                 ▼                   ▼
┌─────────┐    ┌─────────────┐    ┌──────────────┐
│ Capture │    │   Vision    │    │    Solver    │
│ Module  │    │   Module    │    │    Module    │
└─────────┘    └─────────────┘    └──────────────┘
     │                 │                   │
     ▼                 ▼                   ▼
  Screen         Board State       Probabilities
   Image                                   │
                                           ▼
                                   ┌──────────────┐
                                   │   Overlay    │
                                   │   Window     │
                                   └──────────────┘
```

## Detailed Component Flow

### 1. Capture Phase

```
User Clicks "Capture"
        │
        ▼
┌───────────────────────┐
│  AppWindow            │
│  .on_capture_click()  │
└───────┬───────────────┘
        │
        ▼
┌───────────────────────┐
│  ScreenCapture        │
│  .select_region()     │
└───────┬───────────────┘
        │
        ▼
┌───────────────────────┐
│  SelectionWindow      │
│  - Show fullscreen    │
│  - User draws rect    │
│  - Returns (x,y,w,h)  │
└───────┬───────────────┘
        │
        ▼
┌───────────────────────┐
│  ScreenCapture        │
│  .capture_region()    │
└───────┬───────────────┘
        │
        ▼
    PIL.Image
        │
        ▼
┌───────────────────────┐
│  AppWindow            │
│  - Stores image       │
│  - Enables "Analyze"  │
└───────────────────────┘
```

### 2. Analyze Phase

```
User Clicks "Analyze"
        │
        ▼
┌───────────────────────────┐
│  AppWindow                │
│  .on_analyze_click()      │
└───────┬───────────────────┘
        │
        ▼
┌───────────────────────────┐
│  ImagePreprocessor        │
│  - Normalize              │
│  - Enhance contrast       │
│  - Denoise                │
└───────┬───────────────────┘
        │
        ▼
  np.ndarray (BGR)
        │
        ▼
┌───────────────────────────┐
│  BoardDetector            │
│  .detect_grid()           │
└───────┬───────────────────┘
        │
        ├─→ Edge Detection (Canny)
        │
        ├─→ Line Detection (Hough)
        │
        ├─→ Grid Line Clustering
        │
        └─→ Tile Position Calculation
        │
        ▼
    GridInfo
    ├─ rows: int
    ├─ cols: int
    ├─ tile_positions: ndarray
    └─ tile_size: (w, h)
        │
        ▼
┌───────────────────────────┐
│  For each tile position:  │
│                           │
│  Extract tile image       │
│         ▼                 │
│  TileClassifier           │
│  .classify_tile()         │
│         ▼                 │
│  ├─ is_covered()?         │
│  ├─ is_flagged()?         │
│  ├─ is_mine()?            │
│  └─ recognize_number()?   │
│         ▼                 │
│     TileInfo              │
│     ├─ state              │
│     ├─ value              │
│     └─ confidence         │
└───────┬───────────────────┘
        │
        ▼
┌───────────────────────────┐
│  BoardState               │
│  .set_tile(row, col, ...) │
└───────┬───────────────────┘
        │
        ▼
  Complete Board State
  ┌─────────────┐
  │ # # 1 . . . │
  │ # 2 1 . . . │
  │ 1 1 . . 1 1 │
  └─────────────┘
        │
        ▼
┌───────────────────────────┐
│  AppWindow                │
│  - Display in console     │
│  - Enable "Determine"     │
└───────────────────────────┘
```

### 3. Determine Phase

```
User Clicks "Determine"
        │
        ▼
┌───────────────────────────┐
│  AppWindow                │
│  .on_determine_click()    │
└───────┬───────────────────┘
        │
        ▼
┌───────────────────────────┐
│  ProbabilitySolver        │
│  .calculate_probabilities()│
└───────┬───────────────────┘
        │
        ├─→ Find Constraints
        │   │
        │   └─→ For each numbered tile:
        │       ├─ Get covered neighbors
        │       ├─ Count flagged neighbors
        │       └─ Create Constraint object
        │
        ├─→ Check Trivial Moves
        │   │
        │   └─→ If all neighbors = number → MINE
        │       If flagged = number → SAFE
        │
        ├─→ Partition Regions
        │   │
        │   └─→ Group connected constraints
        │       (Independent regions solved separately)
        │
        └─→ For each region:
            │
            ├─→ Collect tiles
            │
            ├─→ Enumerate configurations (2^n)
            │   │
            │   └─→ For each config:
            │       ├─ Check if satisfies constraints
            │       └─ Count if valid
            │
            └─→ Calculate probabilities
                │
                └─→ P(mine) = valid_with_mine / total_valid
        │
        ▼
  Probability Matrix (ndarray)
  ┌─────────────────┐
  │ 0.5 0.3 -1  -1  │  (-1 = uncovered)
  │ 0.8 -1  -1  -1  │  (0.0 = safe)
  │ -1  -1  -1  0.2 │  (1.0 = mine)
  └─────────────────┘
        │
        ▼
┌───────────────────────────┐
│  OverlayWindow            │
│  .create_overlay()        │
└───────┬───────────────────┘
        │
        ├─→ Create transparent Toplevel
        │
        ├─→ Position at board location
        │
        └─→ Make click-through (Windows)
        │
        ▼
┌───────────────────────────┐
│  OverlayWindow            │
│  .update_probabilities()  │
└───────┬───────────────────┘
        │
        └─→ For each tile:
            │
            ├─→ Get probability
            │
            ├─→ Convert to color
            │   ├─ 0.0-0.2 → Green
            │   ├─ 0.2-0.4 → Yellow-green
            │   ├─ 0.4-0.6 → Yellow
            │   ├─ 0.6-0.8 → Orange
            │   └─ 0.8-1.0 → Red
            │
            └─→ Draw rectangle on canvas
        │
        ▼
  Visual Overlay on Screen
  ┌─────────────────┐
  │ 🟨 🟩 ░░ ░░ │  (🟨 = medium risk)
  │ 🟥 ░░ ░░ ░░ │  (🟩 = safe)
  │ ░░ ░░ ░░ 🟩 │  (🟥 = dangerous)
  └─────────────────┘
```

## Data Structure Transformations

### Capture → Analyze

```
PIL.Image (RGB)
  size: (width, height)
  mode: 'RGB'
        ↓
np.ndarray (BGR)
  shape: (height, width, 3)
  dtype: uint8
        ↓
GridInfo
  rows: int
  cols: int
  tile_positions: ndarray shape (rows, cols, 2)
  tile_size: (tile_width, tile_height)
        ↓
List[TileInfo]
  for each tile:
    state: TileState enum
    value: int (-2 to 8)
    confidence: float (0.0 to 1.0)
        ↓
BoardState
  grid: ndarray shape (rows, cols) dtype int
  states: ndarray shape (rows, cols) dtype object
  probabilities: ndarray shape (rows, cols) dtype float
```

### Analyze → Determine

```
BoardState
  grid: array of values
  states: array of TileState enums
        ↓
List[Constraint]
  for each numbered tile:
    center: (row, col)
    number: int
    covered_neighbors: List[(row, col)]
    flagged_count: int
        ↓
List[List[Constraint]]
  (partitioned into independent regions)
        ↓
Dict[Tuple[int, int], float]
  (position → probability mapping)
        ↓
np.ndarray
  shape: (rows, cols)
  dtype: float64
  values: -1.0 (uncovered) to 1.0 (certain mine)
```

## Object Relationships

```
┌─────────────────────────────────────────────────┐
│                   AppWindow                     │
│  ┌─────────────────────────────────────────┐  │
│  │  Owns:                                  │  │
│  │  - ScreenCapture                        │  │
│  │  - BoardDetector                        │  │
│  │  - TileClassifier                       │  │
│  │  - ProbabilitySolver                    │  │
│  │  - OverlayWindow (optional)             │  │
│  │                                         │  │
│  │  State:                                 │  │
│  │  - captured_image: PIL.Image           │  │
│  │  - captured_region: (x1,y1,x2,y2)      │  │
│  │  - grid_info: GridInfo                 │  │
│  │  - current_board_state: BoardState     │  │
│  └─────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│              ProbabilitySolver                  │
│  ┌─────────────────────────────────────────┐  │
│  │  Owns:                                  │  │
│  │  - ConstraintSolver                     │  │
│  │                                         │  │
│  │  Methods:                               │  │
│  │  - find_constraints(board)              │  │
│  │  - partition_regions(constraints)       │  │
│  │  - solve_constraints(constraints)       │  │
│  │  - calculate_probabilities(board)       │  │
│  └─────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│               BoardDetector                     │
│  ┌─────────────────────────────────────────┐  │
│  │  Owns:                                  │  │
│  │  - ImagePreprocessor                    │  │
│  │                                         │  │
│  │  Methods:                               │  │
│  │  - find_grid_lines(image)               │  │
│  │  - calculate_tile_positions(lines)      │  │
│  │  - detect_grid(image) → GridInfo        │  │
│  └─────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

## State Machine

```
┌─────────────┐
│   INITIAL   │
│  (No data)  │
└──────┬──────┘
       │ [Capture]
       ▼
┌─────────────┐
│  CAPTURED   │
│ (Has image) │
└──────┬──────┘
       │ [Analyze]
       ▼
┌─────────────┐
│  ANALYZED   │
│(Has board)  │
└──────┬──────┘
       │ [Determine]
       ▼
┌─────────────┐
│   SOLVED    │
│(Has probs)  │
└──────┬──────┘
       │ [Capture again]
       ▼
┌─────────────┐
│  CAPTURED   │
│             │
└─────────────┘
```

## Parallel Processing Opportunities

```
┌────────────────────────────────────────────┐
│         Tile Classification                │
│                                            │
│  Tile 1  ─┐                                │
│  Tile 2  ─┤                                │
│  Tile 3  ─┼─→ ThreadPoolExecutor ─→ Results│
│  Tile 4  ─┤                                │
│  ...     ─┤                                │
│  Tile N  ─┘                                │
└────────────────────────────────────────────┘

┌────────────────────────────────────────────┐
│      Independent Region Solving            │
│                                            │
│  Region 1 ─┐                               │
│  Region 2 ─┼─→ Process Pool ─→ Probabilities│
│  Region 3 ─┘                               │
└────────────────────────────────────────────┘
```

## Error Flow

```
Any Stage
    │
    ▼
┌─────────┐
│ Error?  │
└────┬────┘
     │ YES
     ▼
┌──────────────────┐
│ Log Error        │
│ (utils/logger)   │
└────┬─────────────┘
     │
     ▼
┌──────────────────┐
│ Update Console   │
│ with Error Msg   │
└────┬─────────────┘
     │
     ▼
┌──────────────────┐
│ Keep App Running │
│ (Don't crash)    │
└──────────────────┘
```

## Configuration Flow

```
┌─────────────┐
│ config.yaml │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│ Config.load()   │
│ (singleton)     │
└──────┬──────────┘
       │
       ├─→ AppWindow (transparency)
       │
       ├─→ BoardDetector (thresholds)
       │
       ├─→ TileClassifier (confidence)
       │
       ├─→ ProbabilitySolver (max_configs)
       │
       └─→ OverlayWindow (colors, opacity)
```

## Summary

This data flow shows:
1. **Clear transformations** at each stage
2. **Minimal coupling** between components
3. **Single direction** data flow (no circular dependencies)
4. **Easy to test** each component independently
5. **Easy to optimize** (parallel processing points identified)

Each arrow represents a well-defined interface, making the system:
- **Debuggable**: Can inspect data at any stage
- **Testable**: Can mock any component
- **Maintainable**: Changes localized to single components
- **Extensible**: Can insert new processing stages
