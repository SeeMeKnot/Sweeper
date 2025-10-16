# Minesweeper Learning Architecture
## Teaching the Analyzer Minesweeper Logic and Statistical Theory

**Version:** 1.0
**Date:** 2025-10-14
**Status:** Design Complete - Ready for Implementation

---

## Executive Summary

This architecture enhances the existing minesweeper analyzer to **learn** minesweeper logic, patterns, and statistical relationships from training data, rather than relying solely on hardcoded rules. The system will capture complete board states before and after moves, extract constraint relationships, identify common patterns, and build a statistical understanding of probability relationships.

### Key Goals
1. **Pattern Learning**: Automatically discover common minesweeper configurations (1-2-1, 1-2-2-1, etc.)
2. **Constraint Learning**: Learn which tile relationships are most predictive
3. **Probability Refinement**: Improve probability calculations using historical success rates
4. **Statistical Theory**: Build Bayesian inference models from actual gameplay
5. **Backward Compatibility**: Maintain existing color training and hardcoded solver as fallback

---

## 1. Training Data Schema

### 1.1 Enhanced Training Data Structure

The new training data extends the existing RGB color training with complete board state capture:

```json
{
  "schema_version": "2.0",
  "session_metadata": {
    "timestamp": "2025-10-14T02:32:50.355089",
    "session_id": "uuid-v4",
    "game_type": "expert|intermediate|beginner",
    "grid_size": {"rows": 16, "cols": 30},
    "total_mines": 99
  },

  "legacy_color_training": {
    "grid_config": { /* existing grid line data */ },
    "tile_labels": { /* existing RGB color samples */ }
  },

  "board_snapshots": [
    {
      "snapshot_id": "uuid-v4",
      "timestamp": "2025-10-14T02:33:15.123456",
      "snapshot_type": "pre_move|post_move|game_end",
      "move_number": 15,

      "board_state": {
        "rows": 16,
        "cols": 30,
        "tiles": [
          {
            "row": 0,
            "col": 0,
            "state": "covered|uncovered|flagged",
            "value": -2,  // -2=unknown, -1=mine, 0=empty, 1-8=number
            "rgb_sample": [76, 84, 92],
            "confidence": 0.95
          }
        ]
      },

      "action_taken": {
        "action_type": "reveal|flag|chord|none",
        "target_tile": {"row": 5, "col": 10},
        "predicted_probability": 0.15,
        "reasoning": "constraint_solver",
        "was_safe": true,  // Ground truth after reveal
        "was_mine": false
      },

      "constraints_active": [
        {
          "center_tile": {"row": 4, "col": 9},
          "number_value": 2,
          "covered_neighbors": [
            {"row": 5, "col": 10},
            {"row": 4, "col": 10}
          ],
          "flagged_neighbors": [],
          "constraint_equation": "X1 + X2 = 2"
        }
      ],

      "patterns_detected": [
        {
          "pattern_type": "1-2-1",
          "confidence": 0.85,
          "tiles_involved": [
            {"row": 3, "col": 8},
            {"row": 3, "col": 9},
            {"row": 3, "col": 10}
          ],
          "canonical_form": "1-2-1_horizontal"
        }
      ]
    }
  ],

  "pattern_annotations": [
    {
      "pattern_id": "uuid-v4",
      "pattern_name": "1-2-1_safe_edges",
      "frequency": 12,
      "description": "Three consecutive numbers 1-2-1 in a row",
      "tiles": [
        {"row": 3, "col": 8, "value": 1},
        {"row": 3, "col": 9, "value": 2},
        {"row": 3, "col": 10, "value": 1}
      ],
      "safe_deductions": [
        {"row": 2, "col": 8},
        {"row": 2, "col": 10}
      ],
      "mine_deductions": [
        {"row": 2, "col": 9}
      ],
      "success_rate": 0.92,
      "user_confirmed": true
    }
  ],

  "outcome_data": {
    "game_result": "won|lost|in_progress",
    "revealed_mines": [
      {"row": 5, "col": 10, "was_flagged": false, "exploded": true}
    ],
    "final_board_state": { /* complete ground truth */ }
  },

  "statistics": {
    "total_moves": 45,
    "safe_moves": 43,
    "mine_hits": 1,
    "flags_placed": 15,
    "flags_correct": 14,
    "prediction_accuracy": 0.956
  }
}
```

### 1.2 Key Schema Innovations

1. **Board Snapshots**: Captures complete board state at multiple points
   - Pre-move: State before action
   - Post-move: State after action (reveals ground truth)
   - Game-end: Final board with all mines visible

2. **Constraint Tracking**: Records active constraints at decision points
   - Links constraints to tiles
   - Captures constraint equations
   - Tracks which constraints led to correct predictions

3. **Pattern Annotations**: User or system can mark common patterns
   - Named patterns for easy reference
   - Canonical forms for pattern matching
   - Success rates for each pattern type
   - Safe/mine deductions associated with pattern

4. **Ground Truth Capture**: After each move, records actual outcome
   - Was prediction correct?
   - What was revealed?
   - Updates confidence scores

5. **Backward Compatibility**: Legacy RGB color training preserved
   - Existing color calibration still works
   - Seamless upgrade path

---

## 2. Learning Module Architecture

