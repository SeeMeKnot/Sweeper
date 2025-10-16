# "Determine" Function - Implementation Discussion

## Current State Analysis

### What's Already Implemented ✅

**1. Probability Solver (probability_solver.py)**
- ✅ Constraint-based solver using CSP (Constraint Satisfaction Problem)
- ✅ Finds trivial moves (100% safe or 100% mine tiles)
- ✅ Enumerates all valid configurations for small regions (≤15 tiles)
- ✅ Partitions board into independent regions for efficiency
- ✅ Returns probability matrix (0.0 = safe, 1.0 = mine, 0.5 = unknown)

**2. Current "Determine" Button Behavior**
```python
def on_determine_click(self):
    # Calculate probabilities using constraint solver
    probabilities = self.probability_solver.calculate_probabilities(board_state)

    # Create/update overlay with probability heatmap
    self.overlay.update_probabilities(probabilities)

    # Print probability matrix to console
    console.print(probabilities)
```

**Issue:** The overlay was disabled (you removed it), so clicking "Determine" currently does nothing visible except print to console.

---

## What "Determine" Should Do

### Core Purpose
**Help the player make the next move** by analyzing the current board state and recommending actions.

### Possible Approaches

#### **Option 1: Simple Recommendation System** ⭐ (Recommended for MVP)
**What it does:**
- Finds all 100% safe tiles (probability = 0.0)
- Finds all 100% mine tiles (probability = 1.0)
- Recommends which tiles to click or flag

**Output to console:**
```
--- DETERMINE MODE ---
Calculating mine probabilities...

✓ Found 3 100% SAFE tiles - Click these!
  - Tile (5, 7): 0.0% mine
  - Tile (5, 8): 0.0% mine
  - Tile (6, 7): 0.0% mine

✓ Found 2 100% MINE tiles - Flag these!
  - Tile (3, 4): 100% mine
  - Tile (4, 4): 100% mine

⚠️ No guaranteed moves found
Best guess:
  - Tile (7, 3): 12% mine (safest uncertain tile)
  - Tile (2, 9): 15% mine
```

**Pros:**
- Simple to implement
- Clear actionable advice
- No visual overlay needed

**Cons:**
- Text-only (no visual highlighting)
- Requires user to manually find tiles on board

---

#### **Option 2: Visual Highlighting System** ⭐⭐ (Better UX)
**What it does:**
- Same logic as Option 1
- But highlights tiles visually on screen

**Implementation ideas:**
1. **Colored boxes overlay**
   - Green box = 100% safe (click me!)
   - Red box = 100% mine (flag me!)
   - Yellow box = best guess if no certain moves

2. **Number labels**
   - Display probability percentage on each tile
   - Example: "12%" means 12% chance of being a mine

3. **Click-to-action**
   - Click green highlighted tile → Automatically clicks it in game
   - Click red highlighted tile → Automatically flags it in game
   - (Would require mouse control automation)

**Pros:**
- Visual, intuitive
- Easy to see which tiles to act on
- Professional solver experience

**Cons:**
- Requires overlay window (which you disabled)
- More complex implementation

---

#### **Option 3: Auto-Solver Mode** ⭐⭐⭐ (Advanced)
**What it does:**
- Automatically clicks safe tiles and flags mines
- Plays the game for you (or assists you)
- Stops when no certain moves remain

**Workflow:**
```
User clicks "Determine" →
  Find all 100% safe tiles →
  Automatically click them in game →
  Re-analyze board (new tiles revealed) →
  Repeat until no certain moves left →
  Report back to user
```

**Pros:**
- Hands-off solving
- Super useful for grinding/practice
- Shows solver in action

**Cons:**
- Requires mouse automation (pyautogui)
- Could click wrong spot if board shifts
- Ethical concerns (is it cheating?)

---

#### **Option 4: Probability Heatmap (Visual Analysis)** ⭐⭐ (Educational)
**What it does:**
- Display color-coded probability map
- Red = high mine probability
- Green = low mine probability
- User decides which to click based on color

**Example output:**
```
Probability Heatmap:
[🟩🟩🟩🟥🟥⬛⬛⬛]  Row 0
[🟩🟩🟨🟨🟥⬛⬛⬛]  Row 1
[🟩🟨🟨🟨🟨⬛⬛⬛]  Row 2

🟩 = 0-20% mine (safe)
🟨 = 20-50% mine (risky)
🟥 = 50-100% mine (dangerous)
⬛ = Already uncovered
```

**Pros:**
- Educational - see probabilities visually
- Helps learn minesweeper strategy
- Pretty!

**Cons:**
- Console emojis might not render well
- Still requires user to manually find tiles
- Less actionable than Option 1

---

## Recommended Implementation: **Option 1 + Option 2 Hybrid**

### Phase 1: Text-Based Recommendations (Quick Win)
Implement Option 1 first - simple, fast, useful immediately.

**Console output:**
```
--- DETERMINE MODE ---

✅ SAFE MOVES (Click these):
  (5, 7) - 0% mine
  (5, 8) - 0% mine
  (6, 7) - 0% mine

🚩 FLAG THESE (100% mines):
  (3, 4) - 100% mine
  (4, 4) - 100% mine

📊 STATISTICS:
  Total covered tiles: 45
  Tiles with known probabilities: 28
  Safe moves available: 3
  Mines to flag: 2
  Uncertain tiles: 23

💡 RECOMMENDATION:
  → Click tile (5, 7) - safest move!
```

### Phase 2: Add Visual Overlay (Optional)
Later, add visual highlighting:
- Transparent overlay window
- Green rectangles on safe tiles
- Red rectangles on mine tiles
- Click overlay to interact

---

## Implementation Details

### Modifications Needed

**File: `app_window.py`**

