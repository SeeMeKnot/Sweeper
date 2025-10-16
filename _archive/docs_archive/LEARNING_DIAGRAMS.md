# Minesweeper Learning System - Visual Diagrams

**Companion Document**: Visual representations of system architecture
**Format**: ASCII diagrams for clear understanding

---

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        MINESWEEPER ANALYZER                              │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      VISION LAYER                                │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │   │
│  │  │ Screen   │→ │  Board   │→ │   Tile   │→ │  Board   │       │   │
│  │  │ Capture  │  │ Detector │  │Classifier│  │  State   │       │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │   │
│  │       ↓              ↓              ↓             ↓              │   │
│  │    [Image]    [Grid Lines]   [Tile Types]  [State Matrix]      │   │
│  └──────────────────────────────────┬───────────────────────────────┘   │
│                                     ↓                                    │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                     LEARNING LAYER (NEW)                          │  │
│  │                                                                    │  │
│  │  ┌────────────────┐    ┌────────────────┐    ┌────────────────┐│  │
│  │  │    Pattern     │    │  Constraint    │    │  Probability   ││  │
│  │  │  Recognition   │    │   Learning     │    │   Refinement   ││  │
│  │  │    Engine      │    │    Engine      │    │    Engine      ││  │
│  │  └───────┬────────┘    └───────┬────────┘    └───────┬────────┘│  │
│  │          │                     │                      │          │  │
│  │  [1-2-1 Pattern]      [Weight=1.05]         [+0.02 Adjust]     │  │
│  │          │                     │                      │          │  │
│  │          └─────────────────────┴──────────────────────┘          │  │
│  │                               ↓                                   │  │
│  │                  ┌───────────────────────┐                       │  │
│  │                  │   Knowledge Base      │                       │  │
│  │                  │ ┌─────────────────┐  │                       │  │
│  │                  │ │ Patterns: 145   │  │                       │  │
│  │                  │ │ Constraints: 23 │  │                       │  │
│  │                  │ │ Adjustments: 67 │  │                       │  │
│  │                  │ └─────────────────┘  │                       │  │
│  │                  └───────────────────────┘                       │  │
│  └────────────────────────────────┬─────────────────────────────────┘  │
│                                   ↓                                     │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                    DECISION LAYER (ENHANCED)                      │  │
│  │                                                                    │  │
│  │  ┌────────────────┐                  ┌────────────────┐          │  │
│  │  │   Hardcoded    │                  │   Learning     │          │  │
│  │  │  Probability   │────────┬────────▶│    Solver      │          │  │
│  │  │    Solver      │        │         │   (Hybrid)     │          │  │
│  │  └────────────────┘        │         └────────────────┘          │  │
│  │         ↓                  ↓                 ↓                    │  │
│  │    Base Probs        Learned Boost    Final Probs                │  │
│  │    [0.5, 0.3]    +   [-0.1, +0.2]  = [0.4, 0.5]                 │  │
│  └────────────────────────────────────┬─────────────────────────────┘  │
│                                       ↓                                 │
│                          ┌─────────────────────┐                       │
│                          │  OUTPUT: Move       │                       │
│                          │  Recommendation     │                       │
│                          │  + Confidence       │                       │
│                          └─────────────────────┘                       │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow: Training Capture

```
USER ACTION                   SYSTEM ACTION                 DATA STORED
───────────                   ─────────────                 ───────────

1. Start Training Tool
                          ┌────────────────────┐
                          │ Enable Learning    │
                          │ Mode               │
                          └────────────────────┘

2. Capture Screen
   [Click Screenshot]   → ┌────────────────────┐
                          │ Vision Layer:      │
                          │ - Detect Grid      │
                          │ - Classify Tiles   │
                          │ - Build State      │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐  → snapshot_pre.json
                          │ Board Snapshot     │     ├─ board_state
                          │ (Pre-Move)         │     ├─ constraints
                          │ - 240 tiles        │     └─ patterns
                          │ - 15 constraints   │
                          │ - 3 patterns       │
                          └────────────────────┘

3. Make Move in Game
   [Click tile in game] → ┌────────────────────┐
   [Tile reveals "2"]    │ User Action        │
                          │ (External)         │
                          └────────────────────┘

4. Capture Again
   [Click Screenshot]   → ┌────────────────────┐
                          │ Vision Layer:      │
                          │ - Detect Grid      │
                          │ - Classify Tiles   │
                          │ - Build State      │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐  → snapshot_post.json
                          │ Board Snapshot     │     ├─ board_state
                          │ (Post-Move)        │     ├─ revealed_tile
                          │ - Tile was safe!   │     └─ ground_truth
                          └────────────────────┘

5. System Learns
                          ┌────────────────────┐
                          │ Compare Pre/Post:  │
                          │ - Tile predicted   │
                          │   15% mine risk    │
                          │ - Tile was safe    │
                          │ - Prediction good! │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐  → knowledge_base/
                          │ Update Knowledge:  │     ├─ patterns.json
                          │ - Pattern: 1-2-1   │     ├─ constraints.json
                          │   confidence↑      │     └─ statistics.json
                          │ - Constraint       │
                          │   weight stable    │
                          └────────────────────┘

6. Save Training Data
   [Click Save]         → ┌────────────────────┐  → training_data/
                          │ Save Complete:     │     learning_session_
                          │ - Both snapshots   │     20251014.json
                          │ - Ground truth     │
                          │ - Patterns         │
                          │ - Outcomes         │
                          └────────────────────┘
```

