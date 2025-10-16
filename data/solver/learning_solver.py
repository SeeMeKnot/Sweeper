"""
Learning-Enhanced Probability Solver for Minesweeper.

Integrates pattern recognition, constraint learning, and Bayesian refinement
with the existing probability solver for improved decision-making.

This solver is a drop-in replacement for ProbabilitySolver with additional
learning capabilities that can be toggled on/off.
"""

import numpy as np
import logging
from typing import List, Dict, Tuple, Set, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from solver.probability_solver import ProbabilitySolver, Constraint
from solver.board_state import BoardState, TileState
from learning.pattern_engine import PatternRecognitionEngine, PatternMatch
from learning.constraint_engine import ConstraintLearningEngine, ConstraintInfo, ConstraintOutcome
from learning.knowledge_base import KnowledgeBase


@dataclass
class DecisionInfo:
    """Information about a solver decision."""
    position: Tuple[int, int]
    probability: float
    confidence: float
    decision_source: str  # "pattern", "constraint", "baseline", "refined"
    pattern_id: Optional[str] = None
    reasoning: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class SolveMetrics:
    """Metrics for a single solve operation."""
    total_tiles: int
    safe_tiles: int
    mine_tiles: int
    pattern_matches: int
    high_confidence_decisions: int
    learning_enabled: bool
    solve_time_ms: float
    decision_breakdown: Dict[str, int] = field(default_factory=dict)


