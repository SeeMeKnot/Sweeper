# Phase 4: Enhanced Data Capture - Quick Start Guide

## What Changed?

The annotation tool now **automatically captures board states** while you label tiles. This happens behind the scenes with zero extra effort from you!

### Before (v1.0):
- Grid lines + Tile colors only
- No board state information

### After (v2.0):
- Grid lines + Tile colors (same as before)
- **+ Board state snapshot** (which tiles are revealed/covered/flagged)
- **+ Ground truth support** (what's under covered tiles - future feature)
- All automatic!

---

## For Regular Users

### Nothing Changes in Your Workflow!

1. Open annotation tool
2. Adjust grid lines
3. Click "Confirm Grid"
4. Label tiles
5. Click "Save Training Data"

**That's it!** The board state is captured automatically in steps 3-4.

### What You'll Notice

- New indicator shows: `"Captured: X tiles"`
- Save dialog says: `"Training Data Saved (v2.0)!"`
- Files are named: `unified_training_20251014_123456_v2.json`

### Your Old Data Still Works!

All your existing v1.0 training files continue to work perfectly. The system reads both v1.0 and v2.0 files automatically.

---

## For Developers

### Using v2.0 Data in Code

```python
from utils.training_data_loader import TrainingDataLoader

# Load all training data (v1.0 + v2.0)
loader = TrainingDataLoader()

# Check what you have
print(loader.get_training_summary())
# Shows: "v1.0 files: 9, v2.0 files: 2"

# Get v2.0 board states
board_states = loader.get_all_board_states()

for state in board_states:
    rows = state['rows']
    cols = state['cols']
    tiles = state['tiles']  # Dict: "row,col" -> tile_state

    # tile_state encoding:
    # 0-8: revealed number
    # 9: flagged
    # 10: covered
    # -1: unknown

    # Use this for pattern/constraint learning
    for pos, tile_state in tiles.items():
        row, col = map(int, pos.split(','))
        # Process tile...
```

### Creating v2.0 Data Programmatically

```python
from utils.training_data_v2_writer import (
    BoardStateSnapshot,
    MoveRecord,
    TrainingDataV2Writer
)

# Create board state
snapshot = BoardStateSnapshot(rows=16, cols=16)
snapshot.set_tile(0, 0, 1)    # Number 1 at (0,0)
snapshot.set_tile(0, 1, 10)   # Covered at (0,1)
snapshot.set_tile(0, 2, 9)    # Flagged at (0,2)

# Optionally add ground truth
snapshot.set_ground_truth(0, 1, False)  # (0,1) is not a mine

# Create training data
writer = TrainingDataV2Writer()
training_data = writer.create_training_data(
    grid_config={...},
    tile_labels={...},
    board_states=[snapshot]
)

# Save
writer.save_training_data(training_data)
```

### Integration with Learning Engines

**Pattern Engine:**
```python
from learning.pattern_engine import PatternRecognitionEngine

engine = PatternRecognitionEngine()

# Get board states for learning
learning_data = loader.get_board_states_for_learning()

for tiles, ground_truth in learning_data:
    # Convert tiles to BoardState
    # Extract patterns
    # Learn from outcomes
    pass
```

**Constraint Engine:**
```python
from learning.constraint_engine import ConstraintLearningEngine

engine = ConstraintLearningEngine()

# Extract constraints from board states
for state in board_states:
    # Parse tiles
    # Extract constraints
    # Update weights based on outcomes
    pass
```

---

## Migrating Existing Data

Want to upgrade your v1.0 files to v2.0 format?

### Option 1: Automatic (Recommended)
**Do nothing!** New annotations will be v2.0. Old files still work.

### Option 2: Manual Migration
```bash
# Create v2.0 versions (keeps originals)
cd Sweeper/data
python utils/migrate_v1_to_v2.py

# Validate
python utils/migrate_v1_to_v2.py --validate-only
```

**Result:**
- Original: `unified_training_20251014_123456.json` (v1.0)
- Migrated: `unified_training_20251014_123456_v2.json` (v2.0)

**Note:** Migrated files will have empty `board_states` arrays since v1.0 didn't capture this. Only new annotations will have board states.

---

## Testing

### Quick Test
```bash
cd Sweeper/data
python test_phase4.py
```

Expected output:
```
✓ PASS: Board State Snapshot
✓ PASS: Move Record
✓ PASS: v2.0 Writer
✓ PASS: Data Loader Compatibility
✓ PASS: Migration Utility
✓ PASS: v2.0 File Structure

Results: 6/6 tests passed
🎉 All tests passed!
```

### Manual Test
1. Run annotation tool
2. Label a few tiles
3. Look for `"Captured: X tiles"` in UI
4. Save training data
5. Check file ends with `_v2.json`
6. Open file and verify `schema_version: "2.0"`

---

## File Structure

### v2.0 Training Data File

```
unified_training_20251014_123456_v2.json
├── schema_version: "2.0"
├── timestamp
├── grid_config
│   ├── h_lines
│   ├── v_lines
│   ├── rows
│   └── cols
├── tile_labels
│   ├── total_tiles
│   └── labels (color profiles)
├── board_states [NEW in v2.0]
│   └── [
│         {
│           rows, cols, timestamp,
│           tiles: {"0,0": 1, "0,1": 10, ...},
│           ground_truth: {"0,1": false, ...}
│         }
│       ]
├── move_records [NEW in v2.0]
│   └── [ ... ]
└── metadata
    └── format_version, features, etc.
```

### Tile State Codes

| Code | Meaning |
|------|---------|
| 0-8  | Revealed number (0=empty, 1-8=adjacent mines) |
| 9    | Flagged tile |
| 10   | Covered tile |
| -1   | Unknown/invalid |

---

## Troubleshooting

### "No board_states in my v2.0 file"
- This is OK if file was migrated from v1.0
- New annotations will populate board_states

### "Still seeing v1.0 files after update"
- Old files stay v1.0 (for compatibility)
- New saves will be v2.0
- Run migration utility to convert if desired

### "Data loader shows v1.0=9, v2.0=0"
- Normal if you haven't created new annotations yet
- Create one annotation to test v2.0
- Both versions work simultaneously

### "Want to revert to v1.0"
- Edit `annotation_window.py`
- Set `self.enable_board_state_capture = False`
- (Not recommended - v2.0 has no downsides)

---

## What's Next?

### Immediate Use
Board states are now being captured. Learning engines can start using this data immediately for:
- Pattern recognition improvements
- Constraint weight learning
- Outcome-based training

### Future Enhancements (Phase 5+)
- Interactive "Mark Outcome" button
- Manual ground truth annotation
- Move sequence recording
- Real-time pattern highlighting
- AI vs. Human decision comparison

---

## Key Files

```
Sweeper/data/
├── utils/
│   ├── training_data_v2_writer.py      [NEW] Write v2.0 format
│   ├── training_data_loader.py         [UPDATED] Read v1.0+v2.0
│   └── migrate_v1_to_v2.py             [NEW] Migration tool
├── gui/
│   └── annotation_window.py            [UPDATED] Auto-capture
├── test_phase4.py                       [NEW] Test suite
├── PHASE4_ENHANCED_DATA_CAPTURE.md     Full documentation
└── PHASE4_QUICKSTART.md                This file
```

---

## Summary

**For Users:** Nothing changes. Board states captured automatically.

**For Developers:** Rich board state data now available for learning engines.

**For Everyone:** Backward compatible. Old data still works.

**Questions?** See `PHASE4_ENHANCED_DATA_CAPTURE.md` for full details.

---

**Phase 4 Status:** ✅ Complete and Tested

**Version:** 2.0

**Date:** 2025-10-14