---

## Learning Process Flow

```
┌──────────────────────────────────────────────────────────────────┐
│                    LEARNING WORKFLOW                              │
│                                                                    │
│  START: New Training Data                                         │
│     │                                                              │
│     ↓                                                              │
│  ┌────────────────────────────┐                                  │
│  │ 1. VALIDATE SCHEMA         │                                  │
│  │    - Check version 2.0     │                                  │
│  │    - Verify required fields│                                  │
│  └──────────┬─────────────────┘                                  │
│             ↓                                                      │
│  ┌────────────────────────────┐                                  │
│  │ 2. EXTRACT PATTERNS        │                                  │
│  │    For each snapshot:      │                                  │
│  │    - Scan board 3x3        │                                  │
│  │    - Find number sequences │                                  │
│  │    - Canonicalize form     │                                  │
│  └──────────┬─────────────────┘                                  │
│             ↓                                                      │
│  ┌────────────────────────────┐     ┌─────────────┐             │
│  │ 3. MATCH KNOWN PATTERNS    │────▶│ Knowledge   │             │
│  │    - Compare canonical     │     │ Base        │             │
│  │    - Check similarity      │◀────│ (Read)      │             │
│  │    - Rate confidence       │     └─────────────┘             │
│  └──────────┬─────────────────┘                                  │
│             ↓                                                      │
│  ┌────────────────────────────┐                                  │
│  │ 4. LEARN FROM OUTCOMES     │                                  │
│  │    For each prediction:    │                                  │
│  │    ┌──────────────────┐    │                                  │
│  │    │ Was prediction   │    │                                  │
│  │    │ correct?         │    │                                  │
│  │    └─────┬───────┬────┘    │                                  │
│  │          │       │         │                                  │
│  │      YES │       │ NO      │                                  │
│  │          ↓       ↓         │                                  │
│  │    ┌─────────┐ ┌─────────┐│                                  │
│  │    │Increase │ │Decrease ││                                  │
│  │    │Conf.↑   │ │Conf.↓   ││                                  │
│  │    └─────────┘ └─────────┘│                                  │
│  └──────────┬─────────────────┘                                  │
│             ↓                                                      │
│  ┌────────────────────────────┐                                  │
│  │ 5. UPDATE WEIGHTS          │                                  │
│  │    For each constraint:    │                                  │
│  │    weight_new = weight_old │                                  │
│  │      * (1 + success_rate)  │                                  │
│  └──────────┬─────────────────┘                                  │
│             ↓                                                      │
│  ┌────────────────────────────┐     ┌─────────────┐             │
│  │ 6. SAVE KNOWLEDGE          │────▶│ Knowledge   │             │
│  │    - Updated patterns      │     │ Base        │             │
│  │    - New weights           │     │ (Write)     │             │
│  │    - Statistics            │     └─────────────┘             │
│  └──────────┬─────────────────┘                                  │
│             ↓                                                      │
│  END: Learning Complete                                           │
│                                                                    │
└──────────────────────────────────────────────────────────────────┘
```

---

## Probability Calculation Flow (Hybrid)

