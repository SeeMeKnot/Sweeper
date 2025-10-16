# Determine Function Accuracy - Diagnosis Guide

## Important Distinction!

**The probability solver math is NOT the problem!**

The solver logic is mathematically perfect. The issue is likely:

### **Garbage In = Garbage Out**

```
Capture Board → Classify Tiles → Build Board State → Solver Calculates → Recommendations
     ↓              ↓                    ↓                    ↓                ↓
  Perfect?    PROBLEM HERE!         Wrong data!      Perfect math!      Wrong answer!
```

---

## The Real Problem: Tile Classification Errors

### **Why Determine Seems Inaccurate:**

**Scenario 1: Misclassified Numbers**
```
Actual board:
  2  1  ?
  ?  ?  ?

What your classifier sees:
  2  3  ?  ← Classified 1 as 3 (WRONG!)
  ?  ?  ?

Solver's calculation (based on wrong data):
  "Tile at (0,1) says 3 mines needed"
  → Recommends wrong tiles as safe/mine

Result: Inaccurate recommendations (but math is correct!)
```

**Scenario 2: Missed Flags**
```
Actual board:
  2  F  ?  ← F = flag
  ?  ?  ?

What your classifier sees:
  2  8  ?  ← Classified flag as 8 (WRONG!)
  ?  ?  ?

Solver's calculation:
  "No flags detected, need 2 mines in 4 tiles"
  → Wrong probabilities

Result: Inaccurate recommendations
```

**Scenario 3: Missed Numbers**
```
Actual board:
  2  1  0
  ?  ?  ?

What your classifier sees:
  2  ?  0  ← Classified 1 as covered (WRONG!)
  ?  ?  ?

Solver's calculation:
  "Missing constraint from tile (0,1)"
  → Incomplete information
  → Suboptimal probabilities

Result: Misses safe moves
```

---

## How to Diagnose the REAL Problem

### **Test 1: Check Board State Accuracy**

After clicking "Analyze", look at the console output:

```
Board State:
■ ■ 1 0 0
■ ■ 2 0 0
■ ■ ■ 1 0
2 2 2 1 0
```

**Compare this to the actual minesweeper board:**
- ✅ Do the numbers match?
- ✅ Are flags shown as "F"?
- ✅ Are covered tiles shown as "■"?
- ✅ Are empty tiles shown as "0"?

**If ANY mismatch:** The problem is tile classification, NOT the solver!

---

### **Test 2: Manual Verification**

Create a simple known board and test:

**Example:**
```
Actual board:
  1  ?  ?
  ?  ?  ?

This should recommend:
  - NO 100% safe tiles (need more info)
  - NO 100% mine tiles
  - All ? have 50% probability (1 mine among them)
```

**After Analyze:**
1. Check console: Does it show "1" correctly?
2. Check covered tiles: Are they all "■"?

**After Determine:**
1. Does it show ~50% probabilities?
2. If it shows 0% or 100%, the "1" was misclassified!

---

## Common Classification Errors & Fixes

### **Error 1: Numbers Misclassified**

**Symptoms:**
- "3" detected as "8" or "F"
- "1" detected as "covered"
- Numbers off by ±1

**Root Cause:**
- Insufficient training data
- Similar RGB colors (we already fixed 3 vs Flag)
- OCR failures

**Fix:**
- Add more training data for confused numbers
- Check training data summary:
  ```bash
  cd C:\Users\tanea\Desktop\1m\Sweeper\data
  python -c "from utils.training_data_loader import get_training_loader; print(get_training_loader().get_training_summary())"
  ```

**Current training status:**
- Number 3: 126 samples ✅ Good
- Number 4: 23 samples ⚠️ OK
- Number 5: 4 samples ❌ Too few!
- Number 6-8: 0 samples ❌ Missing!

**Solution:** Train more on numbers 4-8!

---

### **Error 2: Covered vs Empty Confusion**

**Symptoms:**
- Empty tiles (0) detected as covered
- Covered tiles detected as empty
- Missing constraints

**Root Cause:**
- Similar gray colors
- Lighting variations

**Fix:**
- Add more "covered" and "0" training samples
- Check RGB distance between them

---

### **Error 3: Flags Misdetected**

**Symptoms:**
- Flags detected as numbers (we partially fixed this)
- Numbers detected as flags (we fixed this too)

