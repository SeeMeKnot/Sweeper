# Minesweeper Learning System - Implementation Guide

**Companion to**: LEARNING_ARCHITECTURE.md
**Purpose**: Concrete implementation details and code templates
**Audience**: Python developers implementing the learning system

---

## Quick Start Implementation Order

### Step 1: Schema and Storage (Day 1-2)
1. Define schema v2.0 JSON structure
2. Implement KnowledgeBase class
3. Add board state serialization
4. Create compatibility layer

### Step 2: Data Capture (Day 3-4)
1. Enhance training tool UI
2. Add board state capture
3. Implement constraint extraction
4. Test capture workflow

### Step 3: Pattern Engine (Day 5-7)
1. Pattern extraction logic
2. Pattern matching algorithm
3. Pattern learning from examples
4. Pattern storage and retrieval

### Step 4: Integration (Day 8-10)
1. Connect to probability solver
2. Add fallback logic
3. Test hybrid system
4. Benchmark performance

---

## Code Templates

### Template 1: KnowledgeBase Implementation

```python
"""
learning/knowledge_base.py

Central storage and retrieval for learned knowledge.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class LearnedPattern:
    """Represents a learned minesweeper pattern."""
    pattern_id: str
    canonical_form: str
    orientation: str
    occurrences: int
    success_rate: float
    safe_tiles_relative: List[Dict[str, int]]
    mine_tiles_relative: List[Dict[str, int]]
    confidence: float
    last_updated: str


@dataclass
class ConstraintWeights:
    """Weights for different constraint types."""
    constraint_type: str
    weight: float
    sample_count: int
    success_rate: float
    last_updated: str


@dataclass
class LearningStatistics:
    """Overall learning system statistics."""
    total_training_sessions: int
    total_board_snapshots: int
    total_patterns_learned: int
    total_moves_analyzed: int
    overall_accuracy: float
    last_training_date: str
    schema_version: str


class KnowledgeBase:
    """
    Centralized storage for all learned knowledge.

    Manages:
    - Learned patterns
    - Constraint weights
    - Probability adjustments
    - Learning statistics
    """

    def __init__(self, storage_dir: str = "learning_data"):
        """
        Initialize knowledge base.

        Args:
            storage_dir: Directory for persistent storage
        """
        self.logger = logging.getLogger(__name__)
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # In-memory storage
        self.patterns: Dict[str, LearnedPattern] = {}
        self.constraint_weights: Dict[str, ConstraintWeights] = {}
        self.probability_adjustments: Dict[str, float] = {}
        self.statistics: Optional[LearningStatistics] = None

        # File paths
        self.patterns_file = self.storage_dir / "patterns.json"
        self.constraints_file = self.storage_dir / "constraints.json"
        self.probabilities_file = self.storage_dir / "probabilities.json"
        self.statistics_file = self.storage_dir / "statistics.json"

        # Create archives directory
        self.archives_dir = self.storage_dir / "archives"
        self.archives_dir.mkdir(exist_ok=True)

    def load_from_disk(self) -> bool:
        """
        Load all knowledge from disk.

        Returns:
            True if successful, False otherwise
        """
        try:
            # Load patterns
            if self.patterns_file.exists():
                with open(self.patterns_file, 'r') as f:
                    patterns_data = json.load(f)
                    self.patterns = {
                        k: LearnedPattern(**v)
                        for k, v in patterns_data.items()
                    }
                self.logger.info(f"Loaded {len(self.patterns)} patterns")

            # Load constraint weights
            if self.constraints_file.exists():
                with open(self.constraints_file, 'r') as f:
                    constraints_data = json.load(f)
                    self.constraint_weights = {
                        k: ConstraintWeights(**v)
                        for k, v in constraints_data.items()
                    }
                self.logger.info(f"Loaded {len(self.constraint_weights)} constraint weights")

            # Load probability adjustments
            if self.probabilities_file.exists():
                with open(self.probabilities_file, 'r') as f:
                    self.probability_adjustments = json.load(f)
                self.logger.info(f"Loaded {len(self.probability_adjustments)} probability adjustments")

            # Load statistics
            if self.statistics_file.exists():
                with open(self.statistics_file, 'r') as f:
                    stats_data = json.load(f)
                    self.statistics = LearningStatistics(**stats_data)
                self.logger.info("Loaded learning statistics")

            return True

        except Exception as e:
            self.logger.error(f"Failed to load knowledge base: {e}", exc_info=True)
            return False

    def save_to_disk(self, create_backup: bool = True) -> bool:
        """
        Save all knowledge to disk.

        Args:
            create_backup: Whether to create timestamped backup

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create backup if requested
            if create_backup:
                self._create_backup()

            # Save patterns
            patterns_data = {
                k: asdict(v) for k, v in self.patterns.items()
            }
            with open(self.patterns_file, 'w') as f:
                json.dump(patterns_data, f, indent=2)

            # Save constraint weights
            constraints_data = {
                k: asdict(v) for k, v in self.constraint_weights.items()
            }
            with open(self.constraints_file, 'w') as f:
                json.dump(constraints_data, f, indent=2)

            # Save probability adjustments
            with open(self.probabilities_file, 'w') as f:
                json.dump(self.probability_adjustments, f, indent=2)

            # Save statistics
            if self.statistics:
                with open(self.statistics_file, 'w') as f:
                    json.dump(asdict(self.statistics), f, indent=2)

            self.logger.info("Knowledge base saved successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to save knowledge base: {e}", exc_info=True)
            return False

    def add_pattern(self, pattern: LearnedPattern) -> None:
        """Add or update a learned pattern."""
        pattern.last_updated = datetime.now().isoformat()
        self.patterns[pattern.pattern_id] = pattern
        self.logger.debug(f"Added pattern: {pattern.pattern_id}")

    def get_pattern(self, pattern_id: str) -> Optional[LearnedPattern]:
        """Get a pattern by ID."""
        return self.patterns.get(pattern_id)

    def get_all_patterns(self) -> List[LearnedPattern]:
        """Get all learned patterns."""
        return list(self.patterns.values())

    def update_constraint_weight(
        self,
        constraint_type: str,
        weight: float,
        success_rate: float,
        sample_count: int
    ) -> None:
        """Update weight for a constraint type."""
        self.constraint_weights[constraint_type] = ConstraintWeights(
            constraint_type=constraint_type,
            weight=weight,
            sample_count=sample_count,
            success_rate=success_rate,
            last_updated=datetime.now().isoformat()
        )
        self.logger.debug(f"Updated constraint weight: {constraint_type} = {weight:.3f}")

    def get_constraint_weight(self, constraint_type: str) -> float:
        """Get weight for a constraint type (default 1.0)."""
        if constraint_type in self.constraint_weights:
            return self.constraint_weights[constraint_type].weight
        return 1.0

    def add_probability_adjustment(self, context: str, adjustment: float) -> None:
        """Add probability adjustment for a context."""
        self.probability_adjustments[context] = adjustment
        self.logger.debug(f"Added probability adjustment: {context} = {adjustment:+.3f}")

    def get_probability_adjustment(self, context: str) -> float:
        """Get probability adjustment for context (default 0.0)."""
        return self.probability_adjustments.get(context, 0.0)

    def update_statistics(self, updates: Dict[str, Any]) -> None:
        """Update learning statistics."""
        if self.statistics is None:
            self.statistics = LearningStatistics(
                total_training_sessions=0,
                total_board_snapshots=0,
                total_patterns_learned=0,
                total_moves_analyzed=0,
                overall_accuracy=0.0,
                last_training_date=datetime.now().isoformat(),
                schema_version="2.0"
            )

        # Update fields
        for key, value in updates.items():
            if hasattr(self.statistics, key):
                setattr(self.statistics, key, value)

        self.statistics.last_training_date = datetime.now().isoformat()

    def get_statistics(self) -> Optional[LearningStatistics]:
        """Get current learning statistics."""
        return self.statistics

    def _create_backup(self) -> None:
        """Create timestamped backup of current knowledge."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Backup each file if it exists
        for file_path in [self.patterns_file, self.constraints_file,
                         self.probabilities_file, self.statistics_file]:
            if file_path.exists():
                backup_path = self.archives_dir / f"{file_path.stem}_{timestamp}.json"
                with open(file_path, 'r') as src:
                    with open(backup_path, 'w') as dst:
                        dst.write(src.read())

        self.logger.info(f"Created backup: {timestamp}")

    def prune_low_confidence_patterns(self, min_confidence: float = 0.5) -> int:
        """
        Remove patterns with low confidence.

        Args:
            min_confidence: Minimum confidence threshold

        Returns:
            Number of patterns removed
        """
        before_count = len(self.patterns)
        self.patterns = {
            k: v for k, v in self.patterns.items()
            if v.confidence >= min_confidence
        }
        removed_count = before_count - len(self.patterns)

        if removed_count > 0:
            self.logger.info(f"Pruned {removed_count} low-confidence patterns")

        return removed_count

    def get_summary(self) -> Dict[str, Any]:
        """Get summary of knowledge base contents."""
        return {
            "patterns_count": len(self.patterns),
            "constraint_weights_count": len(self.constraint_weights),
            "probability_adjustments_count": len(self.probability_adjustments),
            "statistics": asdict(self.statistics) if self.statistics else None,
            "high_confidence_patterns": sum(
                1 for p in self.patterns.values() if p.confidence >= 0.8
            ),
            "avg_pattern_confidence": (
                sum(p.confidence for p in self.patterns.values()) / len(self.patterns)
                if self.patterns else 0.0
            )
        }
```