```
                      INPUT: Board State
                              ↓
        ┌─────────────────────┴─────────────────────┐
        │                                            │
        ↓                                            ↓
┌──────────────────┐                    ┌──────────────────┐
│  HARDCODED PATH  │                    │  LEARNING PATH   │
│                  │                    │                  │
│ 1. Find          │                    │ 1. Load          │
│    Constraints   │                    │    Knowledge     │
│                  │                    │    Base          │
│ 2. Enumerate     │                    │                  │
│    Solutions     │                    │ 2. Match         │
│                  │                    │    Patterns      │
│ 3. Calculate     │                    │                  │
│    Base Probs    │                    │ 3. Apply         │
│                  │                    │    Learned       │
│    Result:       │                    │    Weights       │
│    [0.50, 0.30,  │                    │                  │
│     0.45, 0.60]  │                    │    Result:       │
│                  │                    │    [-0.05, +0.10,│
│                  │                    │     +0.02, -0.15]│
└────────┬─────────┘                    └─────────┬────────┘
         │                                        │
         │          ┌─────────────────┐          │
         └─────────▶│  FUSION ENGINE  │◀─────────┘
                    │                 │
                    │ Combine:        │
                    │ base + learned  │
                    │                 │
                    │ Confidence:     │
                    │ how certain?    │
                    └────────┬────────┘
                             ↓
                    ┌─────────────────┐
                    │  FINAL PROBS    │
                    │                 │
                    │  [0.45, 0.40,   │
                    │   0.47, 0.45]   │
                    │                 │
                    │  Confidence:    │
                    │  [0.85, 0.90,   │
                    │   0.82, 0.88]   │
                    └────────┬────────┘
                             ↓
                      OUTPUT: Move
                      Recommendation
```

---

## Pattern Recognition Process

```
┌────────────────────────────────────────────────────────────────┐
│                    PATTERN RECOGNITION                          │
│                                                                  │
│  INPUT: Board State Matrix                                      │
│                                                                  │
│  [?, ?, ?, ?, ?]                                                │
│  [?, 1, 2, 1, ?]  ← Row of interest                            │
│  [?, ?, ?, ?, ?]                                                │
│                                                                  │
│         ↓                                                        │
│  ┌──────────────────────────┐                                  │
│  │ STEP 1: EXTRACT WINDOW   │                                  │
│  │                          │                                  │
│  │ Scan with 3x3 window:    │                                  │
│  │ ┌───┬───┬───┐            │                                  │
│  │ │ ? │ ? │ ? │            │                                  │
│  │ ├───┼───┼───┤            │                                  │
│  │ │ ? │ 1 │ 2 │            │                                  │
│  │ ├───┼───┼───┤            │                                  │
│  │ │ ? │ ? │ ? │            │                                  │
│  │ └───┴───┴───┘            │                                  │
│  └─────────┬────────────────┘                                  │
│            ↓                                                     │
│  ┌──────────────────────────┐                                  │
│  │ STEP 2: CANONICALIZE     │                                  │
│  │                          │                                  │
│  │ Extract sequence: [1,2,1]│                                  │
│  │ Orientation: horizontal  │                                  │
│  │ Canonical: "121_h"       │                                  │
│  └─────────┬────────────────┘                                  │
│            ↓                                                     │
│  ┌──────────────────────────┐       ┌────────────────┐        │
│  │ STEP 3: MATCH KNOWN      │──────▶│ Knowledge Base │        │
│  │                          │       │                │        │
│  │ Search for "121_h"       │◀──────│ patterns.json  │        │
│  │ Found! Confidence: 0.94  │       │ 145 patterns   │        │
│  └─────────┬────────────────┘       └────────────────┘        │
│            ↓                                                     │
│  ┌──────────────────────────┐                                  │
│  │ STEP 4: APPLY DEDUCTIONS │                                  │
│  │                          │                                  │
│  │ Pattern says:            │                                  │
│  │ - Edges safe: (0,0)(0,2) │                                  │
│  │ - Center mine: (0,1)     │                                  │
│  │                          │                                  │
│  │ Apply to board:          │                                  │
│  │ [S, M, S, ?, ?]          │                                  │
│  │ [?, 1, 2, 1, ?]          │                                  │
│  │ [?, ?, ?, ?, ?]          │                                  │
│  │                          │                                  │
│  │ S=Safe, M=Mine           │                                  │
│  └─────────┬────────────────┘                                  │
│            ↓                                                     │
│  OUTPUT: Pattern Match                                          │
│  - Pattern ID: "121_h"                                          │
│  - Confidence: 0.94                                             │
│  - Safe tiles: [(0,0), (0,2)]                                  │
│  - Mine tiles: [(0,1)]                                          │
│                                                                  │
└────────────────────────────────────────────────────────────────┘
```