class LearningSolver:
    """
    Learning-enhanced probability solver with hybrid decision-making.

    Combines:
    1. Pattern recognition for quick wins
    2. Constraint-weighted CSP solving
    3. Bayesian probability refinement
    4. Outcome feedback learning

    Features:
    - Drop-in replacement for ProbabilitySolver
    - Graceful degradation if learning unavailable
    - Comprehensive decision logging
    - Performance metrics tracking
    - Configurable learning parameters
    """

    def __init__(
        self,
        enable_learning: bool = True,
        knowledge_base_path: str = "learning_data",
        pattern_confidence_threshold: float = 0.85,
        learning_rate: float = 0.1,
        auto_save: bool = True
    ):
        """
        Initialize learning-enhanced solver.

        Args:
            enable_learning: Enable learning components (default True)
            knowledge_base_path: Path to knowledge base storage
            pattern_confidence_threshold: Minimum confidence to use learned patterns
            learning_rate: Learning rate for constraint weight updates
            auto_save: Automatically save knowledge base after updates
        """
        self.logger = logging.getLogger(__name__)
        self.enable_learning = enable_learning
        self.pattern_confidence_threshold = pattern_confidence_threshold
        self.auto_save = auto_save

        # Core probability solver (always available)
        self.base_solver = ProbabilitySolver()

        # Learning components (optional)
        self.knowledge_base: Optional[KnowledgeBase] = None
        self.pattern_engine: Optional[PatternRecognitionEngine] = None
        self.constraint_engine: Optional[ConstraintLearningEngine] = None

        # Decision tracking
        self.decision_history: List[DecisionInfo] = []
        self.solve_metrics: List[SolveMetrics] = []

        # Performance statistics
        self.stats = {
            'total_solves': 0,
            'pattern_successes': 0,
            'constraint_successes': 0,
            'baseline_fallbacks': 0,
            'learning_improvements': 0
        }

        # Initialize learning components if enabled
        if enable_learning:
            self._initialize_learning_components(knowledge_base_path, learning_rate)
        else:
            self.logger.info("Learning disabled - using baseline solver only")

    def _initialize_learning_components(
        self,
        knowledge_base_path: str,
        learning_rate: float
    ) -> None:
        """Initialize learning engines and knowledge base."""
        try:
            # Initialize knowledge base
            self.knowledge_base = KnowledgeBase(knowledge_base_path)
            load_success = self.knowledge_base.load_from_disk()

            if load_success:
                self.logger.info("Knowledge base loaded successfully")
            else:
                self.logger.warning("Knowledge base not found - starting fresh")

            # Initialize pattern recognition engine
            self.pattern_engine = PatternRecognitionEngine(self.knowledge_base)

            # Initialize constraint learning engine
            self.constraint_engine = ConstraintLearningEngine(
                self.knowledge_base,
                learning_rate=learning_rate
            )

            self.logger.info("Learning components initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize learning components: {e}", exc_info=True)
            self.logger.warning("Falling back to baseline solver")
            self.enable_learning = False
            self.knowledge_base = None
            self.pattern_engine = None
            self.constraint_engine = None

    def calculate_probabilities(self, board: BoardState) -> np.ndarray:
        """
        Calculate mine probabilities with learning enhancements.

        This is the main API method - drop-in replacement for ProbabilitySolver.

        Args:
            board: Current board state

        Returns:
            2D array of probabilities (0.0 to 1.0), -1 for uncovered tiles
        """
        import time
        start_time = time.time()

        self.stats['total_solves'] += 1

        # Initialize probabilities array
        probabilities = np.full((board.rows, board.cols), -1.0, dtype=float)

        decision_breakdown = {
            'pattern': 0,
            'constraint': 0,
            'baseline': 0,
            'refined': 0
        }

        try:
            # Phase 1: Pattern-based quick wins (if learning enabled)
            if self.enable_learning and self.pattern_engine:
                pattern_decisions = self._apply_pattern_recognition(board, probabilities)
                decision_breakdown['pattern'] = pattern_decisions
                self.logger.debug(f"Pattern recognition: {pattern_decisions} decisions")

            # Phase 2: Baseline constraint solving with weighted configurations
            baseline_decisions = self._apply_baseline_solving(board, probabilities)
            decision_breakdown['baseline'] = baseline_decisions

            # Phase 3: Constraint-weighted refinement (if learning enabled)
            if self.enable_learning and self.constraint_engine:
                constraint_decisions = self._apply_constraint_weighting(
                    board, probabilities
                )
                decision_breakdown['constraint'] = constraint_decisions
                self.logger.debug(f"Constraint weighting: {constraint_decisions} adjustments")

            # Phase 4: Bayesian probability refinement (if learning enabled)
            if self.enable_learning and self.knowledge_base:
                refined_decisions = self._apply_bayesian_refinement(board, probabilities)
                decision_breakdown['refined'] = refined_decisions
                self.logger.debug(f"Bayesian refinement: {refined_decisions} adjustments")

            # Record metrics
            solve_time = (time.time() - start_time) * 1000  # Convert to ms
            metrics = self._calculate_solve_metrics(
                board, probabilities, decision_breakdown, solve_time
            )
            self.solve_metrics.append(metrics)

        except Exception as e:
            self.logger.error(f"Error in learning solver: {e}", exc_info=True)
            # Fallback to baseline solver
            self.logger.warning("Falling back to baseline solver")
            probabilities = self.base_solver.calculate_probabilities(board)
            self.stats['baseline_fallbacks'] += 1

        return probabilities

    def _apply_pattern_recognition(
        self,
        board: BoardState,
        probabilities: np.ndarray
    ) -> int:
        """
        Apply learned patterns for quick high-confidence decisions.

        Args:
            board: Current board state
            probabilities: Probability array to update

        Returns:
            Number of decisions made
        """
        if not self.pattern_engine:
            return 0

        decisions_made = 0

        try:
            # Match known patterns
            matches = self.pattern_engine.match_known_patterns(board)

            # Apply high-confidence pattern matches
            for match in matches:
                if match.confidence < self.pattern_confidence_threshold:
                    continue

                # Mark safe tiles
                for row, col in match.safe_tiles:
                    if board.is_valid_position(row, col):
                        if board.states[row, col] == TileState.COVERED:
                            probabilities[row, col] = 0.0
                            decisions_made += 1

                            # Record decision
                            self._record_decision(
                                position=(row, col),
                                probability=0.0,
                                confidence=match.confidence,
                                source="pattern",
                                pattern_id=match.pattern_id,
                                reasoning=f"High-confidence pattern match: {match.pattern_type}"
                            )

                # Mark mine tiles
                for row, col in match.mine_tiles:
                    if board.is_valid_position(row, col):
                        if board.states[row, col] == TileState.COVERED:
                            probabilities[row, col] = 1.0
                            decisions_made += 1

                            # Record decision
                            self._record_decision(
                                position=(row, col),
                                probability=1.0,
                                confidence=match.confidence,
                                source="pattern",
                                pattern_id=match.pattern_id,
                                reasoning=f"High-confidence mine pattern: {match.pattern_type}"
                            )

            if decisions_made > 0:
                self.stats['pattern_successes'] += 1

        except Exception as e:
            self.logger.error(f"Pattern recognition error: {e}", exc_info=True)

        return decisions_made

    def _apply_baseline_solving(
        self,
        board: BoardState,
        probabilities: np.ndarray
    ) -> int:
        """
        Apply baseline constraint satisfaction solving.

        Args:
            board: Current board state
            probabilities: Probability array to update

        Returns:
            Number of decisions made
        """
        # Get baseline probabilities
        baseline_probs = self.base_solver.calculate_probabilities(board)

        # Update probabilities for tiles not already decided by patterns
        decisions_made = 0
        for row in range(board.rows):
            for col in range(board.cols):
                if probabilities[row, col] < 0 and baseline_probs[row, col] >= 0:
                    probabilities[row, col] = baseline_probs[row, col]
                    decisions_made += 1

                    # Record decision for certain cases
                    if baseline_probs[row, col] == 0.0 or baseline_probs[row, col] == 1.0:
                        self._record_decision(
                            position=(row, col),
                            probability=baseline_probs[row, col],
                            confidence=1.0,
                            source="baseline",
                            reasoning="Trivial constraint satisfaction"
                        )

        return decisions_made

    def _apply_constraint_weighting(
        self,
        board: BoardState,
        probabilities: np.ndarray
    ) -> int:
        """
        Apply learned constraint weights to refine probabilities.

        Args:
            board: Current board state
            probabilities: Probability array to update

        Returns:
            Number of adjustments made
        """
        if not self.constraint_engine:
            return 0

        adjustments_made = 0

        try:
            # Extract constraints
            constraints = self.constraint_engine.extract_constraints(board)

            if not constraints:
                return 0

            # Identify key constraints
            key_constraints = self.constraint_engine.identify_key_constraints(constraints)

            # For each covered tile, adjust probability based on constraint weights
            for row in range(board.rows):
                for col in range(board.cols):
                    if board.states[row, col] != TileState.COVERED:
                        continue

                    current_prob = probabilities[row, col]
                    if current_prob < 0 or current_prob == 0.0 or current_prob == 1.0:
                        continue  # Skip undecided or certain tiles

                    # Find constraints affecting this tile
                    affecting_constraints = [
                        c for c in key_constraints
                        if (row, col) in c.covered_neighbors
                    ]

                    if not affecting_constraints:
                        continue

                    # Calculate weighted adjustment
                    total_weight = 0.0
                    weighted_prob = 0.0

                    for constraint in affecting_constraints:
                        weight = self.constraint_engine.get_constraint_weight(
                            constraint.constraint_type
                        )
                        reliability = self.constraint_engine.get_constraint_reliability(
                            constraint.constraint_type
                        )

                        combined_weight = weight * reliability
                        total_weight += combined_weight
                        weighted_prob += current_prob * combined_weight

                    if total_weight > 0:
                        adjusted_prob = weighted_prob / total_weight

                        # Only apply if adjustment is significant (>5%)
                        if abs(adjusted_prob - current_prob) > 0.05:
                            probabilities[row, col] = adjusted_prob
                            adjustments_made += 1

            if adjustments_made > 0:
                self.stats['constraint_successes'] += 1

        except Exception as e:
            self.logger.error(f"Constraint weighting error: {e}", exc_info=True)

        return adjustments_made

    def _apply_bayesian_refinement(
        self,
        board: BoardState,
        probabilities: np.ndarray
    ) -> int:
        """
        Apply Bayesian probability refinement based on historical data.

        Args:
            board: Current board state
            probabilities: Probability array to update

        Returns:
            Number of refinements made
        """
        if not self.knowledge_base:
            return 0

        refinements_made = 0

        try:
            # Apply context-based adjustments from knowledge base
            # This is a simplified version - full Bayesian engine would be more sophisticated

            for row in range(board.rows):
                for col in range(board.cols):
                    if board.states[row, col] != TileState.COVERED:
                        continue

                    current_prob = probabilities[row, col]
                    if current_prob < 0 or current_prob == 0.0 or current_prob == 1.0:
                        continue

                    # Get context-based adjustment
                    # Context could be: edge position, corner, center, etc.
                    context = self._get_tile_context(board, row, col)
                    adjustment = self.knowledge_base.get_probability_adjustment(context)

                    if abs(adjustment) > 0.01:  # Apply meaningful adjustments
                        adjusted_prob = np.clip(current_prob + adjustment, 0.0, 1.0)
                        probabilities[row, col] = adjusted_prob
                        refinements_made += 1

        except Exception as e:
            self.logger.error(f"Bayesian refinement error: {e}", exc_info=True)

        return refinements_made

    def _get_tile_context(self, board: BoardState, row: int, col: int) -> str:
        """
        Get context identifier for a tile.

        Args:
            board: Board state
            row: Tile row
            col: Tile column

        Returns:
            Context string
        """
        # Determine tile position context
        neighbors = board.get_neighbors(row, col)
        neighbor_count = len(neighbors)

        if neighbor_count == 3:
            return "corner"
        elif neighbor_count < 8:
            return "edge"
        else:
            return "center"

    def learn_from_outcome(
        self,
        board: BoardState,
        move_position: Tuple[int, int],
        was_safe: bool,
        revealed_value: Optional[int] = None
    ) -> None:
        """
        Learn from move outcome and update knowledge base.

        Args:
            board: Board state before move
            move_position: Position that was clicked
            was_safe: Whether the move was safe
            revealed_value: Value revealed (if safe)
        """
        if not self.enable_learning:
            return

        try:
            # Extract patterns from board
            if self.pattern_engine:
                patterns = self.pattern_engine.extract_local_patterns(board)

                # Find patterns near the move
                row, col = move_position
                nearby_patterns = [
                    p for p in patterns
                    if any(abs(r - row) <= 2 and abs(c - col) <= 2 for r, c in p.tiles)
                ]

                # Learn from outcome
                outcome = {
                    "safe": [move_position] if was_safe else [],
                    "mines": [] if was_safe else [move_position]
                }

                for pattern in nearby_patterns:
                    self.pattern_engine.learn_new_pattern(pattern, outcome)

            # Learn constraint effectiveness
            if self.constraint_engine:
                constraints = self.constraint_engine.extract_constraints(board)

                # Find constraints near the move
                nearby_constraints = [
                    c for c in constraints
                    if move_position in c.covered_neighbors
                ]

                # Create constraint outcomes
                for constraint in nearby_constraints:
                    outcome = ConstraintOutcome(
                        constraint_id=constraint.constraint_id,
                        constraint_type=constraint.constraint_type,
                        predicted_positions=[move_position],
                        predicted_probabilities={move_position: 0.5},  # Simplified
                        actual_mines=set() if was_safe else {move_position},
                        was_correct=was_safe,
                        confidence=0.8
                    )

                    self.constraint_engine.learn_constraint_weights([outcome])

            # Auto-save if enabled
            if self.auto_save and self.knowledge_base:
                self.knowledge_base.save_to_disk(create_backup=False)

            self.stats['learning_improvements'] += 1

        except Exception as e:
            self.logger.error(f"Failed to learn from outcome: {e}", exc_info=True)

    def _record_decision(
        self,
        position: Tuple[int, int],
        probability: float,
        confidence: float,
        source: str,
        pattern_id: Optional[str] = None,
        reasoning: str = ""
    ) -> None:
        """Record a decision for transparency and analysis."""
        decision = DecisionInfo(
            position=position,
            probability=probability,
            confidence=confidence,
            decision_source=source,
            pattern_id=pattern_id,
            reasoning=reasoning
        )
        self.decision_history.append(decision)

    def _calculate_solve_metrics(
        self,
        board: BoardState,
        probabilities: np.ndarray,
        decision_breakdown: Dict[str, int],
        solve_time_ms: float
    ) -> SolveMetrics:
        """Calculate metrics for a solve operation."""
        total_tiles = board.rows * board.cols
        safe_tiles = np.sum(probabilities == 0.0)
        mine_tiles = np.sum(probabilities == 1.0)

        pattern_matches = decision_breakdown.get('pattern', 0)
        high_confidence = sum(
            1 for d in self.decision_history
            if d.confidence >= self.pattern_confidence_threshold
        )

        return SolveMetrics(
            total_tiles=total_tiles,
            safe_tiles=safe_tiles,
            mine_tiles=mine_tiles,
            pattern_matches=pattern_matches,
            high_confidence_decisions=high_confidence,
            learning_enabled=self.enable_learning,
            solve_time_ms=solve_time_ms,
            decision_breakdown=decision_breakdown
        )

    def get_decision_log(self, last_n: int = 10) -> List[DecisionInfo]:
        """
        Get recent decision log for transparency.

        Args:
            last_n: Number of recent decisions to return

        Returns:
            List of recent decisions
        """
        return self.decision_history[-last_n:]

    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive performance metrics.

        Returns:
            Dictionary with performance statistics
        """
        metrics = {
            'statistics': self.stats.copy(),
            'recent_solves': len(self.solve_metrics),
            'decisions_logged': len(self.decision_history),
            'learning_enabled': self.enable_learning
        }

        if self.solve_metrics:
            recent_metrics = self.solve_metrics[-10:]
            metrics['avg_solve_time_ms'] = np.mean([m.solve_time_ms for m in recent_metrics])
            metrics['avg_pattern_matches'] = np.mean([m.pattern_matches for m in recent_metrics])

        # Add learning component stats
        if self.pattern_engine:
            metrics['pattern_engine'] = self.pattern_engine.get_statistics()

        if self.constraint_engine:
            metrics['constraint_engine'] = self.constraint_engine.get_statistics()

        if self.knowledge_base:
            metrics['knowledge_base'] = self.knowledge_base.get_summary()

        return metrics

    def save_knowledge_base(self) -> bool:
        """
        Manually save knowledge base to disk.

        Returns:
            True if successful
        """
        if self.knowledge_base:
            return self.knowledge_base.save_to_disk()
        return False

    def reset_statistics(self) -> None:
        """Reset performance statistics."""
        self.stats = {
            'total_solves': 0,
            'pattern_successes': 0,
            'constraint_successes': 0,
            'baseline_fallbacks': 0,
            'learning_improvements': 0
        }
        self.decision_history.clear()
        self.solve_metrics.clear()
        self.logger.info("Statistics reset")


# Inline demonstration and tests
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("=" * 70)
    print("Learning-Enhanced Solver - Demonstration")
    print("=" * 70)

    # Test 1: Basic initialization
    print("\nTest 1: Solver Initialization")
    print("-" * 70)

    solver_with_learning = LearningSolver(enable_learning=True)
    print(f"Learning solver initialized: {solver_with_learning.enable_learning}")

    solver_without_learning = LearningSolver(enable_learning=False)
    print(f"Baseline solver initialized: {not solver_without_learning.enable_learning}")

    # Test 2: Solve a simple board
    print("\nTest 2: Basic Solving")
    print("-" * 70)

    board = BoardState(10, 10)

    # Set up a simple pattern (1-2-1)
    board.set_tile(5, 5, TileState.UNCOVERED, 1)
    board.set_tile(5, 6, TileState.UNCOVERED, 2)
    board.set_tile(5, 7, TileState.UNCOVERED, 1)

    # Add covered neighbors
    for col in range(4, 8):
        board.set_tile(4, col, TileState.COVERED, -1)
        board.set_tile(6, col, TileState.COVERED, -1)

    print("Board set up with 1-2-1 pattern")

    # Solve with learning
    probabilities = solver_with_learning.calculate_probabilities(board)
    safe_count = np.sum(probabilities == 0.0)
    mine_count = np.sum(probabilities == 1.0)

    print(f"Probabilities calculated: {safe_count} safe, {mine_count} mines")

    # Test 3: Decision logging
    print("\nTest 3: Decision Logging")
    print("-" * 70)

    decisions = solver_with_learning.get_decision_log(last_n=5)
    print(f"Recent decisions logged: {len(decisions)}")

    for i, decision in enumerate(decisions, 1):
        print(f"  {i}. {decision.decision_source}: {decision.position} "
              f"(prob={decision.probability:.2f}, conf={decision.confidence:.2f})")

    # Test 4: Performance metrics
    print("\nTest 4: Performance Metrics")
    print("-" * 70)

    metrics = solver_with_learning.get_performance_metrics()
    print(f"Total solves: {metrics['statistics']['total_solves']}")
    print(f"Pattern successes: {metrics['statistics']['pattern_successes']}")
    print(f"Learning enabled: {metrics['learning_enabled']}")

    if 'avg_solve_time_ms' in metrics:
        print(f"Average solve time: {metrics['avg_solve_time_ms']:.2f} ms")

    # Test 5: Learning from outcome
    print("\nTest 5: Learning from Outcome")
    print("-" * 70)

    solver_with_learning.learn_from_outcome(
        board=board,
        move_position=(4, 5),
        was_safe=True,
        revealed_value=0
    )
    print("Learned from safe move at (4, 5)")

    improvements = solver_with_learning.stats['learning_improvements']
    print(f"Total learning improvements: {improvements}")

    print("\n" + "=" * 70)
    print("Demonstration completed successfully!")
    print("=" * 70)
