# Grid Annotation System Guide

## Overview

The Interactive Grid Annotation System allows you to manually adjust detected grid lines on Minesweeper screenshots. This gives you full control over grid detection when auto-detection fails or needs refinement.

## Features

### 1. Drawing Tools
- **Select/Move (S)**: Click and drag lines to reposition them
- **Add Horizontal (H)**: Click to place horizontal gridlines
- **Add Vertical (V)**: Click to place vertical gridlines
- **Delete Line (Delete)**: Remove selected lines

### 2. Visual Feedback
- **Auto-detected lines**: Yellow dashed (50% opacity) - suggested by auto-detection
- **User-drawn lines**: Green solid (100% opacity) - your manual adjustments
- **Hover highlight**: Blue when mouse hovers over a line
- **Selected line**: Red when a line is selected

### 3. Line Properties
- **Thickness Slider**: Adjust line thickness from 1-10px (default: 2px)
- **Real-time preview**: See changes instantly
- **Grid information**: Live display of grid dimensions and tile sizes

### 4. Edit Controls
- **Undo (Ctrl+Z)**: Undo last 10 actions
- **Redo (Ctrl+Y)**: Redo undone actions
- **Delete Line (Delete)**: Remove selected line
- **Clear All Lines**: Remove all user-drawn lines
- **Reset to Auto**: Restore auto-detected lines

### 5. Action Buttons
- **Use This Grid**: Apply manual grid to analysis pipeline
- **Save Annotated Image**: Export image with visible grid lines
- **Export as Dataset**: Save as training data with JSON metadata
- **Cancel**: Discard changes and close

## Workflow

### Standard Workflow
1. **Capture** → Capture screenshot of Minesweeper board
2. **Manual Adjust** → Opens annotation window with auto-detected lines
3. Adjust lines manually using drawing tools
4. **Use This Grid** → Apply manual grid
5. **Analyze** → Continues with tile classification
6. **Determine** → Shows probability heatmap

### Quick Tips
- Press **H** to switch to Add Horizontal mode
- Press **V** to switch to Add Vertical mode
- Press **S** to switch to Select/Move mode
- Press **Delete** to remove selected line
- Press **Esc** to cancel and close
- Right-click on a line to delete it quickly

## Dataset Export

When you click "Export as Dataset", the system creates:

### JSON Metadata File
```json
{
  "image_path": "path/to/grid_annotation_20251013_223000.png",
  "original_screenshot": "path/to/original.png",
  "grid_type": "manual",
  "horizontal_lines": [10, 34, 58, 82, ...],
  "vertical_lines": [15, 39, 63, 87, ...],
  "grid_size": {
    "rows": 16,
    "cols": 16
  },
  "tile_size": {
    "width": 24,
    "height": 24
  },
  "image_dimensions": {
    "width": 400,
    "height": 400
  },
  "timestamp": "2025-10-13T22:30:00",
  "annotator": "manual"
}
```

### Saved Files Location
All datasets are saved to: `data/grid_datasets/`
- Images: `grid_annotation_YYYYMMDD_HHMMSS.png`
- Metadata: `grid_annotation_YYYYMMDD_HHMMSS.json`
- Annotated images: `annotated_grid_YYYYMMDD_HHMMSS.png`

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| **H** | Add Horizontal Line mode |
| **V** | Add Vertical Line mode |
| **S** | Select/Move mode |
| **Delete** | Delete selected line |
| **Ctrl+Z** | Undo |
| **Ctrl+Y** | Redo |
| **Esc** | Cancel and close |

## Mouse Controls

| Action | Description |
|--------|-------------|
| **Left Click** | Add line (in Add mode) or select line (in Select mode) |
| **Left Click + Drag** | Move selected line |
| **Right Click** | Delete line at cursor position |
| **Hover** | Highlights line under cursor |

## Use Cases

### 1. Auto-detection Failed
When auto-detection can't find the grid:
1. Click **Manual Adjust**
2. Clear all lines
3. Add horizontal and vertical lines manually
4. Click **Use This Grid**

### 2. Refining Auto-detection
When auto-detection is close but not perfect:
1. Click **Manual Adjust**
2. Switch to Select mode (S)
3. Drag lines to correct positions
4. Click **Use This Grid**

### 3. Creating Training Data
To build a dataset for improving auto-detection:
1. Click **Manual Adjust**
2. Carefully adjust lines to perfect positions
3. Click **Export as Dataset**
4. Repeat for multiple screenshots

### 4. Different Grid Styles
For non-standard Minesweeper variants:
1. Capture board
2. Click **Manual Adjust**
3. Adjust line thickness slider for thicker/thinner grids
4. Position lines to match actual grid
5. Click **Use This Grid**

## Technical Details

### Line Storage
- Lines stored as numpy arrays of pixel positions
- Automatically sorted after editing
- Validated before use (minimum 2 lines per direction)