### Template 2: Pattern Recognition Engine

```python
"""
learning/pattern_engine.py

Pattern recognition and learning for minesweeper boards.
"""

import logging
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
import numpy as np
from solver.board_state import BoardState, TileState


@dataclass
class Pattern:
    """Represents a minesweeper pattern."""
    tiles: List[Tuple[int, int]]  # Absolute positions
    values: List[int]  # Tile values (-2 to 8)
    covered_neighbors: List[Tuple[int, int]]  # Tiles we can deduce about


@dataclass
class PatternMatch:
    """Result of matching a pattern."""
    pattern_id: str
    confidence: float
    tiles: List[Tuple[int, int]]
    safe_tiles: List[Tuple[int, int]]
    mine_tiles: List[Tuple[int, int]]


class PatternRecognitionEngine:
    """
    Recognizes and learns minesweeper patterns.

    Capabilities:
    - Extract local patterns from board state
    - Canonicalize patterns for matching
    - Match known patterns in new boards
    - Learn new patterns from outcomes
    """

    def __init__(self, knowledge_base=None):
        """
        Initialize pattern engine.

        Args:
            knowledge_base: KnowledgeBase instance for storage
        """
        self.logger = logging.getLogger(__name__)
        self.kb = knowledge_base

        # Hardcoded starter patterns (will be learned and refined)
        self._initialize_starter_patterns()

    def _initialize_starter_patterns(self) -> None:
        """Initialize with well-known patterns."""
        from learning.knowledge_base import LearnedPattern
        from datetime import datetime

        starter_patterns = [
            # 1-2-1 horizontal
            LearnedPattern(
                pattern_id="121_h",
                canonical_form="[1,2,1]_h",
                orientation="horizontal",
                occurrences=0,
                success_rate=0.95,
                safe_tiles_relative=[
                    {"dr": -1, "dc": -1},
                    {"dr": -1, "dc": 1}
                ],
                mine_tiles_relative=[{"dr": -1, "dc": 0}],
                confidence=0.95,
                last_updated=datetime.now().isoformat()
            ),
            # 1-2-1 vertical
            LearnedPattern(
                pattern_id="121_v",
                canonical_form="[1,2,1]_v",
                orientation="vertical",
                occurrences=0,
                success_rate=0.95,
                safe_tiles_relative=[
                    {"dr": -1, "dc": -1},
                    {"dr": 1, "dc": -1}
                ],
                mine_tiles_relative=[{"dr": 0, "dc": -1}],
                confidence=0.95,
                last_updated=datetime.now().isoformat()
            ),
            # Double 1s (corner safe)
            LearnedPattern(
                pattern_id="11_corner",
                canonical_form="[1,1]_adjacent",
                orientation="any",
                occurrences=0,
                success_rate=0.90,
                safe_tiles_relative=[
                    {"dr": 0, "dc": 1},
                    {"dr": 1, "dc": 0},
                    {"dr": 1, "dc": 1}
                ],
                mine_tiles_relative=[],
                confidence=0.90,
                last_updated=datetime.now().isoformat()
            )
        ]

        if self.kb:
            for pattern in starter_patterns:
                self.kb.add_pattern(pattern)

    def extract_local_patterns(
        self,
        board: BoardState,
        window_size: int = 3
    ) -> List[Pattern]:
        """
        Extract local patterns from board.

        Args:
            board: Current board state
            window_size: Size of sliding window (3x3 default)

        Returns:
            List of extracted patterns
        """
        patterns = []

        # Slide window over board
        for row in range(board.rows - window_size + 1):
            for col in range(board.cols - window_size + 1):
                pattern = self._extract_window_pattern(board, row, col, window_size)
                if pattern and self._is_interesting_pattern(pattern):
                    patterns.append(pattern)

        # Also extract line patterns (horizontal and vertical)
        patterns.extend(self._extract_line_patterns(board))

        return patterns

    def _extract_window_pattern(
        self,
        board: BoardState,
        start_row: int,
        start_col: int,
        size: int
    ) -> Optional[Pattern]:
        """Extract pattern from a window."""
        tiles = []
        values = []
        covered_neighbors = set()

        # Collect tiles in window
        for dr in range(size):
            for dc in range(size):
                r, c = start_row + dr, start_col + dc
                state, value = board.get_tile(r, c)

                if state == TileState.UNCOVERED and value >= 0:
                    tiles.append((r, c))
                    values.append(value)

                    # Find covered neighbors
                    for nr, nc in board.get_neighbors(r, c):
                        if board.states[nr, nc] == TileState.COVERED:
                            covered_neighbors.add((nr, nc))

        if len(tiles) < 2:  # Need at least 2 numbered tiles
            return None

        return Pattern(
            tiles=tiles,
            values=values,
            covered_neighbors=list(covered_neighbors)
        )

    def _extract_line_patterns(self, board: BoardState) -> List[Pattern]:
        """Extract linear patterns (rows and columns)."""
        patterns = []

        # Horizontal lines
        for row in range(board.rows):
            pattern = self._extract_line(board, row, 0, 0, 1)
            if pattern:
                patterns.append(pattern)

        # Vertical lines
        for col in range(board.cols):
            pattern = self._extract_line(board, 0, col, 1, 0)
            if pattern:
                patterns.append(pattern)

        return patterns

    def _extract_line(
        self,
        board: BoardState,
        start_row: int,
        start_col: int,
        dr: int,
        dc: int
    ) -> Optional[Pattern]:
        """Extract pattern from a line (horizontal or vertical)."""
        tiles = []
        values = []
        covered_neighbors = set()

        r, c = start_row, start_col
        while board.is_valid_position(r, c):
            state, value = board.get_tile(r, c)

            if state == TileState.UNCOVERED and value >= 0:
                tiles.append((r, c))
                values.append(value)

                # Find covered neighbors
                for nr, nc in board.get_neighbors(r, c):
                    if board.states[nr, nc] == TileState.COVERED:
                        covered_neighbors.add((nr, nc))

            r += dr
            c += dc

        if len(tiles) < 2:
            return None

        return Pattern(
            tiles=tiles,
            values=values,
            covered_neighbors=list(covered_neighbors)
        )

    def _is_interesting_pattern(self, pattern: Pattern) -> bool:
        """Check if pattern is worth considering."""
        # Must have some covered neighbors to deduce about
        if not pattern.covered_neighbors:
            return False

        # Must have some non-zero values
        if all(v == 0 for v in pattern.values):
            return False

        return True

    def canonicalize_pattern(self, pattern: Pattern) -> str:
        """
        Convert pattern to canonical form for matching.

        Canonical form is rotation/reflection-invariant.

        Args:
            pattern: Pattern to canonicalize

        Returns:
            Canonical string representation
        """
        # Sort tiles by position to get consistent ordering
        sorted_indices = sorted(range(len(pattern.tiles)),
                              key=lambda i: pattern.tiles[i])
        sorted_values = [pattern.values[i] for i in sorted_indices]

        # Create canonical string
        return f"[{','.join(map(str, sorted_values))}]"

    def match_known_patterns(self, board: BoardState) -> List[PatternMatch]:
        """
        Find known patterns in the board.

        Args:
            board: Current board state

        Returns:
            List of pattern matches
        """
        if not self.kb:
            return []

        matches = []
        patterns = self.kb.get_all_patterns()

        # Extract patterns from board
        board_patterns = self.extract_local_patterns(board)

        # Match each board pattern against known patterns
        for board_pattern in board_patterns:
            canonical = self.canonicalize_pattern(board_pattern)

            for known_pattern in patterns:
                if self._patterns_match(canonical, known_pattern.canonical_form):
                    match = self._create_pattern_match(
                        board_pattern,
                        known_pattern
                    )
                    if match:
                        matches.append(match)

        return matches

    def _patterns_match(self, canonical1: str, canonical2: str) -> bool:
        """Check if two canonical forms match."""
        return canonical1 == canonical2

    def _create_pattern_match(
        self,
        board_pattern: Pattern,
        known_pattern
    ) -> Optional[PatternMatch]:
        """Create a PatternMatch from board pattern and known pattern."""
        # Convert relative positions to absolute
        if not board_pattern.tiles:
            return None

        anchor_row, anchor_col = board_pattern.tiles[0]

        safe_tiles = [
            (anchor_row + rel["dr"], anchor_col + rel["dc"])
            for rel in known_pattern.safe_tiles_relative
        ]

        mine_tiles = [
            (anchor_row + rel["dr"], anchor_col + rel["dc"])
            for rel in known_pattern.mine_tiles_relative
        ]

        return PatternMatch(
            pattern_id=known_pattern.pattern_id,
            confidence=known_pattern.confidence,
            tiles=board_pattern.tiles,
            safe_tiles=safe_tiles,
            mine_tiles=mine_tiles
        )

    def learn_new_pattern(
        self,
        pattern: Pattern,
        outcome: Dict[str, List[Tuple[int, int]]]
    ) -> None:
        """
        Learn a new pattern from example.

        Args:
            pattern: The pattern observed
            outcome: Dictionary with "safe" and "mines" keys
        """
        if not self.kb:
            return

        canonical = self.canonicalize_pattern(pattern)
        pattern_id = f"learned_{abs(hash(canonical))}"

        # Check if pattern already exists
        existing = self.kb.get_pattern(pattern_id)

        if existing:
            # Update existing pattern
            existing.occurrences += 1
            # Update success rate (exponential moving average)
            alpha = 0.1
            new_success = 1.0 if outcome else 0.0
            existing.success_rate = (
                alpha * new_success + (1 - alpha) * existing.success_rate
            )
            existing.confidence = existing.success_rate
            self.kb.add_pattern(existing)
        else:
            # Create new pattern
            from learning.knowledge_base import LearnedPattern
            from datetime import datetime

            # Calculate relative positions
            if not pattern.tiles:
                return

            anchor_row, anchor_col = pattern.tiles[0]

            safe_tiles_rel = [
                {"dr": r - anchor_row, "dc": c - anchor_col}
                for r, c in outcome.get("safe", [])
            ]

            mine_tiles_rel = [
                {"dr": r - anchor_row, "dc": c - anchor_col}
                for r, c in outcome.get("mines", [])
            ]

            new_pattern = LearnedPattern(
                pattern_id=pattern_id,
                canonical_form=canonical,
                orientation="learned",
                occurrences=1,
                success_rate=1.0,
                safe_tiles_relative=safe_tiles_rel,
                mine_tiles_relative=mine_tiles_rel,
                confidence=0.6,  # Start with medium confidence
                last_updated=datetime.now().isoformat()
            )

            self.kb.add_pattern(new_pattern)
            self.logger.info(f"Learned new pattern: {pattern_id}")

    def get_pattern_confidence(self, pattern_id: str) -> float:
        """Get confidence score for a pattern."""
        if not self.kb:
            return 0.0

        pattern = self.kb.get_pattern(pattern_id)
        return pattern.confidence if pattern else 0.0
```

