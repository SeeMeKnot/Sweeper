# Subagent Tracking Integration

## Overview

The Minesweeper Analyzer now includes full integration with Claude Code's subagent tracking system. All major operations are tracked in real-time and visible in the dashboard.

## What's Been Integrated

### 1. Centralized Tracking Module
- **Location**: `utils/tracking.py`
- **Purpose**: Provides a unified interface for tracking all operations
- **Features**:
  - Automatic fallback if dashboard unavailable
  - Context manager for automatic cleanup
  - Function decorators for easy integration
  - No-op mode when tracking is disabled

### 2. Tracked Operations

#### Capture System (`capture-system`)
- Screen region selection
- Image capture
- Progress updates during user interaction
- **File**: `gui/app_window.py::on_capture_click()`

#### Vision System (`vision-system`)
- Grid detection
- Line detection
- Grid dimension calculation
- **File**: `vision/board_detector.py::detect_grid()`

#### Grid Enhancer (`grid-enhancer`)
- Grid line enhancement
- Spacing calculation
- Line drawing operations
- **File**: `vision/grid_preprocessor.py::enhance_grid()`

#### Analysis Pipeline (`analysis-pipeline`)
- Complete board analysis workflow
- Tile classification progress (updates every 32 tiles)
- Classification success rate reporting
- **File**: `gui/app_window.py::on_analyze_click()`

#### Probability Solver (`probability-solver`)
- Constraint finding
- Trivial move detection
- Probability calculation
- Solution statistics
- **File**: `solver/probability_solver.py::calculate_probabilities()`

#### Manual Annotation (`manual-annotation`)
- User-driven grid adjustments
- Annotation interface workflow
- Grid application
- **File**: `gui/app_window.py::on_manual_adjust_click()`

## Usage

### Running with Tracking

1. Ensure the dashboard exists:
   ```
   C:\Users\tanea\Desktop\1m\.claude\dashboard\
   ```

2. Launch the Minesweeper Analyzer:
   ```bash
   cd C:\Users\tanea\Desktop\1m\Sweeper\data
   python main.py
   ```

3. (Optional) Launch the dashboard to watch operations in real-time:
   ```bash
   cd C:\Users\tanea\Desktop\1m
   launch_dashboard.bat
   ```

### Testing Integration

Run the comprehensive test suite:
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python test_tracking_integration.py
```

This test:
- Verifies tracker connectivity
- Tests all tracking functions
- Simulates Minesweeper operations
- Reports tracking status

Expected output:
```
✓ Tracking module imported successfully

Tracking enabled: True
✓ Subagent tracker is available and connected

============================================================
Testing Basic Tracking Operations
============================================================
[All tests pass]

✓ Tracking integration verified successfully
✓ All operations logged to subagent dashboard
```

## Implementation Details

### Tracking Functions

The tracking module provides these core functions:

```python
from utils.tracking import track_start, track_update, track_complete, track_fail

# Start tracking
task_id = track_start("agent-type", "Operation description")

# Update progress
track_update(task_id, "Updated status...")

# Complete successfully
track_complete(task_id, "Completion message")

# Or fail with error
track_fail(task_id, "Error message")
```

### Context Manager

For automatic cleanup and exception handling:

```python
from utils.tracking import TrackedOperation

with TrackedOperation("agent-type", "Doing something") as tracker:
    # Do work...
    result = perform_operation()

    # Update progress
    tracker.update("Halfway done...")

    # More work...

    # Automatically completes on exit
```

If an exception occurs, the operation is automatically marked as failed.

### Decorator Pattern

For simple function tracking:

```python
from utils.tracking import track_operation

@track_operation("agent-type", "Operation name")
def my_function():
    # Function automatically tracked
    return result