### 2.1 System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Minesweeper Analyzer                          │
│                                                                   │
│  ┌────────────────┐         ┌──────────────────┐               │
│  │   Vision Layer  │────────▶│  Board State     │               │
│  │  (existing)     │         │  Recognition     │               │
│  └────────────────┘         └──────────────────┘               │
│                                      │                            │
│                                      ▼                            │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              LEARNING LAYER (NEW)                        │   │
│  │                                                           │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │   │
│  │  │   Pattern     │  │  Constraint   │  │ Probability  │ │   │
│  │  │  Recognition  │  │   Learning    │  │  Refinement  │ │   │
│  │  │   Engine      │  │    Engine     │  │   Engine     │ │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘ │   │
│  │         │                  │                  │         │   │
│  │         └──────────────────┴──────────────────┘         │   │
│  │                           │                              │   │
│  │                  ┌────────▼────────┐                    │   │
│  │                  │  Knowledge Base  │                    │   │
│  │                  │   (Learned Data) │                    │   │
│  │                  └─────────────────┘                    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                      │                            │
│                                      ▼                            │
│  ┌────────────────────────────────────────────────────────┐    │
│  │           DECISION LAYER                                │    │
│  │                                                          │    │
│  │  ┌──────────────┐         ┌──────────────────┐        │    │
│  │  │  Enhanced     │────────▶│   Hybrid Solver   │        │    │
│  │  │  Probability  │         │  (Learned +       │        │    │
│  │  │  Solver       │         │   Hardcoded)      │        │    │
│  │  └──────────────┘         └──────────────────┘        │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Module Responsibilities

#### 2.2.1 Pattern Recognition Engine

**Location**: `C:\Users\tanea\Desktop\1m\Sweeper\data\learning\pattern_engine.py`

**Purpose**: Automatically discover and recognize common minesweeper patterns.

**Key Functions**:
```python
class PatternRecognitionEngine:
    def extract_local_patterns(self, board_state: BoardState,
                              window_size: int = 3) -> List[Pattern]

    def canonicalize_pattern(self, pattern: Pattern) -> str

    def match_known_patterns(self, board_state: BoardState) -> List[PatternMatch]

    def learn_new_pattern(self, pattern: Pattern, outcome: Outcome)

    def get_pattern_confidence(self, pattern_id: str) -> float
```

**Pattern Types Detected**:
- Linear patterns: 1-2-1, 1-2-2-1, 1-1
- Corner patterns: L-shapes, T-junctions
- Box patterns: 2x2 number formations
- Symmetric patterns: Mirrored configurations
- Complex patterns: Learned from repeated observations

**Pattern Storage**:
```json
{
  "pattern_id": "121_horizontal",
  "canonical_form": "[1,2,1]",
  "orientation": "horizontal",
  "occurrences": 156,
  "success_rate": 0.94,
  "safe_tiles_relative": [(-1, -1), (-1, 1)],
  "mine_tiles_relative": [(-1, 0)],
  "confidence": 0.94
}
```

#### 2.2.2 Constraint Learning Engine

**Location**: `C:\Users\tanea\Desktop\1m\Sweeper\data\learning\constraint_engine.py`

**Purpose**: Learn which constraint relationships are most predictive and how to weight them.

**Key Functions**:
```python
class ConstraintLearningEngine:
    def extract_constraints(self, board_state: BoardState) -> List[Constraint]

    def analyze_constraint_relationships(self,
                                        constraints: List[Constraint]) -> ConstraintGraph

    def learn_constraint_weights(self,
                                historical_data: List[ConstraintOutcome])

    def predict_constraint_satisfaction(self,
                                       constraints: List[Constraint]) -> Dict[Position, float]

    def identify_key_constraints(self,
                                 constraint_graph: ConstraintGraph) -> List[Constraint]
```

**Learning Approach**:
1. **Constraint Effectiveness**: Track which constraint types lead to correct predictions
2. **Constraint Overlap**: Learn how overlapping constraints affect probabilities
3. **Constraint Priority**: Some constraints are more reliable than others
4. **Constraint Patterns**: Certain constraint combinations have known solutions

**Constraint Weight Learning**:
- Start with uniform weights (1.0 for all constraints)
- Update weights based on prediction accuracy
- Higher weight = more reliable constraint type
- Uses exponential moving average for stability

#### 2.2.3 Probability Refinement Engine

**Location**: `C:\Users\tanea\Desktop\1m\Sweeper\data\learning\probability_engine.py`

**Purpose**: Refine probability estimates using historical success rates and Bayesian inference.

**Key Functions**:
```python
class ProbabilityRefinementEngine:
    def refine_probability(self,
                          base_probability: float,
                          context: BoardContext) -> float

    def learn_probability_adjustments(self,
                                     predictions: List[PredictionOutcome])

    def build_bayesian_model(self,
                            training_data: List[BoardSnapshot]) -> BayesianModel

    def calculate_confidence_interval(self,
                                     probability: float,
                                     sample_size: int) -> Tuple[float, float]

    def detect_probability_biases(self) -> Dict[str, float]
```

**Refinement Strategy**:
1. **Base Probability**: From hardcoded constraint solver
2. **Historical Adjustment**: Based on success rate in similar situations
3. **Pattern Bonus**: Add confidence if known pattern detected
4. **Context Weighting**: Board state context affects reliability
5. **Confidence Scoring**: How certain are we of this probability?

**Bayesian Learning**:
```
P(mine|observation) = P(observation|mine) * P(mine) / P(observation)

Where:
- P(mine): Prior probability from constraint solver
- P(observation|mine): Likelihood from learned patterns
- P(observation): Evidence from historical data
```