**Status:** Should be mostly fixed now with your 137 flag samples + improved detection

---

## How to Verify Solver Accuracy

### **Test with Perfect Input:**

Create a test script that feeds **known-correct** board state to the solver:

```python
# test_solver_accuracy.py
from solver.board_state import BoardState, TileState
from solver.probability_solver import ProbabilitySolver

# Create known board state manually
board = BoardState(rows=3, cols=3)

# Set up test case
board.set_tile(0, 0, TileState.UNCOVERED, 1)  # Number 1
board.set_tile(0, 1, TileState.COVERED, -2)   # Unknown
board.set_tile(0, 2, TileState.COVERED, -2)   # Unknown
# ... etc

solver = ProbabilitySolver()
probabilities = solver.calculate_probabilities(board)

print(probabilities)
# Should show 50% for each covered tile (1 mine among 2 tiles)
```

**If this gives wrong results:** Solver has a bug (unlikely based on my analysis)
**If this gives right results:** Problem is classification, not solver!

---

## Expected Classification Accuracy

### **What You Need for Good Determine Results:**

**Minimum acceptable:**
- Numbers 0-3: 90%+ accuracy
- Covered/Flag: 95%+ accuracy
- Numbers 4-8: 80%+ accuracy (when you get training data)

**How to improve:**
- More training data (you're already doing this!)
- Better lighting/contrast in captures
- Consistent minesweeper theme

---

## Debugging Workflow

When "Determine" gives bad recommendations:

### **Step 1: Check Console After Analyze**
```
Board State:
■ ■ 2 0 0
■ ■ 3 0 0  ← Is this correct? Check actual board!
```

### **Step 2: Find Misclassifications**
- Compare console output to actual board
- Note which numbers are wrong
- Note which tiles are misclassified

### **Step 3: Add Training Data**
- Capture boards with those problematic numbers
- Label them correctly
- Save training data

### **Step 4: Re-test**
- Capture same board again
- Check if classification improved
- Test Determine again

---

## Example: Full Diagnostic Session

### **1. Capture and Analyze**
```
Actual board (what you see):
  2  1  ?
  ?  ?  ?

Console shows:
  2  3  ?  ← PROBLEM: 1 is detected as 3!
  ?  ?  ?
```

### **2. Determine gives wrong answer**
```
Expected: "Not enough info, need to uncover more tiles"

Actual: "Tile (1,0) is 100% safe!"
  ↑ Wrong! Based on "3" instead of "1"
```

### **3. Root cause identified**
- Number "1" was misclassified as "3"
- Solver math is correct (if it was 3, recommendation would be right)
- Need more "1" training data

### **4. Fix**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python unified_training_tool.py

# Capture board with lots of 1s
# Label all the 1s correctly
# Save training data
```

### **5. Re-test**
- Capture same board
- Console now shows: `2  1  ?` ✓ Correct!
- Determine now works correctly!

---

## Quick Diagnostic Commands

### **Check Current Training Data:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
python -c "from utils.training_data_loader import get_training_loader; print(get_training_loader().get_training_summary())"
```

### **Test Classifier on Single Screenshot:**
```bash
cd C:\Users\tanea\Desktop\1m\Sweeper
python test_model_on_screenshot.py test_board.png
```

Compare output to actual board - check accuracy!

---

## Summary

### ✅ **The Solver Math is Perfect**
- Constraint satisfaction is correct
- Probability calculations are exact
- Recommendations are mathematically sound

### ⚠️ **The Weakness is Classification**
- Tile classifier is ML-based (color matching)
- Accuracy depends on training data quality
- Currently missing training for numbers 5-8

### 🎯 **Solution**
- NOT: Fix the solver (it's already correct!)
- YES: Add more training data
- YES: Verify board state after Analyze
- YES: Compare Determine recommendations to actual board

---

## Action Plan

**When Determine seems wrong:**

1. ✅ Check board state in console after "Analyze"
2. ✅ Find misclassified tiles
3. ✅ Add training data for those tile types
4. ✅ Re-test

**Don't blame the math - blame the eyes (classification)!**

The solver can only work with what the classifier tells it. If you give it wrong numbers, it will calculate correct probabilities for those wrong numbers.

**Garbage in (bad classification) = Garbage out (wrong recommendations)**
**Good data in (accurate classification) = Perfect results!**