---

## Knowledge Base Structure

```
learning_data/
│
├─ patterns.json
│  {
│    "121_h": {
│      "pattern_id": "121_h",
│      "canonical_form": "[1,2,1]_h",
│      "occurrences": 156,
│      "success_rate": 0.94,
│      "confidence": 0.94,
│      "safe_tiles_relative": [...],
│      "mine_tiles_relative": [...]
│    },
│    "11_corner": { ... },
│    ...
│    [145 patterns total]
│  }
│
├─ constraints.json
│  {
│    "adjacent_constraint": {
│      "weight": 1.05,
│      "sample_count": 432,
│      "success_rate": 0.87
│    },
│    "diagonal_constraint": { ... },
│    ...
│    [23 constraint types]
│  }
│
├─ probabilities.json
│  {
│    "edge_tiles": -0.02,
│    "corner_tiles": -0.05,
│    "center_tiles": +0.01,
│    ...
│    [67 context adjustments]
│  }
│
├─ statistics.json
│  {
│    "total_training_sessions": 87,
│    "total_board_snapshots": 1245,
│    "total_patterns_learned": 145,
│    "overall_accuracy": 0.876,
│    "last_training_date": "2025-10-14"
│  }
│
└─ archives/
   ├─ patterns_20251014_120000.json
   ├─ patterns_20251013_153000.json
   └─ ...
```

---

## Class Hierarchy

```
learning/
│
├─ KnowledgeBase
│  ├─ Methods:
│  │  ├─ load_from_disk()
│  │  ├─ save_to_disk()
│  │  ├─ add_pattern()
│  │  ├─ get_pattern()
│  │  ├─ update_constraint_weight()
│  │  └─ get_statistics()
│  │
│  └─ Data:
│     ├─ patterns: Dict[str, LearnedPattern]
│     ├─ constraint_weights: Dict[str, ConstraintWeights]
│     ├─ probability_adjustments: Dict[str, float]
│     └─ statistics: LearningStatistics
│
├─ PatternRecognitionEngine
│  ├─ Methods:
│  │  ├─ extract_local_patterns()
│  │  ├─ canonicalize_pattern()
│  │  ├─ match_known_patterns()
│  │  ├─ learn_new_pattern()
│  │  └─ get_pattern_confidence()
│  │
│  └─ Dependencies:
│     └─ knowledge_base: KnowledgeBase
│
├─ ConstraintLearningEngine
│  ├─ Methods:
│  │  ├─ extract_constraints()
│  │  ├─ analyze_constraint_relationships()
│  │  ├─ learn_constraint_weights()
│  │  └─ predict_constraint_satisfaction()
│  │
│  └─ Dependencies:
│     └─ knowledge_base: KnowledgeBase
│
├─ ProbabilityRefinementEngine
│  ├─ Methods:
│  │  ├─ refine_probability()
│  │  ├─ learn_probability_adjustments()
│  │  ├─ build_bayesian_model()
│  │  └─ calculate_confidence_interval()
│  │
│  └─ Dependencies:
│     ├─ knowledge_base: KnowledgeBase
│     ├─ pattern_engine: PatternRecognitionEngine
│     └─ constraint_engine: ConstraintLearningEngine
│
└─ LearningSolver
   ├─ Methods:
   │  ├─ calculate_probabilities()
   │  ├─ get_detailed_analysis()
   │  └─ set_use_learning()
   │
   └─ Dependencies:
      ├─ probability_solver: ProbabilitySolver (hardcoded)
      ├─ pattern_engine: PatternRecognitionEngine
      ├─ constraint_engine: ConstraintLearningEngine
      └─ probability_engine: ProbabilityRefinementEngine
```

---

## Decision Flow