---

## Implementation Priorities

### Critical Path (Must Have - Week 1-2)
1. KnowledgeBase class
2. Board state serialization
3. Schema v2.0 support
4. Basic pattern recognition
5. Training tool enhancement

### High Priority (Should Have - Week 3-4)
1. Full pattern learning
2. Constraint weight learning
3. Integration with probability solver
4. Fallback mechanisms

### Medium Priority (Could Have - Week 5-6)
1. Probability refinement
2. Bayesian inference
3. Advanced pattern matching
4. Performance optimization

### Low Priority (Nice to Have - Week 7+)
1. Pattern sharing
2. Advanced visualizations
3. Community features
4. Deep learning integration

---

## Testing Checklist

### Unit Tests
- [ ] KnowledgeBase save/load
- [ ] Pattern extraction
- [ ] Pattern canonicalization
- [ ] Pattern matching
- [ ] Constraint extraction
- [ ] Weight learning
- [ ] Probability refinement

### Integration Tests
- [ ] End-to-end learning workflow
- [ ] Hybrid solver (learned + hardcoded)
- [ ] Fallback to hardcoded
- [ ] Schema migration

### Performance Tests
- [ ] Pattern matching <10ms
- [ ] Probability calculation <50ms
- [ ] Memory usage <20MB
- [ ] No regression in base performance