### 2.3 Knowledge Base

**Location**: `C:\Users\tanea\Desktop\1m\Sweeper\data\learning\knowledge_base.py`

**Purpose**: Centralized storage and retrieval of learned knowledge.

**Storage Format**:
```python
class KnowledgeBase:
    def __init__(self, storage_path: str):
        self.patterns: Dict[str, LearnedPattern] = {}
        self.constraints: Dict[str, ConstraintWeights] = {}
        self.probability_adjustments: Dict[str, float] = {}
        self.statistics: LearningStatistics = {}

    def save_to_disk(self, path: str)
    def load_from_disk(self, path: str)

    def add_pattern(self, pattern: LearnedPattern)
    def get_pattern(self, pattern_id: str) -> Optional[LearnedPattern]

    def update_constraint_weight(self, constraint_type: str, weight: float)
    def get_constraint_weight(self, constraint_type: str) -> float

    def query_similar_situations(self,
                                 board_state: BoardState,
                                 k: int = 5) -> List[HistoricalMatch]
```

**Storage Files**:
- `knowledge_base/patterns.json`: Learned patterns
- `knowledge_base/constraints.json`: Constraint weights
- `knowledge_base/probabilities.json`: Probability adjustments
- `knowledge_base/statistics.json`: Overall learning statistics

---

## 3. Integration with Existing Code

### 3.1 Enhanced Probability Solver

**File**: `C:\Users\tanea\Desktop\1m\Sweeper\data\solver\probability_solver.py`

**Changes Required**:

```python
class ProbabilitySolver:
    def __init__(self, use_learning: bool = True):
        self.logger = logging.getLogger(__name__)
        self.constraint_solver = ConstraintSolver()

        # NEW: Learning components
        self.use_learning = use_learning
        if use_learning:
            self.pattern_engine = PatternRecognitionEngine()
            self.constraint_engine = ConstraintLearningEngine()
            self.probability_engine = ProbabilityRefinementEngine()
            self.knowledge_base = KnowledgeBase()

    def calculate_probabilities(self, board: BoardState) -> np.ndarray:
        """Enhanced with learning-based refinement."""

        # Step 1: Get base probabilities (existing logic)
        base_probabilities = self._calculate_base_probabilities(board)

        if not self.use_learning:
            return base_probabilities

        # Step 2: Check for known patterns (NEW)
        pattern_matches = self.pattern_engine.match_known_patterns(board)

        # Step 3: Apply learned constraint weights (NEW)
        weighted_constraints = self.constraint_engine.analyze_constraints(
            self.find_constraints(board)
        )

        # Step 4: Refine probabilities using learning (NEW)
        refined_probabilities = self.probability_engine.refine_probabilities(
            base_probabilities,
            pattern_matches,
            weighted_constraints,
            board
        )

        # Step 5: Return hybrid result
        return refined_probabilities
```

**Integration Strategy**:
1. **Fallback to Hardcoded**: If learning disabled or no learned data
2. **Gradual Confidence**: Start with low weight on learned data, increase as more training
3. **Monitoring**: Track when learned data improves/degrades performance
4. **Override Safety**: Never suggest a move with <5% confidence

### 3.2 Training Data Capture

**File**: `C:\Users\tanea\Desktop\1m\Sweeper\data\unified_training_tool.py`

**Enhancement Required**:

```python
class UnifiedTrainingTool:
    def __init__(self, parent_window=None):
        # Existing initialization...

        # NEW: Board state tracking
        self.board_snapshots = []
        self.current_snapshot = None
        self.move_counter = 0

        # NEW: Learning capture mode
        self.learning_mode = tk.BooleanVar(value=False)

    def _create_ui(self):
        # Existing UI...

        # NEW: Add learning mode toggle
        ttk.Checkbutton(
            toolbar,
            text="Learning Mode (Capture Board States)",
            variable=self.learning_mode
        ).pack(side=tk.LEFT, padx=5)

        # NEW: Capture board state button
        ttk.Button(
            toolbar,
            text="📸 Capture Board State",
            command=self._capture_board_state
        ).pack(side=tk.LEFT, padx=2)

    def _capture_board_state(self):
        """Capture complete board state for learning."""
        if not self.learning_mode.get():
            messagebox.showwarning("Learning Mode",
                                  "Enable learning mode first")
            return

        # Read all tiles
        board_state = self._read_current_board_state()

        # Extract constraints
        constraints = self._extract_constraints(board_state)

        # Detect patterns
        patterns = self._detect_patterns(board_state)

        # Create snapshot
        snapshot = {
            "snapshot_id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "snapshot_type": "manual",
            "move_number": self.move_counter,
            "board_state": board_state,
            "constraints_active": constraints,
            "patterns_detected": patterns
        }

        self.board_snapshots.append(snapshot)
        self.move_counter += 1

        self.status_label.config(
            text=f"Board state captured (#{self.move_counter})"
        )
```

**New Workflow**:
1. Enable "Learning Mode"
2. Capture board state BEFORE making a move
3. Make move in actual game
4. Capture board state AFTER move (reveals ground truth)
5. System compares pre/post to learn from outcome
6. Repeat for multiple moves/games

### 3.3 Backward Compatibility

**Compatibility Layer**: `C:\Users\tanea\Desktop\1m\Sweeper\data\learning\compatibility.py`

