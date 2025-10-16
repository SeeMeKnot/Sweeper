# Minesweeper Analyzer

A computer vision-based Minesweeper solver that captures, analyzes, and calculates mine probabilities in real-time.

## Features

- Screen region capture with interactive selection
- Automatic board detection (supports all grid sizes)
- Tile classification using computer vision
- Probability-based solver using constraint satisfaction
- Transparent click-through overlay with probability heatmap
- Real-time probability visualization
- Integrated subagent tracking for real-time operation monitoring

## Installation

### Prerequisites

- Python 3.8 or higher
- Windows (Linux/macOS support coming soon)

### Setup

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Running the Application

```bash
python main.py
```

### Workflow

1. **Capture**: Click "Capture" and draw a rectangle around your Minesweeper board
2. **Analyze**: Click "Analyze" to detect the grid and classify tiles
3. **Determine**: Click "Determine" to calculate probabilities and display overlay

### Controls

- **Capture Button**: Select screen region containing the board
- **Analyze Button**: Process the captured image and detect board state
- **Determine Button**: Calculate mine probabilities and show overlay
- **ESC**: Cancel region selection

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed architecture documentation.

### Project Structure

```
Sweeper/data/
├── main.py                  # Entry point
├── config.yaml              # Configuration
├── requirements.txt         # Dependencies
│
├── gui/                     # GUI components
│   ├── app_window.py       # Main window
│   ├── overlay_window.py   # Transparent overlay
│   └── selection_window.py # Region selection
│
├── capture/                 # Screen capture
│   └── screen_capture.py
│
├── vision/                  # Computer vision
│   ├── board_detector.py   # Grid detection
│   ├── tile_classifier.py  # Tile classification
│   └── image_preprocessor.py
│
├── solver/                  # Probability solver
│   ├── board_state.py      # Board representation
│   ├── probability_solver.py
│   └── constraint_solver.py
│
├── utils/                   # Utilities
│   ├── config.py
│   ├── logger.py
│   ├── platform_utils.py
│   └── tracking.py          # Subagent tracking integration
│
└── templates/               # Template images
    ├── classic/
    └── modern/
```

## Development

### Phase 1: Screen Capture (Current)

- Basic GUI with buttons
- Screen region selection
- Image capture

### Phase 2: Vision System

- Grid detection using edge detection and Hough transforms
- Tile classification using template matching
- Board state representation

### Phase 3: Solver

- Constraint satisfaction problem formulation
- Probability calculation
- Trivial move detection

### Phase 4: Overlay

- Transparent window creation
- Click-through implementation
- Probability heatmap visualization

### Phase 5: Polish

- Performance optimization
- Error handling
- Testing

## Subagent Tracking Dashboard

The Minesweeper Analyzer integrates with Claude Code's subagent tracking system to provide real-time monitoring of all operations.

### Tracked Operations

The following operations are tracked in real-time:

- **Capture System**: Screen region selection and capture
- **Vision System**: Grid and board detection
- **Grid Enhancer**: Grid line enhancement and preprocessing
- **Tile Classifier**: Tile classification progress (updates every 32 tiles)
- **Probability Solver**: Constraint solving and probability calculation
- **Manual Annotation**: User-driven grid adjustments

### Launching the Dashboard

To view real-time operation tracking:

1. Open a terminal in the project root directory
2. Run the dashboard launcher:
   ```bash
   cd C:\Users\tanea\Desktop\1m
   launch_dashboard.bat
   ```
3. The dashboard will display all active and recent operations

### Dashboard Location

- **Dashboard Files**: `C:\Users\tanea\Desktop\1m\.claude\dashboard\`
- **Status File**: `C:\Users\tanea\Desktop\1m\.claude\subagent_status.json`
- **Tracker Module**: `.claude\dashboard\subagent_tracker.py`

### Testing Tracking Integration

To verify tracking is working correctly:

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python test_tracking_integration.py
```

This will run a comprehensive test suite that:
- Verifies tracker connectivity
- Tests all tracking functions
- Simulates Minesweeper operations
- Reports tracking status

### Graceful Fallback

If the tracking dashboard is not available, the application will continue to work normally. All tracking calls will be no-ops, ensuring the analyzer functions independently of the dashboard.

## Configuration

Edit `config.yaml` to customize:

- Window transparency
- Detection thresholds
- Solver parameters
- Overlay colors
- Logging settings

## Troubleshooting

### Grid detection fails
- Adjust `canny_threshold1` and `canny_threshold2` in config.yaml
- Ensure good contrast between grid lines and tiles
- Try capturing a larger region

### Tile classification incorrect
- Create custom templates in `templates/` directory
- Adjust `confidence_threshold` in config.yaml
- Ensure tiles are clearly visible

### Overlay not click-through
- Only works on Windows currently
- Restart application if overlay blocks clicks
- Check Windows permissions

## Technical Details

### Grid Detection
- Uses Canny edge detection
- Applies Hough Line Transform
- Clusters similar lines
- Calculates tile positions

### Tile Classification
- Color-based detection for covered/uncovered
- Template matching for numbers and symbols
- Feature extraction for ambiguous cases

### Probability Solver
- Constraint satisfaction problem (CSP)
- Enumerates valid mine configurations
- Calculates frequency-based probabilities
- Optimizes using region partitioning

## Limitations

- Currently Windows-only for click-through feature
- Performance degrades for very large boards (>30x30)
- Requires clear, unobstructed view of board
- Template matching may need customization per game version

## Future Enhancements

- Auto-play mode
- Multiple Minesweeper variant support
- Machine learning-based tile classification
- Cross-platform click-through
- Statistics and analytics
- Recording and replay

## License

This is a prototype/educational project.

## Credits

Built with:
- OpenCV for computer vision
- NumPy for numerical operations
- Pillow for image processing
- mss for screen capture
- tkinter for GUI

## Contact

For issues, questions, or contributions, please refer to the project documentation.