### Accuracy Tests
- [ ] Baseline accuracy established
- [ ] Learning improves accuracy
- [ ] Confidence scores calibrated
- [ ] No catastrophic failures

---

## Common Pitfalls and Solutions

### Pitfall 1: Overfitting to Training Data
**Problem**: Learned patterns don't generalize
**Solution**:
- Require minimum sample size (10+)
- Use validation set
- Prune low-occurrence patterns
- Start with low confidence, increase gradually

### Pitfall 2: Performance Degradation
**Problem**: Learning slows down real-time analysis
**Solution**:
- Cache pattern matches
- Use spatial indexing
- Lazy load knowledge base
- Set strict time limits

### Pitfall 3: Incorrect Ground Truth
**Problem**: Training on wrong data
**Solution**:
- User validation required
- Confidence thresholds
- Outlier detection
- Allow manual corrections

### Pitfall 4: Schema Incompatibility
**Problem**: Old and new data formats conflict
**Solution**:
- Version detection
- Automatic migration
- Backward compatibility layer
- Clear deprecation path

---

## Next Steps for Implementation

1. **Review Architecture**: Read LEARNING_ARCHITECTURE.md thoroughly
2. **Set Up Environment**: Create learning/ directory structure
3. **Implement Phase 1**: Start with KnowledgeBase class
4. **Test Incrementally**: Write tests as you go
5. **Integrate Gradually**: Connect one module at a time
6. **Monitor Performance**: Benchmark after each phase
7. **Document Everything**: Keep API docs updated

---

**Ready to start? Begin with Template 1 (KnowledgeBase) and work through Phase 1 checklist.**