```python
class LearningCompatibilityLayer:
    """Ensures learning system doesn't break existing functionality."""

    @staticmethod
    def convert_legacy_training_data(legacy_data: dict) -> dict:
        """Convert old RGB-only training to new format."""
        return {
            "schema_version": "2.0",
            "legacy_color_training": legacy_data,
            "board_snapshots": [],
            "pattern_annotations": [],
            "outcome_data": None
        }

    @staticmethod
    def is_learning_available() -> bool:
        """Check if learning modules can be used."""
        try:
            from learning import PatternRecognitionEngine
            return True
        except ImportError:
            return False

    @staticmethod
    def fallback_to_hardcoded(reason: str):
        """Gracefully fall back to hardcoded solver."""
        logger.warning(f"Falling back to hardcoded solver: {reason}")
```

---

## 4. Data Flow Diagrams

### 4.1 Training Data Capture Flow

```
┌─────────────┐
│   User      │
│  Playing    │
│ Minesweeper │
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│ 1. Capture Screen   │
│    (existing)       │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ 2. Detect Grid      │
│    Classify Tiles   │
│    (existing)       │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐     ┌──────────────────┐
│ 3. Build Board      │────▶│  Board Snapshot  │
│    State Object     │     │    (pre-move)    │
└──────┬──────────────┘     └──────────────────┘
       │
       ▼
┌─────────────────────┐
│ 4. Extract          │
│    Constraints &    │
│    Patterns (NEW)   │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ 5. User Makes Move  │
│    in Actual Game   │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐     ┌──────────────────┐
│ 6. Capture Post-    │────▶│  Board Snapshot  │
│    Move State       │     │   (post-move)    │
└──────┬──────────────┘     └──────────────────┘
       │
       ▼
┌─────────────────────┐
│ 7. Compare Pre/Post │
│    Extract Ground   │
│    Truth (NEW)      │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ 8. Update Knowledge │
│    Base (NEW)       │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ 9. Save Enhanced    │
│    Training Data    │
└─────────────────────┘
```

### 4.2 Probability Calculation Flow (Enhanced)

```
┌─────────────────────┐
│   Board State       │
└──────┬──────────────┘
       │
       ├──────────────────┬──────────────────┬──────────────────┐
       ▼                  ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Hardcoded   │  │   Pattern    │  │  Constraint  │  │  Historical  │
│  Constraint  │  │  Recognition │  │   Learning   │  │    Data      │
│   Solver     │  │    (NEW)     │  │    (NEW)     │  │   (NEW)      │
│  (existing)  │  │              │  │              │  │              │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │                 │
       │                 │                 │                 │
       └─────────────────┴─────────────────┴─────────────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │  Probability Fusion   │
                     │      Engine           │
                     └───────────┬───────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │ Confidence Scoring    │
                     └───────────┬───────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │  Final Probabilities  │
                     │   (per tile)          │
                     └───────────────────────┘
```

### 4.3 Learning Update Flow

```
┌─────────────────────┐
│  New Training Data  │
│    (with outcomes)  │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ 1. Validate Data    │
│    Schema v2.0      │
└──────┬──────────────┘
       │
       ├──────────────────┬──────────────────┬──────────────────┐
       ▼                  ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Pattern     │  │  Constraint  │  │ Probability  │  │  Statistics  │
│  Learning    │  │  Weight      │  │  Refinement  │  │   Update     │
│              │  │  Update      │  │   Learning   │  │              │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │                 │
       └─────────────────┴─────────────────┴─────────────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │   Knowledge Base      │
                     │   Persistence         │
                     └───────────┬───────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │  Learning Complete    │
                     │  (ready for use)      │
                     └───────────────────────┘
```

---

## 5. File Structure and Organization

### 5.1 New Directory Structure

```
C:\Users\tanea\Desktop\1m\Sweeper\data\
├── learning/                          # NEW: Learning system
│   ├── __init__.py
│   ├── pattern_engine.py              # Pattern recognition
│   ├── constraint_engine.py           # Constraint learning
│   ├── probability_engine.py          # Probability refinement
│   ├── knowledge_base.py              # Knowledge storage
│   ├── compatibility.py               # Backward compatibility
│   ├── bayesian_model.py              # Bayesian inference
│   └── utils.py                       # Learning utilities
│
├── learning_data/                     # NEW: Learned knowledge storage
│   ├── patterns.json                  # Learned patterns
│   ├── constraints.json               # Constraint weights
│   ├── probabilities.json             # Probability adjustments
│   ├── statistics.json                # Learning statistics
│   └── archives/                      # Versioned backups
│       ├── patterns_v1.json
│       └── patterns_v2.json
│
├── training_data/                     # EXISTING: Enhanced format
│   ├── unified_training_*.json        # Old format (schema v1)
│   ├── learning_session_*.json        # NEW: New format (schema v2)
│   └── archives/
│
├── solver/                            # EXISTING: Enhanced
│   ├── probability_solver.py          # MODIFIED: Add learning integration
│   ├── constraint_solver.py           # EXISTING: No changes
│   ├── board_state.py                 # EXISTING: No changes
│   └── learning_solver.py             # NEW: Learning-enhanced solver
│
├── vision/                            # EXISTING: No changes
│   ├── board_detector.py
│   ├── tile_classifier.py
│   └── color_calibrator.py
│
├── utils/                             # EXISTING: Minor additions
│   ├── training_data_loader.py        # EXISTING: Support schema v2
│   └── learning_utils.py              # NEW: Learning helpers
│
└── unified_training_tool.py           # MODIFIED: Add learning capture
```

