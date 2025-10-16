# Phase 4: Enhanced Data Capture - Implementation Summary

## Overview

Phase 4 implements enhanced data capture in the training workflow to collect board states for learning engines (Pattern Engine, Constraint Engine). This extends the unified training format from v1.0 to v2.0 with full board state snapshots.

**Date:** 2025-10-14
**Status:** Complete
**Version:** 2.0

---

## What's New in v2.0

### Enhanced Training Data Format

The v2.0 format extends v1.0 with:

1. **Board State Snapshots**: Complete board state at specific points in time
   - Revealed tiles (0-8)
   - Covered tiles (state 10)
   - Flagged tiles (state 9)
   - Ground truth annotations (what's actually under covered tiles)

2. **Move Records**: Track moves and their outcomes
   - Before/after state tracking
   - Move type (reveal, flag, unflag, chord)
   - Outcome tracking (safe, mine, numbers_revealed)

3. **Schema Versioning**: Explicit version field for future compatibility

4. **Backward Compatibility**: v1.0 files continue to work

### Schema Comparison

#### v1.0 Format:
```json
{
  "timestamp": "2025-10-14T01:28:07",
  "grid_config": { ... },
  "tile_labels": { ... }
}
```

#### v2.0 Format:
```json
{
  "schema_version": "2.0",
  "timestamp": "2025-10-14T03:02:08",
  "grid_config": { ... },
  "tile_labels": { ... },
  "board_states": [
    {
      "rows": 16,
      "cols": 16,
      "timestamp": "2025-10-14T03:02:08",
      "tiles": {
        "0,0": 1,      // Revealed number 1
        "0,1": 10,     // Covered
        "0,2": 9       // Flagged
      },
      "ground_truth": {
        "0,1": false   // Not a mine
      }
    }
  ],
  "move_records": [ ... ],
  "metadata": {
    "format_version": "2.0",
    "description": "Enhanced training data with board state capture"
  }
}
```

---

## Implementation Details

### 1. Enhanced Training Data Writer (`training_data_v2_writer.py`)

**Location:** `C:\Users\tanea\Desktop\1m\Sweeper\data\utils\training_data_v2_writer.py`

**Key Classes:**

- **`BoardStateSnapshot`**: Represents a complete board state
  - `set_tile(row, col, state)`: Set tile state
  - `set_ground_truth(row, col, is_mine)`: Annotate ground truth
  - `to_dict()` / `from_dict()`: Serialization

- **`MoveRecord`**: Records a move and its outcome
  - Before/after state tracking
  - Outcome annotation

- **`TrainingDataV2Writer`**: Main writer class
  - `create_training_data()`: Create v2.0 structure
  - `save_training_data()`: Save to JSON
  - `create_summary()`: Generate human-readable summary

**Tile State Encoding:**
- `-1`: Unknown
- `0-8`: Revealed number
- `9`: Flagged
- `10`: Covered

### 2. Modified Annotation Window (`annotation_window.py`)

**Location:** `C:\Users\tanea\Desktop\1m\Sweeper\data\gui\annotation_window.py`

**Changes:**

1. **Auto-Capture**: Board states are automatically captured when user labels tiles
2. **UI Feedback**: Shows "Captured: X tiles" indicator
3. **v2.0 Integration**: Uses `TrainingDataV2Writer` when saving
4. **Minimal Friction**: No extra user actions required

**Key Methods:**
- `_initialize_board_state_snapshot()`: Initialize when grid confirmed
- `_update_board_state_from_labels()`: Auto-update on tile labeling
- `_update_capture_info()`: Update UI feedback
- `_save_unified_training_data()`: Save in v2.0 format

**User Workflow:**
1. Adjust grid lines (unchanged)
2. Confirm grid → **Board state initialized automatically**
3. Label tiles → **Board state updates automatically**
4. Save training data → **v2.0 format with board state**

### 3. Enhanced Data Loader (`training_data_loader.py`)

**Location:** `C:\Users\tanea\Desktop\1m\Sweeper\data\utils\training_data_loader.py`

**Features:**

- **Backward Compatibility**: Reads both v1.0 and v2.0 files
- **Automatic Detection**: Identifies schema version from file
- **Aggregation**: Combines data from multiple files

**New Methods:**
- `get_all_board_states()`: Get all board state snapshots
- `get_all_move_records()`: Get all move records
- `get_board_states_for_learning()`: Format for pattern/constraint engines
- `has_v2_data()`: Check if v2.0 data available

**Usage Example:**
```python
from utils.training_data_loader import TrainingDataLoader

loader = TrainingDataLoader()

# Check version mix
print(loader.get_training_summary())
# Output shows: "v1.0 files: 9, v2.0 files: 2"

# Get v2.0 specific data
board_states = loader.get_all_board_states()
for state in board_states:
    tiles = state['tiles']
    ground_truth = state.get('ground_truth', {})
    # Feed to pattern/constraint engine
```

### 4. Migration Utility (`migrate_v1_to_v2.py`)

**Location:** `C:\Users\tanea\Desktop\1m\Sweeper\data\utils\migrate_v1_to_v2.py`

**Purpose:** Convert existing v1.0 files to v2.0 format

**Usage:**
```bash
# Dry run - creates new files with _v2 suffix
python migrate_v1_to_v2.py

# In-place migration with backups
python migrate_v1_to_v2.py --in-place

# Validation only
python migrate_v1_to_v2.py --validate-only
```

**Features:**
- Automatic v1.0 file detection
- Adds schema_version field
- Creates empty board_states/move_records arrays
- Optional backup creation
- Validation mode

**Note:** Migrated files will have empty `board_states` arrays since v1.0 didn't capture this data. New annotations will populate these fields.

---

## Integration with Learning Engines

### Pattern Engine Integration

The Pattern Engine can now learn from board states:

```python
from utils.training_data_loader import get_training_loader
from learning.pattern_engine import PatternRecognitionEngine

loader = get_training_loader()
engine = PatternRecognitionEngine()

# Get board states for learning
learning_data = loader.get_board_states_for_learning()

for tiles, ground_truth in learning_data:
    # Convert to BoardState
    # Extract patterns
    # Learn from outcomes
    pass
```

### Constraint Engine Integration

The Constraint Engine can use board states to improve scoring:

```python
from utils.training_data_loader import get_training_loader
from learning.constraint_engine import ConstraintLearningEngine

loader = get_training_loader()
engine = ConstraintLearningEngine()

# Extract constraints from board states
board_states = loader.get_all_board_states()
for state in board_states:
    # Extract constraints
    # Track outcomes
    # Update weights
    pass
```

---

## File Locations

```
Sweeper/data/
├── utils/
│   ├── training_data_v2_writer.py      [NEW] v2.0 writer
│   ├── training_data_loader.py         [MODIFIED] v2.0 reader
│   └── migrate_v1_to_v2.py             [NEW] Migration utility
├── gui/
│   └── annotation_window.py            [MODIFIED] Auto-capture
├── training_data/
│   ├── unified_training_*_v2.json      [NEW] v2.0 format files
│   ├── unified_training_*.json         [EXISTING] v1.0 files
│   └── *.backup                        [OPTIONAL] Backups
└── PHASE4_ENHANCED_DATA_CAPTURE.md     [THIS FILE]
```

---

## Testing

### Manual Testing

1. **Test Board State Capture:**
   ```bash
   # Run annotation window
   # Confirm grid
   # Label some tiles
   # Verify "Captured: X tiles" shows in UI
   # Save training data
   # Check JSON file has board_states array
   ```

2. **Test Backward Compatibility:**
   ```python
   from utils.training_data_loader import TrainingDataLoader

   loader = TrainingDataLoader()
   print(loader.get_training_summary())
   # Should show both v1.0 and v2.0 files
   ```

3. **Test Migration:**
   ```bash
   python utils/migrate_v1_to_v2.py
   # Check new _v2.json files created
   # Verify original files unchanged
   ```

### Automated Testing

Run the inline tests:
```bash
# Test v2.0 writer
python utils/training_data_v2_writer.py

# Expected output:
# - Snapshot created: 16x16
# - Move recorded: reveal at (5, 5)
# - Schema version: 2.0
# - Summary generated
```

---

## Example v2.0 Training Data

```json
{
  "schema_version": "2.0",
  "timestamp": "2025-10-14T03:02:08.255011",
  "grid_config": {
    "h_lines": [5.0, 29.0, 54.0, 77.0],
    "v_lines": [4.0, 29.0, 53.0, 77.0],
    "rows": 3,
    "cols": 3,
    "line_thickness": 2
  },
  "tile_labels": {
    "total_tiles": 2,
    "labels": {
      "1": {
        "count": 1,
        "mean_rgb": [96.0, 140.0, 147.0],
        "std_rgb": [1.5, 3.0, 3.0],
        "samples": [[96, 140, 147]]
      },
      "covered": {
        "count": 1,
        "mean_rgb": [80.0, 80.0, 80.0],
        "std_rgb": [1.0, 1.0, 1.0],
        "samples": [[80, 80, 80]]
      }
    }
  },
  "board_states": [
    {
      "rows": 3,
      "cols": 3,
      "timestamp": "2025-10-14T03:02:08",
      "tiles": {
        "0,0": 1,
        "0,1": 10,
        "0,2": 10,
        "1,0": 10,
        "1,1": 10,
        "1,2": 10,
        "2,0": 10,
        "2,1": 10,
        "2,2": 10
      },
      "ground_truth": null
    }
  ],
  "move_records": [],
  "metadata": {
    "format_version": "2.0",
    "description": "Enhanced training data with board state capture",
    "features": [
      "board_state_snapshots",
      "move_tracking",
      "ground_truth_annotations",
      "backward_compatible_v1.0"
    ]
  }
}
```

---

## Future Enhancements

### Phase 5 Possibilities:

1. **Interactive Outcome Marking**: Add "Mark Outcome" button to annotation window
   - After labeling, mark what happened when tile was revealed
   - Populate ground_truth field

2. **Move Sequence Recording**: Record actual gameplay sequences
   - Before/after snapshots for each move
   - Full game replay capability

3. **Probability Annotations**: Let users mark probability estimates
   - Human intuition data for comparison
   - Calibration of AI confidence

4. **Pattern Highlighting**: Show learned patterns in annotation window
   - Visualize what the AI has learned
   - Allow manual correction of patterns

---

## Migration Path

For existing users with v1.0 data:

1. **No Action Required**: v1.0 files continue to work
2. **Optional Migration**: Run migration utility to add v2.0 structure
3. **New Annotations**: Future annotations automatically use v2.0
4. **Gradual Transition**: System works with mix of v1.0 and v2.0

**Recommended:**
```bash
# Create v2 versions (keeps originals)
python utils/migrate_v1_to_v2.py

# Verify
python utils/migrate_v1_to_v2.py --validate-only
```

---

## Benefits

1. **Better Learning**: Pattern and Constraint engines can learn from actual board states
2. **Ground Truth**: Annotate what's actually under covered tiles
3. **Move Analysis**: Understand which moves were good/bad and why
4. **Minimal Friction**: Automatic capture, no extra user effort
5. **Future-Proof**: Schema versioning for easy future extensions
6. **Backward Compatible**: Existing v1.0 data still works

---

## Conclusion

Phase 4 successfully implements enhanced data capture with:
- ✅ v2.0 training data format with board states
- ✅ Automatic board state capture in annotation window
- ✅ Backward compatible data loader
- ✅ Migration utility for existing data
- ✅ Minimal user friction
- ✅ Ready for Pattern/Constraint engine integration

**Next Steps:**
- Integrate board states into Pattern Engine learning
- Add constraint extraction from board states
- Implement outcome-based learning loops
- Add interactive outcome marking UI

---

## Contact & Support

For questions about Phase 4 implementation:
- Review inline code documentation
- Check inline tests in each module
- Examine example JSON files in training_data/