```
                    New Board State
                          ↓
            ┌─────────────────────────┐
            │ Is learning enabled?    │
            └──────┬────────┬─────────┘
                   NO      YES
                   │        │
                   ↓        ↓
        ┌──────────────┐  ┌──────────────────────┐
        │ Use Hardcoded│  │ Try Learning First   │
        │ Solver Only  │  └──────────┬───────────┘
        └──────┬───────┘             ↓
               │         ┌─────────────────────────┐
               │         │ Sufficient Training?    │
               │         └──────┬────────┬─────────┘
               │               YES      NO
               │                │        │
               │                ↓        │
               │    ┌────────────────────│─────┐
               │    │ Match Patterns     │     │
               │    │ Apply Weights      │     │
               │    │ Refine Probabilities     │
               │    └────────┬───────────┘     │
               │             ↓                 │
               │    ┌──────────────────┐      │
               │    │ Confidence high? │      │
               │    └──────┬─────┬─────┘      │
               │          YES   NO            │
               │           │     └─────────────┘
               │           ↓                   ↓
               │    ┌────────────┐    ┌──────────────┐
               └───▶│  Combine   │◀───│ Use Hardcoded│
                    │ Learn+Hard │    │  (Fallback)  │
                    └─────┬──────┘    └──────────────┘
                          ↓
                   ┌────────────────┐
                   │ Return Results │
                   │ - Probabilities│
                   │ - Confidence   │
                   │ - Explanation  │
                   └────────────────┘
```

---

## Performance Optimization

```
┌────────────────────────────────────────────────────────────┐
│              PERFORMANCE OPTIMIZATION STRATEGIES            │
│                                                              │
│  BOTTLENECK              SOLUTION                  SPEEDUP  │
│  ──────────              ────────                  ───────  │
│                                                              │
│  Pattern Matching    ┌────────────────────┐                │
│  (10ms → 3ms)       │ 1. Spatial Index   │      3.3x       │
│                     │    - Grid-based    │                 │
│                     │    - O(1) lookup   │                 │
│                     └────────────────────┘                 │
│                                                              │
│  Knowledge Load      ┌────────────────────┐                │
│  (500ms → 50ms)     │ 2. Lazy Loading    │      10x       │
│                     │    - Load on demand│                 │
│                     │    - Cache in RAM  │                 │
│                     └────────────────────┘                 │
│                                                              │
│  Probability Calc    ┌────────────────────┐                │
│  (30ms → 10ms)      │ 3. Incremental     │      3x        │
│                     │    - Only changed  │                 │
│                     │    - Reuse results │                 │
│                     └────────────────────┘                 │
│                                                              │
│  Pattern Search      ┌────────────────────┐                │
│  (20ms → 5ms)       │ 4. Hash Table      │      4x        │
│                     │    - Canonical key │                 │
│                     │    - O(1) lookup   │                 │
│                     └────────────────────┘                 │
│                                                              │
│  Memory Usage        ┌────────────────────┐                │
│  (50MB → 15MB)      │ 5. Pruning         │      3.3x      │
│                     │    - Remove old    │                 │
│                     │    - Compress JSON │                 │
│                     └────────────────────┘                 │
│                                                              │
│  TOTAL OVERHEAD: 50ms → 15ms              3.3x speedup     │
│                                                              │
└────────────────────────────────────────────────────────────┘
```

---

## Error Handling Flow

```
                    Operation Start
                          ↓
                    ┌───────────┐
                    │  Try      │
                    │  Learning │
                    └─────┬─────┘
                          │
              ┌───────────┴───────────┐
              │                       │
           SUCCESS                 ERROR
              │                       │
              ↓                       ↓
    ┌──────────────────┐   ┌──────────────────┐
    │ Return Result    │   │ What type?       │
    │ with Confidence  │   └─────┬─────┬──────┘
    └──────────────────┘         │     │
                              NO  │     │  BAD
                             DATA │     │  DATA
                                 │     │
                                 ↓     ↓
                    ┌──────────────┐ ┌─────────────┐
                    │ Use Hardcoded│ │ Validate &  │
                    │ Solver       │ │ Retry       │
                    │ (Fallback 1) │ └──────┬──────┘
                    └──────┬───────┘        │
                           │           Still Bad?
                           │                │
                           ↓                ↓
                    ┌──────────────────────────┐
                    │ Log Warning              │
                    │ - What failed            │
                    │ - Why failed             │
                    │ - Fallback used          │
                    └────────┬─────────────────┘
                             ↓
                    ┌──────────────────┐
                    │ Return Result    │
                    │ (Never fail!)    │
                    └──────────────────┘
```

---

**End of Visual Diagrams**

All diagrams use ASCII art for maximum compatibility and clarity.
For implementation details, see:
- LEARNING_ARCHITECTURE.md
- LEARNING_IMPLEMENTATION_GUIDE.md
- LEARNING_QUICK_REFERENCE.md
