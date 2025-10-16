"""
Pattern recognition and learning engine for minesweeper boards.

This module implements the core pattern recognition system that learns
and matches minesweeper patterns from board states.
"""

import logging
import hashlib
import numpy as np
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict

# Import from local modules
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from solver.board_state import BoardState, TileState, TileValue


@dataclass
class Pattern:
    """Represents a local minesweeper pattern."""
    tiles: List[Tuple[int, int]]  # Absolute positions on board
    values: List[int]  # Tile values (-2 to 8)
    covered_neighbors: List[Tuple[int, int]]  # Covered tiles we can deduce about
    window_size: int = 3  # Size of pattern window
    center: Optional[Tuple[int, int]] = None  # Center tile for reference


@dataclass
class PatternMatch:
    """Result of matching a known pattern."""
    pattern_id: str
    confidence: float
    tiles: List[Tuple[int, int]]  # Absolute positions
    safe_tiles: List[Tuple[int, int]]  # Deduced safe tiles
    mine_tiles: List[Tuple[int, int]]  # Deduced mine tiles
    pattern_type: str = "learned"  # Type of pattern matched


class PatternRecognitionEngine:
    """
    Recognizes and learns minesweeper patterns.

    This engine extracts local patterns from board states, canonicalizes them
    for rotation/reflection invariance, matches them against known patterns,
    and learns new patterns from outcomes.

    Key Features:
    - Multi-scale pattern extraction (3x3, 5x5, 7x7)
    - Rotation and reflection invariant matching
    - Confidence-based pattern learning
    - Pattern frequency tracking
    - Pattern pruning for performance
    """

    def __init__(self, knowledge_base=None):
        """
        Initialize pattern recognition engine.

        Args:
            knowledge_base: KnowledgeBase instance for pattern storage
        """
        self.logger = logging.getLogger(__name__)
        self.kb = knowledge_base

        # Pattern cache for performance
        self._pattern_cache: Dict[str, List[PatternMatch]] = {}
        self._cache_hits = 0
        self._cache_misses = 0

        # Pattern statistics
        self._pattern_stats: Dict[str, Dict] = defaultdict(lambda: {
            'matches': 0,
            'correct_predictions': 0,
            'incorrect_predictions': 0,
            'last_seen': None
        })

        # Initialize with starter patterns
        self._initialize_starter_patterns()

        self.logger.info("PatternRecognitionEngine initialized")

    def _initialize_starter_patterns(self) -> None:
        """Initialize with well-known minesweeper patterns."""
        if not self.kb:
            return

        from learning.knowledge_base import LearnedPattern

        starter_patterns = [
            # 1-2-1 horizontal pattern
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
            # 1-2-1 vertical pattern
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
            # 1-2-2-1 pattern (safe middle)
            LearnedPattern(
                pattern_id="1221_h",
                canonical_form="[1,2,2,1]_h",
                orientation="horizontal",
                occurrences=0,
                success_rate=0.93,
                safe_tiles_relative=[
                    {"dr": -1, "dc": 1},
                    {"dr": -1, "dc": 2}
                ],
                mine_tiles_relative=[
                    {"dr": -1, "dc": 0},
                    {"dr": -1, "dc": 3}
                ],
                confidence=0.93,
                last_updated=datetime.now().isoformat()
            ),
            # Double 1s corner pattern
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

        for pattern in starter_patterns:
            self.kb.add_pattern(pattern)

        self.logger.info(f"Initialized {len(starter_patterns)} starter patterns")

    def extract_local_patterns(
        self,
        board: BoardState,
        window_sizes: List[int] = [3, 5, 7]
    ) -> List[Pattern]:
        """
        Extract local patterns from board state.

        Args:
            board: Current board state
            window_sizes: List of window sizes to extract (default: 3x3, 5x5, 7x7)

        Returns:
            List of extracted patterns
        """
        patterns = []

        # Extract sliding window patterns for each size
        for window_size in window_sizes:
            patterns.extend(self._extract_window_patterns(board, window_size))

        # Extract line patterns (horizontal and vertical)
        patterns.extend(self._extract_line_patterns(board))

        self.logger.debug(f"Extracted {len(patterns)} patterns from board")
        return patterns

    def _extract_window_patterns(
        self,
        board: BoardState,
        window_size: int
    ) -> List[Pattern]:
        """
        Extract patterns using sliding window.

        Args:
            board: Board state
            window_size: Size of window (3, 5, or 7)

        Returns:
            List of patterns
        """
        patterns = []
        half_window = window_size // 2

        # Slide window over board (focus on frontier tiles with constraints)
        for row in range(board.rows):
            for col in range(board.cols):
                # Only extract patterns centered on numbered tiles
                state, value = board.get_tile(row, col)
                if state != TileState.UNCOVERED or value <= 0:
                    continue

                # Extract window around this tile
                pattern = self._extract_window_at(board, row, col, window_size)
                if pattern and self._is_interesting_pattern(pattern):
                    patterns.append(pattern)

        return patterns

    def _extract_window_at(
        self,
        board: BoardState,
        center_row: int,
        center_col: int,
        window_size: int
    ) -> Optional[Pattern]:
        """
        Extract pattern from window centered at position.

        Args:
            board: Board state
            center_row: Center row
            center_col: Center column
            window_size: Window size

        Returns:
            Pattern or None if invalid
        """
        half_window = window_size // 2
        tiles = []
        values = []
        covered_neighbors = set()

        # Extract tiles in window
        for dr in range(-half_window, half_window + 1):
            for dc in range(-half_window, half_window + 1):
                r, c = center_row + dr, center_col + dc

                if not board.is_valid_position(r, c):
                    continue

                state, value = board.get_tile(r, c)

                if state == TileState.UNCOVERED and value >= 0:
                    tiles.append((r, c))
                    values.append(value)

                    # Find covered neighbors of this tile
                    for nr, nc in board.get_neighbors(r, c):
                        if board.states[nr, nc] == TileState.COVERED:
                            covered_neighbors.add((nr, nc))

        if len(tiles) < 2:  # Need at least 2 numbered tiles
            return None

        return Pattern(
            tiles=tiles,
            values=values,
            covered_neighbors=list(covered_neighbors),
            window_size=window_size,
            center=(center_row, center_col)
        )

    def _extract_line_patterns(self, board: BoardState) -> List[Pattern]:
        """
        Extract linear patterns (horizontal and vertical sequences).

        Args:
            board: Board state

        Returns:
            List of line patterns
        """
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
        """
        Extract pattern along a line.

        Args:
            board: Board state
            start_row: Starting row
            start_col: Starting column
            dr: Row direction (0 or 1)
            dc: Column direction (0 or 1)

        Returns:
            Pattern or None
        """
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
            covered_neighbors=list(covered_neighbors),
            window_size=max(len(tiles), 3)
        )

    def _is_interesting_pattern(self, pattern: Pattern) -> bool:
        """
        Check if pattern is worth considering.

        Args:
            pattern: Pattern to check

        Returns:
            True if pattern is interesting
        """
        # Must have covered neighbors to make deductions about
        if not pattern.covered_neighbors:
            return False

        # Must have some non-zero values
        if all(v == 0 for v in pattern.values):
            return False

        # Pattern should have at least one constraint
        has_constraint = any(v > 0 for v in pattern.values)

        return has_constraint

    def canonicalize_pattern(self, pattern: Pattern) -> str:
        """
        Convert pattern to canonical form (rotation/reflection invariant).

        This creates a normalized representation that is the same for
        patterns that are rotations or reflections of each other.

        Args:
            pattern: Pattern to canonicalize

        Returns:
            Canonical string representation
        """
        if not pattern.tiles:
            return "empty"

        # Get relative positions from anchor (first tile)
        anchor_row, anchor_col = pattern.tiles[0]
        relative_positions = [
            (r - anchor_row, c - anchor_col)
            for r, c in pattern.tiles
        ]

        # Create all rotations and reflections
        transformations = []

        # Original
        transformations.append(list(zip(relative_positions, pattern.values)))

        # 90 degree rotation
        rot90 = [(-c, r) for r, c in relative_positions]
        transformations.append(list(zip(rot90, pattern.values)))

        # 180 degree rotation
        rot180 = [(-r, -c) for r, c in relative_positions]
        transformations.append(list(zip(rot180, pattern.values)))

        # 270 degree rotation
        rot270 = [(c, -r) for r, c in relative_positions]
        transformations.append(list(zip(rot270, pattern.values)))

        # Horizontal flip
        h_flip = [(r, -c) for r, c in relative_positions]
        transformations.append(list(zip(h_flip, pattern.values)))

        # Vertical flip
        v_flip = [(-r, c) for r, c in relative_positions]
        transformations.append(list(zip(v_flip, pattern.values)))

        # Diagonal flips
        d_flip1 = [(c, r) for r, c in relative_positions]
        transformations.append(list(zip(d_flip1, pattern.values)))

        d_flip2 = [(-c, -r) for r, c in relative_positions]
        transformations.append(list(zip(d_flip2, pattern.values)))

        # Find canonical form (lexicographically smallest)
        canonical_forms = []
        for trans in transformations:
            # Sort by position then by value
            sorted_trans = sorted(trans, key=lambda x: (x[0], x[1]))
            form_str = str(sorted_trans)
            canonical_forms.append(form_str)

        canonical = min(canonical_forms)

        # Create a hash for compact representation
        hash_obj = hashlib.md5(canonical.encode())
        return f"pattern_{hash_obj.hexdigest()[:12]}"

    def match_known_patterns(
        self,
        board: BoardState,
        use_cache: bool = True
    ) -> List[PatternMatch]:
        """
        Find known patterns in the board.

        Args:
            board: Current board state
            use_cache: Whether to use pattern cache

        Returns:
            List of pattern matches
        """
        if not self.kb:
            return []

        # Check cache
        board_hash = self._hash_board_state(board)
        if use_cache and board_hash in self._pattern_cache:
            self._cache_hits += 1
            return self._pattern_cache[board_hash]

        self._cache_misses += 1

        matches = []
        known_patterns = self.kb.get_all_patterns()

        if not known_patterns:
            return []

        # Extract patterns from board
        board_patterns = self.extract_local_patterns(board)

        # Match each board pattern against known patterns
        for board_pattern in board_patterns:
            canonical = self.canonicalize_pattern(board_pattern)

            for known_pattern in known_patterns:
                # Check if canonical forms match
                if self._patterns_similar(canonical, known_pattern.canonical_form):
                    match = self._create_pattern_match(
                        board_pattern,
                        known_pattern
                    )
                    if match:
                        matches.append(match)
                        self._pattern_stats[known_pattern.pattern_id]['matches'] += 1
                        self._pattern_stats[known_pattern.pattern_id]['last_seen'] = datetime.now()

        # Cache results
        if use_cache:
            self._pattern_cache[board_hash] = matches

        self.logger.debug(f"Found {len(matches)} pattern matches")
        return matches

    def _patterns_similar(self, canonical1: str, canonical2: str, threshold: float = 0.9) -> bool:
        """
        Check if two canonical patterns are similar.

        Args:
            canonical1: First canonical form
            canonical2: Second canonical form
            threshold: Similarity threshold (0-1)

        Returns:
            True if patterns are similar enough
        """
        # Exact match
        if canonical1 == canonical2:
            return True

        # Could implement fuzzy matching here for future enhancement
        return False

    def _create_pattern_match(
        self,
        board_pattern: Pattern,
        known_pattern
    ) -> Optional[PatternMatch]:
        """
        Create a PatternMatch from board pattern and known pattern.

        Args:
            board_pattern: Pattern extracted from board
            known_pattern: Known pattern from knowledge base

        Returns:
            PatternMatch or None if invalid
        """
        if not board_pattern.tiles:
            return None

        # Use center or first tile as anchor
        anchor_row, anchor_col = board_pattern.center or board_pattern.tiles[0]

        # Convert relative positions to absolute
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
            mine_tiles=mine_tiles,
            pattern_type=known_pattern.orientation
        )

    def learn_new_pattern(
        self,
        pattern: Pattern,
        outcome: Dict[str, List[Tuple[int, int]]],
        min_confidence: float = 0.6
    ) -> None:
        """
        Learn a new pattern from example with outcome.

        Args:
            pattern: The pattern observed
            outcome: Dictionary with "safe" and "mines" keys mapping to tile positions
            min_confidence: Minimum confidence for new patterns
        """
        if not self.kb:
            return

        canonical = self.canonicalize_pattern(pattern)
        pattern_id = f"learned_{canonical}"

        # Check if pattern already exists
        existing = self.kb.get_pattern(pattern_id)

        if existing:
            # Update existing pattern with exponential moving average
            self._update_pattern_from_outcome(existing, outcome)
        else:
            # Create new pattern
            self._create_new_pattern(pattern, pattern_id, canonical, outcome, min_confidence)

    def _update_pattern_from_outcome(self, pattern, outcome: Dict) -> None:
        """Update existing pattern with new outcome."""
        pattern.occurrences += 1

        # Update success rate with exponential moving average
        alpha = 0.1  # Learning rate
        new_success = 1.0 if outcome.get("safe") or outcome.get("mines") else 0.0
        pattern.success_rate = alpha * new_success + (1 - alpha) * pattern.success_rate

        # Update confidence (success rate weighted by sample count)
        sample_weight = min(pattern.occurrences / 50.0, 1.0)  # Cap at 50 samples
        pattern.confidence = pattern.success_rate * sample_weight

        pattern.last_updated = datetime.now().isoformat()
        self.kb.add_pattern(pattern)

        self.logger.debug(f"Updated pattern {pattern.pattern_id}: confidence={pattern.confidence:.2f}")

    def _create_new_pattern(
        self,
        pattern: Pattern,
        pattern_id: str,
        canonical: str,
        outcome: Dict,
        min_confidence: float
    ) -> None:
        """Create a new learned pattern."""
        from learning.knowledge_base import LearnedPattern

        if not pattern.tiles:
            return

        # Use center or first tile as anchor
        anchor_row, anchor_col = pattern.center or pattern.tiles[0]

        # Calculate relative positions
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
            confidence=min_confidence,
            last_updated=datetime.now().isoformat()
        )

        self.kb.add_pattern(new_pattern)
        self.logger.info(f"Learned new pattern: {pattern_id} (confidence={min_confidence:.2f})")

    def get_pattern_confidence(self, pattern_id: str) -> float:
        """
        Get confidence score for a pattern.

        Args:
            pattern_id: Pattern identifier

        Returns:
            Confidence score (0-1)
        """
        if not self.kb:
            return 0.0

        pattern = self.kb.get_pattern(pattern_id)
        return pattern.confidence if pattern else 0.0

    def prune_low_confidence_patterns(
        self,
        min_confidence: float = 0.5,
        min_occurrences: int = 5
    ) -> int:
        """
        Remove low-confidence patterns to improve performance.

        Args:
            min_confidence: Minimum confidence threshold
            min_occurrences: Minimum number of occurrences

        Returns:
            Number of patterns removed
        """
        if not self.kb:
            return 0

        removed = self.kb.prune_low_confidence_patterns(min_confidence)

        # Also remove patterns with too few occurrences
        all_patterns = self.kb.get_all_patterns()
        before_count = len(all_patterns)

        for pattern in all_patterns:
            if pattern.occurrences < min_occurrences:
                # Remove from knowledge base
                if pattern.pattern_id in self.kb.patterns:
                    del self.kb.patterns[pattern.pattern_id]
                    removed += 1

        if removed > 0:
            self.logger.info(f"Pruned {removed} low-quality patterns")

        return removed

    def get_statistics(self) -> Dict:
        """
        Get pattern recognition statistics.

        Returns:
            Dictionary with statistics
        """
        total_patterns = len(self.kb.patterns) if self.kb else 0

        stats = {
            'total_patterns': total_patterns,
            'cache_hits': self._cache_hits,
            'cache_misses': self._cache_misses,
            'cache_hit_rate': (
                self._cache_hits / (self._cache_hits + self._cache_misses)
                if (self._cache_hits + self._cache_misses) > 0 else 0.0
            ),
            'pattern_stats': dict(self._pattern_stats)
        }

        if self.kb:
            kb_stats = self.kb.get_summary()
            stats.update(kb_stats)

        return stats

    def clear_cache(self) -> None:
        """Clear pattern matching cache."""
        self._pattern_cache.clear()
        self.logger.debug("Pattern cache cleared")

    def _hash_board_state(self, board: BoardState) -> str:
        """
        Create hash of board state for caching.

        Args:
            board: Board state

        Returns:
            Hash string
        """
        # Create a string representation of uncovered tiles
        state_str = ""
        for row in range(board.rows):
            for col in range(board.cols):
                state, value = board.get_tile(row, col)
                if state == TileState.UNCOVERED:
                    state_str += f"{row},{col},{value};"

        hash_obj = hashlib.md5(state_str.encode())
        return hash_obj.hexdigest()


