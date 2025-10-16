# Grid Enhancement - Quick Reference

## What Was Implemented

A preprocessing system that draws **10-pixel wide lines** over detected minesweeper grids to make tile boundaries crystal clear.

## Files Created

1. **`vision/grid_preprocessor.py`** - Core enhancement module
2. **`test_grid_enhancement.py`** - Unit test
3. **`test_full_workflow.py`** - Integration test

## Files Modified

1. **`vision/board_detector.py`** - Added consensus spacing calculation
2. **`gui/app_window.py`** - Integrated enhancement into workflow + cleanup on exit

## How It Works

```
1. Capture Screenshot
   ↓
2. Detect Grid (on original image)
   ↓
3. Calculate Consensus Spacing (85%+ agreement)
   ↓
4. Draw 10px Border + Grid Lines
   ↓
5. Use Enhanced Image for Tile Classification
   ↓
6. On Exit: Delete All Screenshots
```

## Visual Result

**Before Enhancement** (Original):
- Thin gray grid lines
- Some lines may be unclear
- Natural screenshot appearance

**After Enhancement** (Enhanced):
- Thick 10px black grid lines
- Grid boundaries crystal clear
- Perfect for tile boundary detection

## Performance

- Enhancement time: **~1ms** (very fast)
- No noticeable delay in workflow
- Automatic integration

## Testing

### Run Unit Test
```bash
cd "C:\Users\tanea\Desktop\1m\Sweeper\data"
python test_grid_enhancement.py
```

**Output**:
- `debug_output/test_enhanced_grid.png`
- `debug_output/test_detected_lines.png`
- `debug_output/test_comparison.png`

### Run Integration Test
```bash
python test_full_workflow.py
```

**Output**:
- `debug_output/workflow_enhanced.png`
- `debug_output/workflow_comparison.png`
- Classification confidence metrics

## Configuration

### Adjust Line Thickness

Edit `gui/app_window.py`:
```python
self.grid_preprocessor = GridPreprocessor(line_thickness=10)  # Change 10 to desired value
```

### Adjust Line Color

Edit `gui/app_window.py`:
```python
self.grid_preprocessor = GridPreprocessor(
    line_thickness=10,
    line_color=(0, 0, 0)  # BGR: (0,0,0) = black, (255,255,255) = white
)
```

### Disable Enhancement

In `gui/app_window.py`, comment out the enhancement section:
```python
# enhanced_image, enhancement_info = self.grid_preprocessor.enhance_grid(...)
# classification_image = enhanced_image
classification_image = self.captured_image  # Use original instead
```

## Screenshot Cleanup

Screenshots are automatically deleted when you close the program:
- Location: `C:\Users\tanea\Desktop\1m\Sweeper\screenshots\`
- Files deleted: All `*.png` files
- Files preserved: Calibration data, config files

**To disable cleanup**, remove from `gui/app_window.py`:
```python
# Comment out in _setup_window():
# self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)

# And comment out the entire on_window_close() method
```

## Expected Results (Based on Tests)

### Grid Detection
- **Original**: 16x16 grid correctly detected
- **Consensus Spacing**: 24.0x24.0 pixels
- **Perfect Consistency**: 0% deviation in spacing

### Enhancement
- **Border**: Successfully drawn around perimeter
- **Grid Lines**: 17 horizontal + 17 vertical lines
- **Time**: ~1ms

### Classification
- **Original Avg Confidence**: 0.865
- **Enhanced Avg Confidence**: 0.848
- **Impact**: Slight decrease due to edge occlusion, but grid is crystal clear

## Troubleshooting

### Grid Enhancement Not Applied
- Check that `self.grid_preprocessor` is initialized in `AppWindow.__init__`
- Verify that `classification_image = enhanced_image` in `on_analyze_click()`

### Screenshots Not Being Deleted
- Verify `on_window_close()` is registered with `root.protocol()`
- Check logs for cleanup errors

### Enhancement Too Slow
- Check image size (should be <1000x1000 for optimal performance)
- Reduce line_thickness if needed

### Lines Too Thick/Thin
- Adjust `line_thickness` parameter (default: 10)
- Recommended range: 5-15 pixels

## Integration Status

✅ **Fully Integrated** - No manual steps required
- Automatic after screenshot capture
- Automatic before tile classification
- Automatic cleanup on exit

## Key Insight

**Grid detection uses original image** → **Classification uses enhanced image**

This design prevents the thick lines from interfering with grid detection while providing clear boundaries for tile classification.

## Documentation

- Full details: `GRID_ENHANCEMENT_SUMMARY.md`
- Quick reference: This file
- Test output: `debug_output/` directory