**Current code:**
```python
def on_determine_click(self):
    probabilities = self.probability_solver.calculate_probabilities(board_state)
    self.overlay.update_probabilities(probabilities)  # Doesn't work - overlay disabled
    self.update_console(str(probabilities))  # Just dumps array
```

**New code (Option 1):**
```python
def on_determine_click(self):
    probabilities = self.probability_solver.calculate_probabilities(board_state)

    # Analyze probabilities
    safe_tiles = []
    mine_tiles = []
    uncertain_tiles = []

    for row in range(self.current_board_state.rows):
        for col in range(self.current_board_state.cols):
            prob = probabilities[row, col]

            if prob == 0.0:  # 100% safe
                safe_tiles.append((row, col))
            elif prob == 1.0:  # 100% mine
                mine_tiles.append((row, col))
            elif 0.0 < prob < 1.0:  # Uncertain
                uncertain_tiles.append((row, col, prob))

    # Sort uncertain by probability (lowest = safest)
    uncertain_tiles.sort(key=lambda x: x[2])

    # Display recommendations
    self.update_console("\n--- DETERMINE MODE ---")

    if safe_tiles:
        self.update_console(f"\n✅ SAFE MOVES ({len(safe_tiles)} tiles) - Click these:")
        for row, col in safe_tiles[:10]:  # Show first 10
            self.update_console(f"   Tile ({row}, {col}) - 0% mine")

    if mine_tiles:
        self.update_console(f"\n🚩 FLAG THESE ({len(mine_tiles)} mines):")
        for row, col in mine_tiles[:10]:
            self.update_console(f"   Tile ({row}, {col}) - 100% mine")

    if not safe_tiles and not mine_tiles:
        self.update_console("\n⚠️ No guaranteed moves found")
        if uncertain_tiles:
            self.update_console("\n💡 Best guesses (lowest probability):")
            for row, col, prob in uncertain_tiles[:5]:
                self.update_console(f"   Tile ({row}, {col}) - {prob*100:.1f}% mine")

    self.update_console(f"\n📊 Statistics:")
    self.update_console(f"   Safe moves: {len(safe_tiles)}")
    self.update_console(f"   Mines to flag: {len(mine_tiles)}")
    self.update_console(f"   Uncertain tiles: {len(uncertain_tiles)}")
```

---

## Testing Strategy

### Test Cases

**Test 1: Simple Board with Obvious Moves**
```
Board:
  1  1  ?  ?
  ?  ?  ?  ?

Expected: Flag the ? next to the 1s
```

**Test 2: Board with No Certain Moves**
```
Board:
  3  ?  ?
  ?  ?  ?
  ?  ?  ?

Expected: Show probabilities for all ?s, recommend safest
```

**Test 3: Complex Board with Multiple Regions**
```
Larger board with multiple independent constraint regions
Expected: Handle efficiently, show all safe/mine tiles
```

---

## Future Enhancements

### Phase 3: Interactive Overlay (v2.0)
- Click safe tile on overlay → Automatically clicks in game
- Right-click mine tile on overlay → Automatically flags in game
- Keyboard shortcuts (N = next safe move)

### Phase 4: Auto-Play Mode (v3.0)
- "Solve" button → Plays entire game automatically
- Pause/resume capability
- Speed control (slow/fast)
- Works until stuck (no certain moves)

### Phase 5: Advanced Strategies (v4.0)
- Probability-based guessing when stuck
- Mine count tracking (total mines vs flagged)
- Opening strategy optimization (best first click)
- Endgame solver (when only few tiles left)

---

## Questions for Discussion

### 1. **What behavior do you want?**
   - A) Text recommendations only (Option 1)
   - B) Visual highlighting (Option 2)
   - C) Auto-solver (Option 3)
   - D) Combination

### 2. **How should it display results?**
   - List all safe tiles, or just recommend the best one?
   - Show probabilities for uncertain tiles?
   - Group by regions?

### 3. **Should it interact with the game?**
   - Just show recommendations (manual clicking)
   - Click on overlay to auto-click in game
   - Fully automated solving

### 4. **What if there are no certain moves?**
   - Show best probability guesses
   - Refuse to recommend (too risky)
   - Calculate expected value of each move

### 5. **Edge cases:**
   - What if board is already solved?
   - What if all tiles are covered (start of game)?
   - What if solver fails to find solution?

---

## My Recommendation

**Start with Option 1 (Text-Based)** because:
- ✅ Fast to implement (~30 minutes)
- ✅ Immediately useful
- ✅ No overlay complexity
- ✅ Easy to test and debug
- ✅ Foundation for future enhancements

Then later, if you want, add:
- Visual overlay (Option 2)
- Auto-click functionality (Option 3)
- Advanced strategies (Option 4)

---

## Sample Output (Option 1)

```
--- DETERMINE MODE ---
Calculating mine probabilities...

✓ Analysis complete (16x16 board, 45 covered tiles)

✅ SAFE MOVES (3 tiles) - Click these first:
   Tile (5, 7) - 0.0% mine ⭐ BEST MOVE
   Tile (5, 8) - 0.0% mine
   Tile (6, 7) - 0.0% mine

🚩 FLAG THESE (2 mines):
   Tile (3, 4) - 100% mine
   Tile (4, 4) - 100% mine

💡 RECOMMENDATION:
   → Start by clicking tile (5, 7)
   → Then flag tiles (3, 4) and (4, 4)
   → This will reveal 3 new tiles and mark 2 mines

📊 STATISTICS:
   Covered tiles analyzed: 45
   Known safe: 3 (6.7%)
   Known mines: 2 (4.4%)
   Uncertain: 40 (88.9%)

⏭️ Next: Click safe tiles to reveal more information!
```

Would you like to proceed with this implementation?
