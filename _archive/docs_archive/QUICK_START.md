# Quick Start Guide - Grid Annotation System

## 5-Minute Overview

The Grid Annotation System gives you manual control over Minesweeper grid detection. Here's everything you need to know to get started quickly.

## Installation

No additional installation needed! All dependencies are already included in the Minesweeper Analyzer project.

## Running the Application

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python main.py
```

## Basic Workflow

### Step 1: Capture a Minesweeper Board
1. Open Minesweeper on your screen
2. Click **"Capture"** button
3. Draw a rectangle around the board
4. Release to capture

### Step 2: Manual Adjustment (Optional)
1. Click **"Manual Adjust"** button
2. Annotation window opens showing:
   - Your screenshot
   - Yellow dashed lines (auto-detected)
   - Green solid lines (your adjustments)

### Step 3: Adjust the Grid
Use these keyboard shortcuts:
- Press **H** - Add horizontal lines
- Press **V** - Add vertical lines
- Press **S** - Select and move lines
- Press **Delete** - Remove selected line

Or use the buttons on the right panel.

### Step 4: Apply Changes
Click **"Use This Grid"** when satisfied

### Step 5: Continue Normal Flow
1. Click **"Analyze"** - Classifies tiles
2. Click **"Determine"** - Shows probabilities

## Common Tasks

### Task 1: Fine-tune Auto-Detection
```
Problem: Auto-detection is close but not perfect
Solution:
1. Click "Manual Adjust"
2. Press "S" (Select mode)
3. Click and drag misaligned lines
4. Click "Use This Grid"
```

### Task 2: Create Grid from Scratch
```
Problem: Auto-detection failed completely
Solution:
1. Click "Manual Adjust"
2. Click "Clear All Lines"
3. Press "H" and click to add horizontal lines
4. Press "V" and click to add vertical lines
5. Click "Use This Grid"
```

### Task 3: Export Training Data
```
Goal: Build dataset for ML training
Steps:
1. Click "Manual Adjust"
2. Carefully position lines perfectly
3. Click "Export as Dataset"
4. Files saved to grid_datasets/ folder
```

### Task 4: Change Line Thickness
```
Problem: Lines too thin/thick for your Minesweeper variant
Solution:
1. Open "Manual Adjust"
2. Use the thickness slider (1-10 px)
3. See changes in real-time
4. Click "Use This Grid"
```

## Keyboard Shortcuts Reference

| Key | Action |
|-----|--------|
| H | Add Horizontal Line |
| V | Add Vertical Line |
| S | Select/Move Mode |
| Delete | Delete Selected Line |
| Ctrl+Z | Undo |
| Ctrl+Y | Redo |
| Esc | Cancel |

## Mouse Controls Reference

| Action | Effect |
|--------|--------|
| Left Click | Add line (Add mode) / Select line (Select mode) |
| Left Drag | Move selected line |
| Right Click | Delete line at position |
| Hover | Highlight line under cursor |

## Visual Guide

### Understanding Line Colors

```
┌─────────────────────────────────────────┐
│  Yellow Dashed (- - - -)                │  ← Auto-detected lines
│     50% opacity                         │     (suggestions from computer)
│                                         │
│  Green Solid  (──────)                  │  ← User-drawn lines
│     100% opacity                        │     (your manual adjustments)
│                                         │
│  Blue Highlight (──────)                │  ← Hover state
│     When mouse over line                │     (shows which line you'll select)
│                                         │
│  Red Selected  (══════)                 │  ← Selected line
│     Ready to move or delete             │     (currently active line)
└─────────────────────────────────────────┘
```

## Example Session

```
1. Start Application
   python main.py

2. You see:
   ┌─────────────────────────────────┐
   │ Minesweeper Analyzer v0.1.0     │
   │                                 │
   │ [Capture] [Manual Adjust]       │
   │           (disabled)            │
   │ [Analyze] [Determine]           │
   │ (disabled) (disabled)           │
   │                                 │
   │ Console Output:                 │
   │ Minesweeper Analyzer init...    │
   │ Click 'Capture' to begin.       │
   └─────────────────────────────────┘

3. Click "Capture", select region:
   Screen dims → Draw rectangle → Release

4. Console shows:
   Captured region: (100, 100) to (500, 500)
   Size: 400x400 pixels
   Screenshot saved: screenshots/board_capture_...png

5. Buttons now enabled:
   [Capture] [Manual Adjust] [Analyze] [Determine]
             (enabled)       (enabled)  (disabled)

6. Click "Manual Adjust":
   ┌─────────────────────────────────────────────┐
   │ Grid Annotation - Manual Adjustment         │
   │                                             │
   │ ┌───────────────────┐  ┌─────────────────┐│
   │ │                   │  │ Drawing Tools    ││
   │ │   [Screenshot     │  │ ○ Select/Move    ││
   │ │    with grid      │  │ ○ Add Horizontal ││
   │ │    lines shown]   │  │ ○ Add Vertical   ││
   │ │                   │  │                  ││
   │ │   Yellow dashes:  │  │ Line Thickness:  ││
   │ │   auto-detected   │  │ [====|=====] 2px ││
   │ │                   │  │                  ││
   │ │   Green solid:    │  │ Grid Info:       ││
   │ │   your lines      │  │ Size: 16x16      ││
   │ │                   │  │ Lines: 17H x 17V ││
   │ │                   │  │ Tiles: 24x24 px  ││
   │ │                   │  │                  ││
   │ │                   │  │ [Undo] [Redo]    ││
   │ │                   │  │ [Delete] [Clear] ││
   │ │                   │  │                  ││
   │ │                   │  │ [Use This Grid]  ││
   │ │                   │  │ [Save Image]     ││
   │ │                   │  │ [Export Dataset] ││
   │ │                   │  │ [Cancel]         ││
   │ └───────────────────┘  └─────────────────┘│
   │                                             │
   │ Status: Select mode active | X: 120, Y: 80 │
   └─────────────────────────────────────────────┘

7. Press "H", click to add horizontal line
   Console: Added horizontal line at y=85

8. Click "Use This Grid"
   Window closes, returns to main app
   Console: Manual grid applied: 17x16 (18H x 17V lines)

9. Click "Analyze"
   Console: Grid enhanced with manual lines...
   Console: Classifying tiles...
   Console: Board state: [grid displayed]

10. Click "Determine"
    Overlay window appears with probabilities
```

## Troubleshooting

### Q: Manual Adjust button is disabled
**A:** You must click "Capture" first to capture a screenshot.

### Q: Lines won't move when I click them
**A:** Press "S" to switch to Select/Move mode.

### Q: How do I delete a line?
**A:**
1. Press "S" to enter Select mode
2. Click on the line (it turns red)
3. Press Delete key
OR: Right-click directly on the line

### Q: Made a mistake, how to undo?
**A:** Press Ctrl+Z to undo (up to 10 actions)

### Q: Can't see the auto-detected lines
**A:** They're yellow dashed lines. If you cleared them, click "Reset to Auto" to restore.

### Q: Where are my exported datasets?
**A:** In the `grid_datasets/` folder:
```
grid_datasets/
├── grid_annotation_20251013_224944.json    (metadata)
├── grid_annotation_20251013_224944.png     (original)
└── annotated_grid_20251013_224944.png      (with lines)
```

### Q: Application crashed or froze
**A:**
1. Close all windows
2. Check console for error messages
3. Restart: `python main.py`
4. If persists, check logs in project directory

## Tips & Tricks

### Tip 1: Use Keyboard Shortcuts
Switching modes with keyboard (H, V, S) is faster than clicking buttons.

### Tip 2: Start with Auto-Detection
Let the auto-detection run first, then adjust only the lines that are wrong.

### Tip 3: Zoom with Scrollbars
Use the canvas scrollbars to navigate large images for precise line placement.

### Tip 4: Regular Spacing
Try to keep lines evenly spaced for best tile classification results.

### Tip 5: Include Borders
Place lines at the very edges of the board to include border tiles.

### Tip 6: Save Often
Use "Export as Dataset" regularly to save your work.

### Tip 7: Line Thickness
- Thin lines (1-2px): For precise grids, small tiles
- Medium lines (3-5px): Standard Minesweeper
- Thick lines (6-10px): For enhancement, training data

## Next Steps

### Learn More
- **Full Documentation**: See `ANNOTATION_GUIDE.md`
- **System Architecture**: See `SYSTEM_ARCHITECTURE.md`
- **Implementation Details**: See `ANNOTATION_SYSTEM_SUMMARY.md`

### Try Examples
```bash
# Run feature demo (no GUI)
python demo_annotation_features.py

# Run interactive test
python test_annotation_system.py
```

### Build Training Dataset
1. Capture multiple Minesweeper boards
2. Manually adjust each grid carefully
3. Export as dataset
4. Use for improving auto-detection ML models

### Customize
Edit these files to customize behavior:
- `gui/annotation_window.py` - UI behavior
- `utils/grid_dataset.py` - Dataset format
- `vision/grid_preprocessor.py` - Line drawing

## Summary

The Grid Annotation System is now integrated into your Minesweeper Analyzer:

**Before:**
```
Capture → Analyze → Determine
          ↑
          └─ Auto-detection only
```

**After:**
```
Capture → Manual Adjust (optional) → Analyze → Determine
          ↓
          ├─ Auto-detection (yellow dashed)
          └─ Manual adjustment (green solid)
```

You now have full control over grid detection while maintaining the simple workflow for cases where auto-detection works perfectly.

---

**Ready to try it?**
```bash
python main.py
```

**Need help?**
Check `ANNOTATION_GUIDE.md` for detailed documentation.

**Found a bug?**
Check console output and log files for error messages.