### 5.2 Files to Create

1. **Core Learning Modules**:
   - `learning/pattern_engine.py` (~500 lines)
   - `learning/constraint_engine.py` (~400 lines)
   - `learning/probability_engine.py` (~450 lines)
   - `learning/knowledge_base.py` (~300 lines)
   - `learning/bayesian_model.py` (~250 lines)
   - `learning/compatibility.py` (~150 lines)
   - `learning/utils.py` (~200 lines)

2. **Integration**:
   - `solver/learning_solver.py` (~350 lines)
   - `utils/learning_utils.py` (~200 lines)

3. **Testing**:
   - `tests/test_pattern_engine.py`
   - `tests/test_constraint_engine.py`
   - `tests/test_probability_engine.py`
   - `tests/test_learning_integration.py`

4. **Documentation**:
   - `learning/README.md`
   - `learning/PATTERNS.md` (pattern catalog)
   - `learning/API.md` (API documentation)

### 5.3 Files to Modify

1. **Enhanced Probability Solver**:
   - `solver/probability_solver.py`
   - Add learning integration hooks
   - Add fallback logic
   - ~50 lines added

2. **Training Tool Enhancement**:
   - `unified_training_tool.py`
   - Add board state capture
   - Add learning mode
   - ~200 lines added

3. **Training Data Loader**:
   - `utils/training_data_loader.py`
   - Support schema v2.0
   - Maintain v1.0 compatibility
   - ~100 lines added

4. **Board State**:
   - `solver/board_state.py`
   - Add serialization methods
   - Add comparison methods
   - ~80 lines added

### 5.4 Module Dependencies

```
learning/pattern_engine.py
├── solver/board_state.py
├── learning/knowledge_base.py
└── learning/utils.py

learning/constraint_engine.py
├── solver/board_state.py
├── solver/constraint_solver.py
├── learning/knowledge_base.py
└── learning/utils.py

learning/probability_engine.py
├── learning/pattern_engine.py
├── learning/constraint_engine.py
├── learning/bayesian_model.py
└── learning/knowledge_base.py

solver/learning_solver.py
├── solver/probability_solver.py
├── learning/pattern_engine.py
├── learning/constraint_engine.py
└── learning/probability_engine.py
```

---

## 6. API Design

### 6.1 Pattern Recognition API

```python
# Query patterns
pattern_engine = PatternRecognitionEngine()
pattern_engine.load_knowledge_base("learning_data/patterns.json")

# Find patterns in current board
matches = pattern_engine.match_known_patterns(board_state)
# Returns: List[PatternMatch]
#   - pattern_id: str
#   - confidence: float
#   - tiles: List[Position]
#   - safe_tiles: List[Position]
#   - mine_tiles: List[Position]

# Learn from new data
for snapshot in training_data["board_snapshots"]:
    pattern_engine.extract_and_learn_patterns(snapshot)

# Get pattern statistics
stats = pattern_engine.get_statistics()
# Returns: {
#   "total_patterns": 145,
#   "high_confidence_patterns": 87,
#   "average_success_rate": 0.91
# }
```

### 6.2 Constraint Learning API

```python
# Initialize
constraint_engine = ConstraintLearningEngine()
constraint_engine.load_weights("learning_data/constraints.json")

# Extract constraints
constraints = constraint_engine.extract_constraints(board_state)

# Get weighted probabilities
weighted_probs = constraint_engine.predict_constraint_satisfaction(constraints)
# Returns: Dict[Position, float]

# Learn from outcomes
constraint_engine.update_weights(
    constraints=constraints,
    predictions=predictions,
    outcomes=actual_outcomes
)
```

### 6.3 Probability Refinement API

```python
# Initialize
prob_engine = ProbabilityRefinementEngine()
prob_engine.load_model("learning_data/probabilities.json")

# Refine single probability
refined_prob = prob_engine.refine_probability(
    base_probability=0.45,
    context={
        "patterns": pattern_matches,
        "constraints": constraints,
        "board_state": board_state
    }
)
# Returns: float (refined probability)

# Get confidence interval
confidence = prob_engine.get_confidence(
    probability=refined_prob,
    sample_size=50  # How many similar situations seen
)
# Returns: (lower_bound, upper_bound, confidence_score)
```

### 6.4 Knowledge Base API

```python
# Initialize
kb = KnowledgeBase("learning_data/")

# Query similar situations
similar = kb.query_similar_situations(
    current_board_state,
    k=5  # Top 5 matches
)
# Returns: List[HistoricalMatch]
#   - similarity_score: float
#   - board_snapshot: dict
#   - outcome: dict

# Add new knowledge
kb.add_pattern(learned_pattern)
kb.update_constraint_weight("adjacent_constraint", 1.05)
kb.add_probability_adjustment("edge_tiles", -0.02)

# Persistence
kb.save_to_disk()
kb.load_from_disk()
```

### 6.5 Integrated Solver API

