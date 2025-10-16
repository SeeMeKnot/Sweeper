# How to Improve Minesweeper Classifier Training

## Current Training Status

**What you have:**
- ✓ Empty (0): 140 samples - Good
- ✓ Number 1: 158 samples - Good
- ✓ Number 2: 134 samples - Good
- ✓ Number 3: 60 samples - OK (could use more)
- ⚠️ Number 4: 10 samples - **Too few! Needs more**
- ❌ Number 5: 0 samples - **Missing**
- ❌ Number 6: 0 samples - **Missing**
- ❌ Number 7: 0 samples - **Missing**
- ❌ Number 8: 0 samples - **Missing**
- ✓ Covered: 180 samples - Good
- ✓ Flag: 57 samples - Good

## Quick Training Guide

### Step 1: Launch the Training Tool

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python unified_training_tool.py
```

### Step 2: Capture a Board

1. Click **"📷 Capture Board"**
2. Select your minesweeper game window area
3. The tool will auto-detect the grid lines

### Step 3: Adjust Grid Lines (if needed)

- Click and drag lines to adjust them
- Use **"+ H-Line"** / **"+ V-Line"** to add missing lines
- Select a line and click **"− Remove Line"** to delete it
- Click **"✓ Confirm Grid"** when perfect

### Step 4: Label Tiles

1. Click a label button on the right (0, 1, 2, 3, covered, flag, etc.)
2. Click all tiles that match that label
3. Repeat for each visible number/type
4. **You don't need to label everything** - just label the ones you can clearly see

### Step 5: Save

Click **"💾 Save Training Data"**

The new data automatically merges with existing training!

## Tips for Better Training

### 🎯 Priority Training Targets

**High Priority (get these first):**
1. **Number 4** - Only 10 samples, needs at least 50+
2. **Number 5** - None at all, need this!
3. **Number 6** - None at all, need this!

**Medium Priority:**
4. **Number 7** - None at all (rare, hard to find)
5. **Number 8** - None at all (very rare, hardest to find)

**Low Priority:**
6. **Number 3** - Already have 60, but more won't hurt

### 🎮 How to Find Higher Numbers

Higher numbers appear when:
- **More mines** are nearby
- **Harder difficulty** settings
- **Corners and edges** of mine clusters

**Strategy to find 5s, 6s, 7s, 8s:**
1. Play on Expert/Hard difficulty (30x16 with 99 mines)
2. Look for dense mine areas
3. Numbers 5-8 appear near clusters of mines
4. Number 8 = completely surrounded by 8 mines (very rare!)

### 📸 Best Screenshots for Training

**Good screenshots have:**
- ✓ Multiple different numbers visible
- ✓ Clear, unambiguous tiles
- ✓ Good lighting/contrast
- ✓ Numbers you haven't trained much yet

**Skip screenshots with:**
- ✗ All covered tiles (like your first one)
- ✗ Blurry or low resolution
- ✗ Only numbers you already have 100+ samples of

## How Much Training is Enough?

**Minimum for decent accuracy:**
- 30+ samples per number

**Good accuracy:**
- 50-100 samples per number

**Excellent accuracy:**
- 100+ samples per number

**Your current gaps:**
- Need: 4 (40 more), 5 (50+), 6 (50+), 7 (30+), 8 (30+)
- Nice to have: More 3s (40 more)

## Quick Workflow

For fastest training:

1. **Play minesweeper on Expert/Hard**
2. **Every few seconds, capture a screenshot** (look for boards with 4, 5, 6, 7, 8)
3. **Label just the missing numbers** (4-8) - skip 1s, 2s, 3s if you're in a hurry
4. **Save and repeat**

You can train 5-10 screenshots in about 10-15 minutes!

## Testing Your Improvements

After each training session:

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
python test_model_on_screenshot.py your_test_board.png
```

Compare accuracy before/after to see improvement!

## Troubleshooting

**"Grid detection is wrong"**
- Manually adjust the lines in Step 3
- Make sure you click "✓ Confirm Grid" before labeling

**"Colors look wrong after training"**
- The system learns RGB colors, so lighting matters
- Try to use screenshots from the same minesweeper game/theme
- Mixing different themes (different colors) will confuse the classifier

**"Training tool crashes"**
- Check the console for errors
- Make sure you're in the correct directory
- Report issues with the full error message

## Advanced: Check Training Stats

To see current training stats anytime:

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python -c "from utils.training_data_loader import get_training_loader; print(get_training_loader().get_training_summary())"
```

This shows exactly what you've trained and how many samples of each.
