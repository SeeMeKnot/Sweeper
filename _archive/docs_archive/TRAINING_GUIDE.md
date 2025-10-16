# Minesweeper Analyzer - Complete Training Guide

**Version**: 3.0
**Last Updated**: 2025-10-15
**For**: Minesweeper Analyzer with v3.0 Shape Detection

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Current Training Status](#current-training-status)
3. [Training System Overview](#training-system-overview)
4. [Training Workflows](#training-workflows)
5. [Training Tips & Best Practices](#training-tips--best-practices)
6. [Finding Rare Numbers](#finding-rare-numbers)
7. [Measuring Progress](#measuring-progress)
8. [Training Milestones](#training-milestones)
9. [Troubleshooting](#troubleshooting)

---

## Quick Start

### 30-Second Training Session

1. **Launch**: `launch_minesweeper_analyzer.bat`
2. **Capture**: Click "📷 Capture Board"
3. **Adjust**: Click "Manual Adjust" if grid lines need fixing
4. **Label**: Click tiles and assign labels (0, 1, 2, 3, etc.)
5. **Save**: Click "Apply"

Done! Your training data is automatically merged with existing data.

---

## Current Training Status

### Check Your Progress Anytime

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python check_training.py
```

### What You Need

The system requires two types of training:

#### 1. Grid Detection Training
- **Current**: Check with above command
- **Goal**: 500+ grid samples
- **Excellent**: 1000+ grid samples
- **What it helps**: Accurate tile size estimation and line placement

#### 2. Tile Classification Training (v3.0: RGB + Shape)
Minimum samples per tile type:
- **Minimum**: 30+ samples per number
- **Good**: 50-100 samples per number
- **Excellent**: 100+ samples per number

**Priority targets** (most commonly missing):
- Number 4: Often undertrained
- Number 5: Rare, needs seeking
- Number 6: Rare, needs seeking
- Number 7: Very rare
- Number 8: Extremely rare (tile surrounded by 8 mines!)

---

## Training System Overview

### What Does Training Do?

The Minesweeper Analyzer learns from your input to improve accuracy:

#### RGB Color Training (v1.0/v2.0)
- Learns the exact RGB colors of each tile type
- Handles lighting variations
- Adapts to different Minesweeper themes

#### Shape Feature Training (v3.0 - NEW!)
- Learns geometric features of numbers (aspect ratio, solidity, circularity)
- Distinguishes similar-looking tiles (e.g., flag vs number 3)
- Provides verification layer for RGB classification

### v3.0 Training Data Schema

```json
{
  "schema_version": "3.0",
  "tile_labels": {
    "labels": {
      "3": {
        "rgb_features": {
          "mean_rgb": [135, 96, 109],
          "samples": [[135, 96, 110], ...]
        },
        "shape_features": {
          "mean_aspect_ratio": 0.65,
          "mean_solidity": 0.58,
          "mean_circularity": 0.42
        },
        "combined_samples": [
          {"rgb": [135, 96, 110], "shape": {...}},
          ...
        ]
      }
    }
  }
}
```

### How Shape Detection Works

When you label a tile, the system:
1. Extracts RGB values from the tile center
2. Runs OpenCV shape detection:
   - Edge detection (Canny)
   - Contour finding
   - Geometric measurements (aspect ratio, solidity, holes, etc.)
3. Stores both RGB and shape features together
4. Uses BOTH during classification for higher accuracy

**Shape features extracted:**
- `aspect_ratio`: Width/height ratio
- `solidity`: Filled area / convex hull area
- `circularity`: Roundness measure (4π × area / perimeter²)
- `num_holes`: Count of enclosed regions
- `extent`: Area / bounding box area
- `perimeter`: Outline length
- `num_vertices`: Polygon vertex count

---

## Training Workflows

### Workflow 1: Grid Training Only (30 seconds)
**When**: You want better grid line detection, don't need to label tiles

```
1. Launch: launch_minesweeper_analyzer.bat
2. Capture board (any board state)
3. Click "Manual Adjust"
4. Adjust grid lines until perfect
5. Click "Apply" (no need to label tiles!)
6. Repeat 5-10 times with different boards
```

**Result**: Improves grid detection accuracy

---

### Workflow 2: Full Training (2-3 minutes)
**When**: You want to improve both grid AND tile classification

```
1. Launch: launch_minesweeper_analyzer.bat
2. Capture board
3. Click "Manual Adjust" (adjust grid if needed)
4. Label tiles:
   - Click label button (0, 1, 2, 3, ...)
   - Click all matching tiles
   - Repeat for each visible type
5. Click "Apply"
```

**Result**: Adds grid spacing + RGB + shape features

**Training data saved to**: `data/training_data/unified_training_YYYYMMDD_HHMMSS_v3.json`

---

### Workflow 3: Targeted Training for Missing Numbers (5-10 minutes)
**When**: You specifically need rare numbers (4, 5, 6, 7, 8)

**Strategy**:
1. Play Minesweeper on **Expert/Hard difficulty** (more mines = higher numbers)
2. Look for dense mine clusters (corners, edges of mine groups)
3. When you see a rare number:
   - Capture that board immediately
   - Label ONLY the rare numbers (skip common 1s, 2s)
   - Click "Apply" and continue playing
4. Repeat until you have 50+ samples of each

**Pro tip**: Number 8 = completely surrounded by 8 mines (very rare!)

---

## Training Tips & Best Practices

### 🎯 Priority Order

Train in this order for fastest improvement:

1. **Number 4** - Commonly undertrained, easy to find
2. **Number 5** - Rare but findable on expert boards
3. **Number 6** - Rare, need expert difficulty
4. **Grid samples** - Quick to capture, big improvement
5. **Number 3** - Common enough, but more helps
6. **Numbers 7 & 8** - Very rare, train opportunistically

### ✅ DO

- **Capture diverse boards** - Different game states, lighting, positions
- **Focus on missing numbers** - Check training status, prioritize gaps
- **Label only what you need** - Skip well-trained numbers (100+ samples)
- **Save frequently** - Each session = new training file
- **Check progress** - Run `python check_training.py` regularly
- **Use good lighting** - Consistent lighting improves accuracy
- **Stick to one theme** - Different Minesweeper themes have different colors

### ❌ DON'T

- **Don't label the same numbers over and over** - If you have 150+ samples of 1s, skip them
- **Don't skip saving** - Training only counts after clicking "Apply"!
- **Don't label ambiguous tiles** - If you can't tell what it is, skip it
- **Don't capture blurry/low-quality boards** - Garbage in, garbage out
- **Don't mix themes** - Training on different colored boards confuses the classifier

### 📸 Best Screenshots for Training

**Good screenshots have:**
- ✓ Multiple different numbers visible
- ✓ Clear, sharp, unambiguous tiles
- ✓ Good lighting and contrast
- ✓ Numbers you haven't trained much yet
- ✓ Midgame state (variety of revealed tiles)

**Skip screenshots with:**
- ✗ All covered tiles (useless for number training)
- ✗ Blurry or low resolution
- ✗ Only numbers you already have 100+ samples of
- ✗ Poor lighting or washed-out colors

---

## Finding Rare Numbers

### Where Higher Numbers Appear

Higher numbers (5, 6, 7, 8) appear when more mines are nearby:

```
Number 5 = 5 of 8 neighbors are mines
Number 6 = 6 of 8 neighbors are mines
Number 7 = 7 of 8 neighbors are mines
Number 8 = ALL 8 neighbors are mines (extremely rare!)
```

### Strategy to Find 5s, 6s, 7s, 8s

1. **Play on Expert/Hard difficulty**
   - Beginner (9x9, 10 mines): Mostly 1s, 2s
   - Intermediate (16x16, 40 mines): Some 3s, 4s
   - Expert (16x30, 99 mines): 5s, 6s appear regularly

2. **Look for dense mine clusters**
   - Corners and edges of mine groups
   - Areas where multiple flags cluster together

3. **Capture immediately when you spot rare numbers**
   - Don't wait until game ends
   - Capture mid-game when you see 5+

4. **Focus on tile reveal patterns**
   - When you click a tile and see a high number, capture it
   - Before flagging surrounding tiles (so numbers stay visible)

### Probability of Finding Each Number

On Expert difficulty (16x30, 99 mines):
- **1-2**: Very common, 30-40% of numbered tiles
- **3**: Common, 20-25% of numbered tiles
- **4**: Uncommon, 15-20% of numbered tiles
- **5**: Rare, 5-10% of numbered tiles
- **6**: Very rare, 1-3% of numbered tiles
- **7**: Extremely rare, <1% of numbered tiles
- **8**: Almost never, <0.1% of numbered tiles

**Realistic expectation**: You might play 100+ expert games before seeing a natural number 8.

---

## Measuring Progress

### After Each Training Session

#### Check Tile Classification Accuracy

Test on a known board:
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
python test_model_on_screenshot.py path/to/test_board.png
```

Compare output before/after training to see improvement!

#### Check Training Statistics

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python check_training.py
```

**Output shows**:
- Total training files
- Samples per label (0-8, covered, flag)
- Average RGB values
- Grid spacing samples (v3.0: includes shape features)

#### Test Grid Detection Consistency

1. Capture the same board multiple times
2. Check if grid lines are placed consistently
3. More training = more consistency

---

## Training Milestones

### Milestone 1: Basic Functionality ✓
**You start here after first training session**

- [x] Have some training data (1-3 files)
- [x] System works for common numbers (1, 2)
- [x] Grid detection mostly works

**Accuracy**: 60-70%

---

### Milestone 2: Good Accuracy
**Goals**:
- [ ] 50+ samples for each number 0-8
- [ ] 500+ grid spacing samples
- [ ] Consistent grid detection (lines always correct)
- [ ] RGB + shape features for all tile types

**How to get there**: 10-15 training sessions
**Accuracy**: 80-90%

---

### Milestone 3: Excellent Accuracy
**Goals**:
- [ ] 100+ samples for each number
- [ ] 1000+ grid spacing samples
- [ ] Works on different Minesweeper themes/versions
- [ ] Shape verification catches misclassifications

**How to get there**: Regular use over 1-2 weeks
**Accuracy**: 95%+

---

### Milestone 4: Expert Level
**Goals**:
- [ ] 200+ samples for each number
- [ ] Multiple theme support (separate training per theme)
- [ ] Custom shape profiles for unusual fonts
- [ ] Near-perfect classification

**How to get there**: Dedicated training effort
**Accuracy**: 98%+

---

## Troubleshooting

### "Grid detection is wrong"

**Symptoms**: Lines don't align with tiles, wrong number of rows/columns

**Solutions**:
1. Click "Manual Adjust" and fix lines manually:
   - Drag lines to move them
   - "+" buttons to add missing lines
   - Select line + "−" to remove extra lines
2. Click "✓ Confirm Grid" before labeling
3. Add more grid training samples (Workflow 1)

**Prevention**: Train on 500+ grid samples for consistent detection

---

### "Colors look wrong after training"

**Symptoms**: Tiles get misclassified, especially after adding new training data

**Causes**:
- Mixed themes (different Minesweeper skins have different colors)
- Inconsistent lighting between training sessions
- Too few samples causing overfitting

**Solutions**:
1. Check if you're mixing themes:
   ```bash
   python check_training.py
   # Look at mean_rgb values - should be consistent
   ```
2. Stick to one theme per training dataset
3. Add more samples (50+) to average out variations
4. Ensure consistent lighting when capturing

---

### "Shape detection not working"

**Symptoms**: v3.0 shape features missing or inaccurate

**Solutions**:
1. Check that tiles are clearly visible (not blurry)
2. Ensure adequate tile size (20+ pixels)
3. Verify OpenCV is installed: `python -c "import cv2; print(cv2.__version__)"`
4. Check console for shape extraction errors

---

### "Training tool crashes"

**Symptoms**: Program crashes when clicking "Apply" or during labeling

**Common causes**:
1. JSON serialization errors (should be fixed in v3.0)
2. Missing dependencies
3. Corrupt training data file

**Solutions**:
1. Check console output for error messages
2. Verify all dependencies installed:
   ```bash
   pip install numpy opencv-python Pillow
   ```
3. Try deleting last training file if corrupt:
   ```bash
   cd data/training_data
   # Delete most recent unified_training_*.json if corrupted
   ```
4. Report issue with full error traceback

---

### "Not improving after training"

**Symptoms**: Accuracy stays the same or gets worse

**Causes**:
- Not enough samples (need 30+ minimum per label)
- Inconsistent labeling (mislabeling tiles)
- Mixed themes confusing the system

**Solutions**:
1. Check sample counts: `python check_training.py`
2. Verify you're labeling correctly:
   - Double-check tile labels before clicking "Apply"
   - Skip ambiguous tiles
3. Add more diverse training data:
   - Different board states
   - Different positions
   - Different game phases
4. Consider starting fresh if you mixed themes badly

---

## Quick Reference Commands

### Check Training Status
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python check_training.py
```

### Launch Main Analyzer
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
launch_minesweeper_analyzer.bat
```

### Test Classifier on Screenshot
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
python test_model_on_screenshot.py path/to/screenshot.png
```

### Training Data Location
```
C:\Users\tanea\Desktop\1m\Sweeper\data\training_data\
├── unified_training_20251015_120000_v3.json
├── unified_training_20251015_120000_v3_summary.txt
└── [all training files]
```

---

## Advanced Training

### Training Data Schema Evolution

**v1.0**: RGB color samples only
```json
{
  "schema_version": "1.0",
  "tile_labels": {
    "1": {"samples": [[96, 140, 147], ...]}
  }
}
```

**v2.0**: RGB + board states + move records
```json
{
  "schema_version": "2.0",
  "tile_labels": {...},
  "board_states": [{...}],
  "move_records": [{...}]
}
```

**v3.0**: RGB + shape features (current)
```json
{
  "schema_version": "3.0",
  "tile_labels": {
    "labels": {
      "1": {
        "rgb_features": {...},
        "shape_features": {
          "mean_aspect_ratio": 0.45,
          "mean_solidity": 0.82,
          ...
        },
        "combined_samples": [...]
      }
    }
  }
}
```

**Backward compatibility**: System loads v1.0, v2.0, and v3.0 files seamlessly.

### Manual Training Data Review

Check a specific training file:
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data\training_data
# Open JSON file in text editor
notepad unified_training_20251015_120000_v3.json
```

Look for:
- Sample counts per label
- Mean RGB values (should be consistent for same label)
- Shape features (v3.0 only)
- Schema version

### Migrate Old Training Data

If you have v2.0 data and want v3.0 shape features:
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python quick_migrate_v2_to_v3.py
```

**Note**: Migration adds placeholder shape features. For full v3.0 benefits, retrain on actual boards.

---

## What You've Accomplished

✅ v3.0 Training System with RGB + Shape
✅ Automatic feature extraction during labeling
✅ Shape verification layer (prevents flag/3 confusion)
✅ Backward compatible with v1.0 and v2.0 data
✅ JSON serialization fixes (stable saving)

**Your system gets smarter with every training session!** 🚀

Keep training and watch your accuracy climb from 70% → 95%+

---

**End of Training Guide**

*For technical details on the shape detection system, see `docs/SHAPE_TRAINING_INTEGRATION_PLAN.md`*
*For complete system documentation, see `README.md`*