```python
# Use learning-enhanced solver
solver = LearningSolver(use_learning=True)

# Calculate probabilities (hybrid)
probabilities = solver.calculate_probabilities(board_state)
# Returns: np.ndarray with confidence scores

# Get detailed analysis
analysis = solver.get_detailed_analysis(board_state)
# Returns: {
#   "probabilities": np.ndarray,
#   "patterns_found": List[PatternMatch],
#   "constraints_used": List[Constraint],
#   "learning_contribution": float,  # 0-1 how much learning helped
#   "confidence": float,
#   "recommended_move": Position
# }

# Disable learning (fallback)
solver.set_use_learning(False)
```

---

## 7. Implementation Phases

### Phase 1: Foundation (Week 1)
**Priority**: Critical
**Estimated Effort**: 16-20 hours

**Deliverables**:
1. Enhanced training data schema (v2.0)
2. Knowledge base storage system
3. Compatibility layer for existing code
4. Basic pattern recognition (hardcoded patterns only)

**Files to Create**:
- `learning/__init__.py`
- `learning/knowledge_base.py`
- `learning/compatibility.py`
- `learning_data/` directory structure

**Files to Modify**:
- `solver/board_state.py` (add serialization)

**Success Criteria**:
- Schema v2.0 documented and validated
- Can save/load knowledge base
- Existing system still works (no regressions)
- Can recognize 5 hardcoded patterns

---

### Phase 2: Data Capture (Week 2)
**Priority**: High
**Estimated Effort**: 12-16 hours

**Deliverables**:
1. Enhanced training tool with board state capture
2. Pre-move and post-move snapshot system
3. Constraint extraction from board state
4. Ground truth comparison logic

**Files to Create**:
- `learning/utils.py`
- `utils/learning_utils.py`

**Files to Modify**:
- `unified_training_tool.py` (add learning mode)
- `utils/training_data_loader.py` (support schema v2)

**Success Criteria**:
- Can capture complete board state
- Can extract constraints from board
- Can compare pre/post snapshots
- Can save in schema v2.0 format

---

### Phase 3: Pattern Learning (Week 3)
**Priority**: High
**Estimated Effort**: 20-24 hours

**Deliverables**:
1. Full pattern recognition engine
2. Pattern canonicalization
3. Pattern learning from examples
4. Pattern matching API

**Files to Create**:
- `learning/pattern_engine.py`
- `tests/test_pattern_engine.py`
- `learning/PATTERNS.md`

**Success Criteria**:
- Can extract patterns from board state
- Can learn new patterns from training data
- Can match patterns in real-time
- Pattern recognition accuracy >85%

---

### Phase 4: Constraint Learning (Week 4)
**Priority**: Medium
**Estimated Effort**: 16-20 hours

**Deliverables**:
1. Constraint learning engine
2. Constraint weight learning
3. Constraint relationship analysis
4. Constraint-based prediction

**Files to Create**:
- `learning/constraint_engine.py`
- `tests/test_constraint_engine.py`

**Success Criteria**:
- Can analyze constraint relationships
- Can learn constraint weights from outcomes
- Weighted constraints improve predictions
- Weight learning converges after 50+ examples

---

### Phase 5: Probability Refinement (Week 5)
**Priority**: Medium
**Estimated Effort**: 18-22 hours

**Deliverables**:
1. Probability refinement engine
2. Bayesian inference model
3. Historical data analysis
4. Confidence scoring

**Files to Create**:
- `learning/probability_engine.py`
- `learning/bayesian_model.py`
- `tests/test_probability_engine.py`

**Success Criteria**:
- Can refine base probabilities using learning
- Bayesian model improves predictions
- Confidence scores are calibrated
- Refinement provides 5-10% accuracy boost

---

### Phase 6: Integration (Week 6)
**Priority**: Critical
**Estimated Effort**: 14-18 hours

**Deliverables**:
1. Learning-enhanced probability solver
2. Hybrid decision system
3. Integration tests
4. Performance benchmarks

**Files to Create**:
- `solver/learning_solver.py`
- `tests/test_learning_integration.py`

**Files to Modify**:
- `solver/probability_solver.py` (add learning hooks)

**Success Criteria**:
- Learning solver integrated with existing code
- Fallback to hardcoded solver works
- No performance regression
- Learning improves accuracy by 10-15%

---

### Phase 7: Documentation & Polish (Week 7)
**Priority**: Medium
**Estimated Effort**: 10-12 hours

**Deliverables**:
1. Complete API documentation
2. User guide for learning mode
3. Pattern catalog
4. Example notebooks

**Files to Create**:
- `learning/README.md`
- `learning/API.md`
- `examples/learning_tutorial.ipynb`

**Success Criteria**:
- All APIs documented
- Clear user guide for training
- Pattern catalog with 20+ patterns
- Working example notebooks

---

## 8. Performance Considerations

### 8.1 Real-time Constraints

The learning system must not slow down real-time gameplay:

**Performance Targets**:
- Pattern matching: <10ms per board
- Constraint analysis: <20ms per board
- Probability refinement: <15ms per board
- Total overhead: <50ms per move

**Optimization Strategies**:
1. **Caching**: Cache pattern matches for unchanged regions
2. **Lazy Loading**: Load knowledge base only when needed
3. **Incremental Updates**: Update only affected constraints
4. **Pruning**: Limit pattern search to frontier tiles
5. **Indexing**: Use spatial indexing for pattern lookup

### 8.2 Memory Usage

Knowledge base grows with training data:

**Memory Targets**:
- Pattern database: <10MB for 1000 patterns
- Constraint weights: <1MB
- Probability adjustments: <2MB
- Total: <20MB in-memory footprint