# Inline tests
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.DEBUG)

    print("Pattern Recognition Engine - Basic Tests")
    print("=" * 50)

    # Test 1: Pattern extraction
    print("\nTest 1: Pattern Extraction")
    board = BoardState(10, 10)

    # Set up a simple pattern (1-2-1)
    board.set_tile(5, 5, TileState.UNCOVERED, 1)
    board.set_tile(5, 6, TileState.UNCOVERED, 2)
    board.set_tile(5, 7, TileState.UNCOVERED, 1)

    # Add some covered neighbors
    board.set_tile(4, 5, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(4, 6, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(4, 7, TileState.COVERED, TileValue.UNKNOWN)

    engine = PatternRecognitionEngine()
    patterns = engine.extract_local_patterns(board, window_sizes=[3])
    print(f"Extracted {len(patterns)} patterns")

    if patterns:
        pattern = patterns[0]
        print(f"First pattern: {len(pattern.tiles)} tiles, {len(pattern.covered_neighbors)} covered neighbors")
        canonical = engine.canonicalize_pattern(pattern)
        print(f"Canonical form: {canonical}")

    # Test 2: Pattern statistics
    print("\nTest 2: Pattern Statistics")
    stats = engine.get_statistics()
    print(f"Total patterns in KB: {stats['total_patterns']}")
    print(f"Cache hit rate: {stats['cache_hit_rate']:.2%}")

    print("\nAll tests completed successfully!")