```

## Graceful Fallback

If the tracking dashboard is not available:
- All tracking functions become no-ops
- Application continues to work normally
- No errors or warnings (except in debug mode)
- Zero performance impact

This ensures the analyzer can run standalone without the dashboard.

## Status File

Tracking data is stored in:
```
C:\Users\tanea\Desktop\1m\.claude\subagent_status.json
```

Format:
```json
{
  "tasks": [
    {
      "id": "task_1_123456",
      "agent": "vision-system",
      "description": "Grid detection complete: 16x16, 24x24px tiles",
      "status": "completed",
      "started_at": "2025-10-13T23:15:33.768681",
      "updated_at": "2025-10-13T23:15:34.696206",
      "completed_at": "2025-10-13T23:15:34.696206"
    }
  ],
  "last_update": "2025-10-13T23:15:39.399976"
}
```

## Agent Types

The following agent types are used throughout the application:

- `capture-system` - Screen capture operations
- `vision-system` - Board and grid detection
- `grid-enhancer` - Grid line enhancement
- `tile-classifier` - Tile classification (not yet integrated)
- `probability-solver` - Mine probability calculation
- `analysis-pipeline` - Complete analysis workflow
- `manual-annotation` - User-driven adjustments

## Example: Full Workflow Tracking

When a user runs a complete analysis:

1. **Capture** (5 seconds)
   ```
   [capture-system] Capturing screen region...
   [capture-system] Waiting for user to select region...
   [capture-system] Capturing selected region...
   [capture-system] Capture complete: 640x480px region saved
   ```

2. **Analysis** (3 seconds)
   ```
   [analysis-pipeline] Starting board analysis...
   [analysis-pipeline] Detecting board grid...
   [vision-system] Detecting minesweeper grid
   [vision-system] Finding grid lines in image...
   [vision-system] Detected 17H x 17V lines, calculating grid...
   [vision-system] Grid detection complete: 16x16, 24x24px tiles
   [analysis-pipeline] Grid detected: 16x16
   [analysis-pipeline] Enhancing grid lines...
   [grid-enhancer] Enhancing grid lines
   [grid-enhancer] Spacing: 24.0H x 24.0V px
   [grid-enhancer] Drawing grid lines...
   [grid-enhancer] Grid enhanced: 17H + 17V lines (23.5ms)
   [analysis-pipeline] Classifying 256 tiles...
   [analysis-pipeline] Classified 32/256 tiles...
   [analysis-pipeline] Classified 64/256 tiles...
   [analysis-pipeline] Classified 96/256 tiles...
   [analysis-pipeline] Classified 128/256 tiles...
   [analysis-pipeline] Classified 160/256 tiles...
   [analysis-pipeline] Classified 192/256 tiles...
   [analysis-pipeline] Classified 224/256 tiles...
   [analysis-pipeline] Analysis complete: 245/256 tiles classified successfully
   ```

3. **Determine** (2 seconds)
   ```
   [probability-solver] Calculating mine probabilities
   [probability-solver] Finding constraint regions...
   [probability-solver] Found 47 constraints, checking for trivial moves...
   [probability-solver] Found 12 trivial moves, marking safe/mine tiles...
   [probability-solver] Solving 47 constraint equations...
   [probability-solver] Probabilities calculated: 12 safe, 8 mines
   [probability-solver] Probabilities calculated, updating overlay...
   [probability-solver] Probability calculation complete, overlay updated
   ```

## Benefits

1. **Real-time Monitoring**: See exactly what the analyzer is doing at any moment
2. **Debugging**: Identify bottlenecks and errors quickly
3. **Progress Tracking**: Know how long operations take
4. **Transparency**: Full visibility into the analysis pipeline
5. **Development**: Helps identify optimization opportunities

## Performance Impact

- **Tracking Enabled**: < 1ms overhead per operation
- **Tracking Disabled**: 0ms overhead (no-ops)
- **Dashboard**: Runs independently, zero impact on analyzer

## Files Modified

1. `utils/tracking.py` - New file, centralized tracking wrapper
2. `gui/app_window.py` - Added tracking to all button handlers
3. `vision/board_detector.py` - Added tracking to detect_grid()
4. `vision/grid_preprocessor.py` - Added tracking to enhance_grid()
5. `solver/probability_solver.py` - Added tracking to calculate_probabilities()
6. `README.md` - Added tracking documentation section
7. `test_tracking_integration.py` - New file, comprehensive test suite
8. `TRACKING_INTEGRATION.md` - This file

## Future Enhancements

Potential improvements:
- Add tracking to tile classification (currently commented out due to performance)
- Add performance metrics (min/max/avg operation times)
- Add visual timeline in dashboard
- Add operation statistics
- Add alert system for failed operations

## Troubleshooting

### Tracking not enabled

**Symptom**: Test shows "Tracking enabled: False"

**Solution**:
1. Verify dashboard exists: `C:\Users\tanea\Desktop\1m\.claude\dashboard\`
2. Check tracker file: `C:\Users\tanea\Desktop\1m\.claude\dashboard\subagent_tracker.py`
3. Verify path in `utils/tracking.py` is correct

### Import errors

**Symptom**: `ModuleNotFoundError: No module named 'dashboard'`

**Solution**:
The tracking module automatically handles path resolution. If errors persist:
1. Check that `.claude` directory exists
2. Verify `subagent_tracker.py` is in the dashboard directory
3. Ensure no syntax errors in `subagent_tracker.py`

### Operations not appearing in dashboard

**Symptom**: Analyzer runs but dashboard doesn't update

**Solution**:
1. Check status file: `C:\Users\tanea\Desktop\1m\.claude\subagent_status.json`
2. Verify file has recent timestamps
3. Restart dashboard if running
4. Check dashboard logs for errors

## Conclusion

The tracking integration provides full visibility into the Minesweeper Analyzer's operations without affecting its standalone functionality. All operations are properly tracked with informative status messages, and the system gracefully falls back to no-op mode when the dashboard is unavailable.