**Storage Strategies**:
1. **Compression**: JSON compression for disk storage
2. **Pruning**: Remove low-confidence patterns periodically
3. **Archiving**: Move old training data to archives
4. **Summarization**: Aggregate multiple similar patterns

### 8.3 Learning Speed

System should learn quickly but avoid overfitting:

**Learning Targets**:
- Useful after: 10 training sessions
- Good performance: 50 training sessions
- Excellent performance: 200+ training sessions

**Learning Rate**:
- Pattern recognition: Fast (5-10 examples needed)
- Constraint weights: Medium (20-30 examples)
- Probability refinement: Slow (50+ examples)

---

## 9. Testing Strategy

### 9.1 Unit Tests

Each learning module has comprehensive unit tests:

```python
# tests/test_pattern_engine.py
def test_pattern_extraction():
    """Test extracting patterns from board state."""

def test_pattern_canonicalization():
    """Test pattern normalization to canonical form."""

def test_pattern_matching():
    """Test matching patterns in new boards."""

def test_pattern_learning():
    """Test learning new patterns from examples."""
```

### 9.2 Integration Tests

Test interaction between components:

```python
# tests/test_learning_integration.py
def test_end_to_end_learning():
    """Test complete learning workflow."""

def test_fallback_to_hardcoded():
    """Test graceful fallback when learning fails."""

def test_hybrid_solver():
    """Test learned + hardcoded solver combination."""
```

### 9.3 Accuracy Tests

Measure learning effectiveness:

```python
# tests/test_accuracy.py
def test_prediction_accuracy():
    """Compare learned predictions to ground truth."""

def test_accuracy_improvement():
    """Verify learning improves over baseline."""

def test_confidence_calibration():
    """Check if confidence scores match actual accuracy."""
```

### 9.4 Performance Tests

Ensure real-time constraints met:

```python
# tests/test_performance.py
def test_pattern_matching_speed():
    """Verify pattern matching <10ms."""

def test_probability_calculation_speed():
    """Verify total overhead <50ms."""

def test_memory_usage():
    """Verify memory footprint <20MB."""
```

---

## 10. Success Metrics

### 10.1 Quantitative Metrics

**Accuracy Improvements**:
- Baseline (hardcoded): 75-80% accuracy
- Target (with learning): 85-90% accuracy
- Stretch goal: 90-95% accuracy

**Learning Efficiency**:
- Useful predictions after 10 training sessions
- 10% improvement after 50 sessions
- 15% improvement after 200 sessions

**Performance**:
- Pattern matching: <10ms
- Total overhead: <50ms
- Memory usage: <20MB

### 10.2 Qualitative Metrics

**User Experience**:
- Learning mode is intuitive
- Training data capture is low-friction
- Learning improves gameplay noticeably
- System explains its reasoning

**Code Quality**:
- Clean separation of concerns
- Backward compatible
- Well documented
- Comprehensive test coverage

---

## 11. Risk Mitigation

### 11.1 Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Learning degrades performance | High | Always fall back to hardcoded solver |
| Overfitting to training data | Medium | Use validation set, prune low-confidence patterns |
| Performance overhead | Medium | Strict performance targets, caching, lazy loading |
| Data corruption | Low | Schema validation, versioned backups |

### 11.2 Data Quality Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Incorrect ground truth | High | User validation, confidence thresholds |
| Insufficient training data | Medium | Gradual confidence increase, minimum sample sizes |
| Biased training data | Medium | Track data distribution, warn on bias |
| Schema incompatibility | Low | Version detection, migration tools |

---

## 12. Future Enhancements

### 12.1 Advanced Learning (Post-MVP)

1. **Deep Learning Integration**:
   - CNN for pattern recognition
   - LSTM for move sequence learning
   - Transformer for board state embedding

2. **Multi-Game Learning**:
   - Learn from multiple minesweeper variants
   - Transfer learning across difficulty levels
   - Meta-learning for quick adaptation

3. **Explainable AI**:
   - Generate natural language explanations
   - Visualize decision process
   - Show which patterns influenced decision

4. **Active Learning**:
   - Request specific training examples
   - Identify uncertain situations
   - Guide user to capture valuable data

### 12.2 Community Features

1. **Pattern Sharing**:
   - Share learned patterns with community
   - Download pattern packs
   - Rate pattern usefulness

2. **Competitive Learning**:
   - Leaderboard for best patterns
   - Pattern discovery challenges
   - Collaborative pattern refinement

---

## 13. Implementation Checklist

### Phase 1: Foundation
- [ ] Design schema v2.0
- [ ] Implement KnowledgeBase class
- [ ] Create compatibility layer
- [ ] Add board state serialization
- [ ] Create learning_data/ directories
- [ ] Write foundation tests
- [ ] Verify no regressions

### Phase 2: Data Capture
- [ ] Add learning mode to training tool
- [ ] Implement board state capture
- [ ] Add constraint extraction
- [ ] Add ground truth comparison
- [ ] Update training_data_loader
- [ ] Write data capture tests
- [ ] Manual test workflow

### Phase 3: Pattern Learning
- [ ] Implement pattern extraction
- [ ] Implement canonicalization
- [ ] Implement pattern matching
- [ ] Implement pattern learning
- [ ] Create pattern catalog
- [ ] Write pattern tests
- [ ] Benchmark pattern matching

