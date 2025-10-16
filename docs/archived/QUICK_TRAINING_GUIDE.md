# Quick Training Guide - Improve Grid Detection & Tile Classification

## Current Training Status

Run this anytime to check your progress:
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python -c "from utils.training_data_loader import get_training_loader; print(get_training_loader().get_training_summary())"
```

---

## What You Have Now (from last check):

### Grid Detection:
- **244 grid samples** - Tile size: 23.8 x 24.2 px
- Grid detection will get more accurate with more samples

### Tile Classification:
- **0 (Empty):** 140 samples ✅ Good
- **1:** 158 samples ✅ Good
- **2:** 134 samples ✅ Good
- **3:** 60 samples ⚠️ OK (could use more)
- **4:** 10 samples ❌ **Too few!**
- **5:** 0 samples ❌ **Missing!**
- **6:** 0 samples ❌ **Missing!**
- **7:** 0 samples ❌ **Missing!**
- **8:** 0 samples ❌ **Missing!**
- **Covered:** 180 samples ✅ Good
- **Flag:** 57 samples ✅ Good

---

## How Training Improves the System

### 1. Grid Line Placement (What You Just Improved!)
**How it helps:**
- More grid samples = better tile size estimation
- System learns your specific Minesweeper version's exact pixel dimensions
- Reduces "funky" line placement

**Current:** 244 samples
**Good:** 500+ samples
**Excellent:** 1000+ samples

**Quick way to add more grid samples:**
- You don't need to label tiles every time!
- Just capture board → Adjust grid → Click "Apply" (skip labeling)
- This adds grid spacing data without tile labels

### 2. Tile Classification (Number Recognition)
**How it helps:**
- More tile samples = better RGB color matching
- Handles lighting variations, themes, different boards
- Reduces misclassification (like 3 → F issue we fixed)

**Current gaps:** Need 4, 5, 6, 7, 8
**Target:** 50+ samples per number
**Excellent:** 100+ samples per number

---

## Fast Training Workflow

### Option A: Grid Training Only (30 seconds)
**When:** You just want better line placement, don't care about labeling

1. Launch analyzer: `launch_minesweeper_analyzer.bat`
2. Capture board (any board state is fine)
3. Click "Manual Adjust" if needed
4. Adjust grid lines until perfect
5. Click "Apply" (no need to label tiles)
6. Repeat 5-10 times with different boards

**Result:** Adds grid spacing samples → Better line detection

---

### Option B: Full Training (2-3 minutes per board)
**When:** You want to improve both grid AND tile classification

1. Launch training tool:
   ```bash
   cd C:\Users\tanea\Desktop\1m\Sweeper\data
   python unified_training_tool.py
   ```

2. Click "📷 Capture Board"
3. Adjust grid if needed → "✓ Confirm Grid"
4. Label tiles (focus on numbers you're missing: 4, 5, 6, 7, 8)
5. Click "💾 Save Training Data"

**Result:** Adds both grid spacing AND tile RGB colors → Better everything

---

### Option C: Targeted Training for Missing Numbers (5-10 minutes)
**When:** You specifically need 4s, 5s, 6s, 7s, 8s

**Strategy:**
1. **Play Minesweeper on Expert/Hard difficulty** (more mines = higher numbers)
2. Look for dense mine clusters (corners, edges)
3. When you see a 4, 5, 6, 7, or 8:
   - Capture that board immediately
   - Label ONLY those rare numbers (skip 1s, 2s, 3s)
   - Save and repeat

**Pro tip:** Number 8 only appears when a tile is completely surrounded by 8 mines - very rare!

---

## Training Efficiency Tips

### 🎯 Priority Order (What to train first):

1. **Number 4** - Only 10 samples, need 40+ more
2. **Number 5** - 0 samples, need 50+
3. **Number 6** - 0 samples, need 50+
4. **Grid samples** - More = better line placement
5. **Number 3** - Have 60, but 100+ would be ideal
6. **Numbers 7 & 8** - Rare, but needed for completeness

### 💡 Smart Training Habits:

**Do:**
- ✅ Capture diverse boards (different game states, lighting)
- ✅ Focus on missing numbers (4-8)
- ✅ Label only what you need (skip well-trained numbers)
- ✅ Save frequently (each board = new training file)
- ✅ Check progress with the summary command

**Don't:**
- ❌ Label the same numbers over and over (1s, 2s when you have 100+)
- ❌ Skip saving (training data only counts after saving!)
- ❌ Label ambiguous tiles (if you can't tell, skip it)
- ❌ Capture blurry or low-quality boards

---

## Measuring Progress

### After Each Training Session:

**Check tile classification accuracy:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
python test_model_on_screenshot.py your_test_board.png
```

**Check what you've trained:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python -c "from utils.training_data_loader import get_training_loader; print(get_training_loader().get_training_summary())"
```

**Test grid detection:**
- Run analyzer on same board multiple times
- Lines should be consistent each time
- More training = more consistency

---

## Training Milestones

### Milestone 1: Basic Functionality ✅ **YOU ARE HERE**
- [x] Have some training data (13 files)
- [x] System works for common numbers (1, 2, 3)
- [x] Grid detection works (with some funkiness)

### Milestone 2: Good Accuracy
**Goals:**
- [ ] 50+ samples for each number 0-8
- [ ] 500+ grid spacing samples
- [ ] Consistent grid detection (lines always perfect)

**How to get there:** 10-15 training sessions

### Milestone 3: Excellent Accuracy
**Goals:**
- [ ] 100+ samples for each number
- [ ] 1000+ grid spacing samples
- [ ] Works on different Minesweeper themes/versions

**How to get there:** Regular use over 1-2 weeks

---

## Quick Commands Reference

**Check training status:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python -c "from utils.training_data_loader import get_training_loader; print(get_training_loader().get_training_summary())"
```

**Launch training tool:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python unified_training_tool.py
```

**Test classifier on screenshot:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
python test_model_on_screenshot.py your_screenshot.png
```

**Launch main analyzer:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
launch_minesweeper_analyzer.bat
```

---

## What You've Accomplished Today

✅ Fixed overlay removal (no more pink grid!)
✅ Fixed "3" being detected as "F" (saturation check)
✅ Simplified GUI (removed redundant buttons)
✅ **Implemented training-enhanced grid detection** 🎯
✅ Understood how automatic training works

**Your system is now:**
- Using 244 grid samples to improve line placement
- Using 13 training files for tile classification
- Getting smarter with every training session

Keep training and it'll get even better! 🚀