### Grid Calculation
From your manual lines, the system calculates:
- **Grid dimensions**: (h_lines - 1) x (v_lines - 1)
- **Tile positions**: Centers of each grid cell
- **Tile sizes**: Average spacing between lines
- **Consensus spacing**: Used for line enhancement

### Performance
- Canvas updates: <16ms per frame (60 FPS)
- Line drawing: Optimized with canvas item tags
- Image display: No reloading on line changes
- History: Last 10 actions stored

### Integration
Manual grid integrates seamlessly with:
- `BoardDetector`: Provides initial grid lines
- `GridPreprocessor`: Uses line thickness setting
- `TileClassifier`: Uses calculated tile positions
- `GridDatasetManager`: Exports/imports datasets

## Dataset Management

### Loading Datasets
```python
from utils.grid_dataset import GridDatasetManager

manager = GridDatasetManager()
dataset = manager.load_dataset("path/to/file.json")

h_lines = dataset['horizontal_lines']
v_lines = dataset['vertical_lines']
```

### Listing Datasets
```python
datasets = manager.list_datasets()
for dataset_path in datasets:
    summary = manager.get_dataset_summary(dataset_path)
    print(f"{summary['filename']}: {summary['grid_size']}")
```

### Validating Datasets
```python
is_valid, errors = manager.validate_dataset("path/to/file.json")
if not is_valid:
    for error in errors:
        print(f"Error: {error}")
```

### Creating Training Batches
```python
json_paths = manager.list_datasets()
batch_file = manager.create_training_batch(
    json_paths[:10],
    "training_batch_v1.json"
)
```

### Exporting to CSV
```python
manager.export_to_csv(
    manager.list_datasets(),
    "grid_annotations.csv"
)
```

## Troubleshooting

### Issue: Lines won't move
**Solution**: Make sure you're in Select mode (press S)

### Issue: Can't delete lines
**Solution**: Select the line first (click on it), then press Delete

### Issue: Lines are too thin/thick
**Solution**: Use the Line Thickness slider on the right panel

### Issue: Grid doesn't match after "Use This Grid"
**Solution**: Ensure lines cover the entire board area, including borders

### Issue: Export fails
**Solution**: Check that `data/grid_datasets/` directory has write permissions

### Issue: Annotation window won't open
**Solution**: Ensure you've captured an image first (Capture button)

## Best Practices

1. **Start with auto-detection**: Always try auto-detection first
2. **Use zoom carefully**: Pan the canvas to see fine details
3. **Regular spacing**: Try to keep lines evenly spaced
4. **Include borders**: Place lines at board edges
5. **Save datasets**: Export good annotations for training
6. **Test before committing**: Use "Save Annotated Image" to preview
7. **Undo freely**: Use undo/redo to experiment

## API Reference

### AnnotationWindow Class
```python
from gui.annotation_window import AnnotationWindow

window = AnnotationWindow(
    parent=root,           # tk.Tk parent window
    image=pil_image,       # PIL Image
    h_lines=h_array,       # numpy array of y-coordinates
    v_lines=v_array,       # numpy array of x-coordinates
    screenshot_path=path   # Optional: path to original
)

result = window.wait_for_result()
# Returns: {'h_lines': array, 'v_lines': array, 'line_thickness': int}
# Or None if cancelled
```

### GridDatasetManager Class
```python
from utils.grid_dataset import GridDatasetManager

manager = GridDatasetManager(dataset_dir="path/to/datasets")

# Export dataset
json_path = manager.export_dataset(
    image=pil_image,
    h_lines=h_array,
    v_lines=v_array,
    screenshot_path=original_path,
    metadata={"custom": "data"}
)

# Save annotated image
img_path = manager.save_annotated_image(
    image=pil_image,
    h_lines=h_array,
    v_lines=v_array,
    line_thickness=2,
    user_line_color=(0, 255, 0),  # BGR
    auto_line_color=(0, 255, 255),  # BGR (optional)
    auto_h_lines=auto_h_array,     # optional
    auto_v_lines=auto_v_array      # optional
)
```

## Future Enhancements

Potential features for future versions:
- Zoom in/out with mouse wheel
- Snap-to-grid option for precise alignment
- Line labels showing pixel positions
- Multi-image batch annotation
- ML-based grid suggestion improvement
- Template matching for common grid sizes
- Export to other formats (XML, COCO, etc.)
- Undo history viewer
- Line opacity adjustment
- Grid overlay preview modes

## Support

For issues or questions:
1. Check this guide
2. Review console output for error messages
3. Check log files in the project directory
4. Verify all dependencies are installed

## Version History

**v1.0.0** (2025-10-13)
- Initial release
- Basic line drawing and editing
- Dataset export/import
- Undo/redo functionality
- Keyboard shortcuts
- Integration with main workflow