### Phase 4: Constraint Learning
- [ ] Implement constraint extraction
- [ ] Implement weight learning
- [ ] Implement relationship analysis
- [ ] Add constraint-based prediction
- [ ] Write constraint tests
- [ ] Verify weight convergence

### Phase 5: Probability Refinement
- [ ] Implement probability refinement
- [ ] Implement Bayesian model
- [ ] Add confidence scoring
- [ ] Add historical analysis
- [ ] Write probability tests
- [ ] Verify calibration

### Phase 6: Integration
- [ ] Create LearningSolver
- [ ] Integrate with ProbabilitySolver
- [ ] Add learning hooks
- [ ] Implement fallback logic
- [ ] Write integration tests
- [ ] Performance benchmarks
- [ ] Accuracy evaluation

### Phase 7: Documentation
- [ ] Write API documentation
- [ ] Write user guide
- [ ] Create pattern catalog
- [ ] Create example notebooks
- [ ] Review all documentation
- [ ] Final code review

---

## 14. Conclusion

This architecture provides a comprehensive framework for teaching the minesweeper analyzer to learn from experience. The system is designed to:

1. **Augment, not replace**: Learning enhances hardcoded logic rather than replacing it
2. **Graceful degradation**: Always falls back to working solution
3. **Incremental improvement**: Gets better with more training data
4. **Low friction**: Minimal user effort to capture training data
5. **Backward compatible**: Existing functionality preserved

The phased implementation approach ensures each component is thoroughly tested before moving forward, minimizing risk while delivering value incrementally.

**Estimated Total Effort**: 6-7 weeks (106-132 hours)
**Team Size**: 1-2 developers
**Risk Level**: Medium (mitigated by fallback mechanisms)

---

## Appendix A: Example Pattern Definitions

### A.1 Classic 1-2-1 Pattern

```json
{
  "pattern_id": "121_horizontal",
  "name": "Classic 1-2-1 Horizontal",
  "canonical_form": "[1,2,1]",
  "orientation": "horizontal",
  "description": "Three consecutive numbers 1-2-1 in a row",
  "safe_tiles_relative": [
    {"dr": -1, "dc": -1},
    {"dr": -1, "dc": 1}
  ],
  "mine_tiles_relative": [
    {"dr": -1, "dc": 0}
  ],
  "confidence": 0.98,
  "occurrences": 234,
  "success_rate": 0.98
}
```

### A.2 Corner Pattern

```json
{
  "pattern_id": "corner_11",
  "name": "Corner Double One",
  "canonical_form": "[[1,_],[1,_]]",
  "orientation": "top_left",
  "description": "Two 1s forming an L-shape at corner",
  "safe_tiles_relative": [
    {"dr": 0, "dc": 1},
    {"dr": 1, "dc": 0},
    {"dr": 1, "dc": 1}
  ],
  "mine_tiles_relative": [
    {"dr": -1, "dc": 0},
    {"dr": 0, "dc": -1}
  ],
  "confidence": 0.92,
  "occurrences": 89,
  "success_rate": 0.94
}
```

---

## Appendix B: API Usage Examples

### B.1 Complete Workflow Example

```python
from learning import PatternRecognitionEngine, ConstraintLearningEngine
from learning import ProbabilityRefinementEngine, KnowledgeBase
from solver import LearningSolver
from solver.board_state import BoardState

# Initialize learning system
kb = KnowledgeBase("learning_data/")
kb.load_from_disk()

pattern_engine = PatternRecognitionEngine(kb)
constraint_engine = ConstraintLearningEngine(kb)
prob_engine = ProbabilityRefinementEngine(kb)

# Create enhanced solver
solver = LearningSolver(
    pattern_engine=pattern_engine,
    constraint_engine=constraint_engine,
    probability_engine=prob_engine,
    use_learning=True
)

# Analyze board
board_state = BoardState(16, 30)
# ... populate board state from vision system ...

# Get enhanced probabilities
analysis = solver.get_detailed_analysis(board_state)

print(f"Learning contribution: {analysis['learning_contribution']:.1%}")
print(f"Patterns found: {len(analysis['patterns_found'])}")
print(f"Recommended move: {analysis['recommended_move']}")
print(f"Confidence: {analysis['confidence']:.1%}")

# Get probabilities
probabilities = analysis['probabilities']
safest_tile = np.unravel_index(np.argmin(probabilities), probabilities.shape)
```

### B.2 Training Data Capture Example

```python
from unified_training_tool import UnifiedTrainingTool
from learning.utils import capture_board_snapshot

# Start training tool
tool = UnifiedTrainingTool()

# Enable learning mode
tool.learning_mode.set(True)

# Workflow:
# 1. User captures screen
# 2. System reads board state
snapshot_pre = capture_board_snapshot(
    board_state=tool.current_board_state,
    snapshot_type="pre_move"
)

# 3. User makes move in actual game
# 4. User captures screen again
snapshot_post = capture_board_snapshot(
    board_state=tool.current_board_state,
    snapshot_type="post_move"
)

# 5. Extract ground truth
ground_truth = compare_snapshots(snapshot_pre, snapshot_post)

# 6. Update knowledge base
kb.update_from_outcome(
    pre_snapshot=snapshot_pre,
    post_snapshot=snapshot_post,
    ground_truth=ground_truth
)
```

---

**Document Version**: 1.0
**Last Updated**: 2025-10-14
**Author**: Backend Architect (Claude Code)
**Status**: Ready for Implementation
