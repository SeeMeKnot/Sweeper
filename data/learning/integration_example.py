"""
learning/integration_example.py

Example demonstrating how to integrate ConstraintLearningEngine with
the existing probability solver for enhanced mine probability calculations.
"""

import logging
import numpy as np
from typing import Dict, Tuple, Set

from learning.knowledge_base import KnowledgeBase
from learning.constraint_engine import (
    ConstraintLearningEngine,
    ConstraintInfo,
    ConstraintOutcome
)
from solver.board_state import BoardState, TileState, TileValue
from solver.probability_solver import ProbabilitySolver


def setup_logging():
    """Configure logging for demonstration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


class EnhancedProbabilitySolver:
    """
    Enhanced probability solver that uses constraint learning.

    This demonstrates how Phase 3 (Constraint Learning) integrates
    with the existing probability solver.
    """

    def __init__(
        self,
        use_learning: bool = True,
        knowledge_base_path: str = "learning_data"
    ):
        """
        Initialize enhanced solver.

        Args:
            use_learning: Whether to use learning-based enhancements
            knowledge_base_path: Path to knowledge base storage
        """
        self.logger = logging.getLogger(__name__)

        # Original probability solver
        self.base_solver = ProbabilitySolver()

        # Learning components
        self.use_learning = use_learning
        if use_learning:
            self.knowledge_base = KnowledgeBase(knowledge_base_path)
            self.knowledge_base.load_from_disk()

            self.constraint_engine = ConstraintLearningEngine(
                knowledge_base=self.knowledge_base,
                learning_rate=0.1
            )

            self.logger.info("Enhanced solver initialized with learning")
        else:
            self.knowledge_base = None
            self.constraint_engine = None
            self.logger.info("Enhanced solver initialized without learning (fallback mode)")

    def calculate_probabilities(
        self,
        board: BoardState,
        use_weighted_scoring: bool = True
    ) -> np.ndarray:
        """
        Calculate mine probabilities with optional learning enhancement.

        Args:
            board: Current board state
            use_weighted_scoring: Whether to apply learned constraint weights

        Returns:
            2D array of mine probabilities (0.0 to 1.0)
        """
        # Step 1: Get base probabilities from original solver
        base_probs = self.base_solver.calculate_probabilities(board)

        if not self.use_learning or not use_weighted_scoring:
            return base_probs

        # Step 2: Extract constraints with learning engine
        constraints = self.constraint_engine.extract_constraints(board)

        if not constraints:
            self.logger.info("No constraints found, returning base probabilities")
            return base_probs

        # Step 3: Identify key constraints using learned weights
        key_constraints = self.constraint_engine.identify_key_constraints(constraints)

        self.logger.info(f"Analyzing {len(constraints)} constraints, {len(key_constraints)} key")

        # Step 4: Apply constraint-based scoring to refine probabilities
        enhanced_probs = self._refine_probabilities_with_constraints(
            board, base_probs, key_constraints
        )

        return enhanced_probs

    def _refine_probabilities_with_constraints(
        self,
        board: BoardState,
        base_probs: np.ndarray,
        constraints: list[ConstraintInfo]
    ) -> np.ndarray:
        """
        Refine probabilities using learned constraint weights.

        Args:
            board: Board state
            base_probs: Base probability array
            constraints: List of constraints (preferably key ones)

        Returns:
            Refined probability array
        """
        enhanced_probs = base_probs.copy()

        # For each covered tile, score possible configurations
        covered_tiles = []
        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] == TileState.COVERED:
                    covered_tiles.append((row, col))

        if not covered_tiles:
            return enhanced_probs

        # Sample configurations and score them
        # (In production, you'd use the full constraint solver)
        for tile_pos in covered_tiles:
            # Get configurations that include this tile as mine
            mine_config: Set[Tuple[int, int]] = {tile_pos}
            mine_score = self.constraint_engine.score_configuration(
                constraints, mine_config
            )

            # Get configurations that don't include this tile
            safe_config: Set[Tuple[int, int]] = set()
            safe_score = self.constraint_engine.score_configuration(
                constraints, safe_config
            )

            # Adjust probability based on configuration scores
            if mine_score + safe_score > 0:
                # Weighted average with base probability
                learned_prob = mine_score / (mine_score + safe_score)

                # Blend with base probability (70% base, 30% learned)
                row, col = tile_pos
                enhanced_probs[row, col] = (
                    0.7 * base_probs[row, col] +
                    0.3 * learned_prob
                )

        return enhanced_probs

    def get_best_move(self, board: BoardState) -> Tuple[int, int, float]:
        """
        Get the safest move based on enhanced probabilities.

        Args:
            board: Current board state

        Returns:
            Tuple of (row, col, probability)
        """
        probs = self.calculate_probabilities(board)

        # Find tile with lowest mine probability
        min_prob = 1.0
        best_pos = None

        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] == TileState.COVERED:
                    if probs[row, col] < min_prob:
                        min_prob = probs[row, col]
                        best_pos = (row, col)

        if best_pos:
            return best_pos[0], best_pos[1], min_prob

        return -1, -1, 1.0

    def learn_from_outcome(
        self,
        board_before: BoardState,
        move_position: Tuple[int, int],
        was_mine: bool
    ) -> None:
        """
        Learn from a move outcome to improve future predictions.

        Args:
            board_before: Board state before move
            move_position: Position that was revealed
            was_mine: Whether the position contained a mine
        """
        if not self.use_learning:
            return

        # Extract constraints from board
        constraints = self.constraint_engine.extract_constraints(board_before)

        if not constraints:
            return

        # Create outcomes for each constraint
        outcomes = []
        for constraint in constraints:
            # Check if this constraint predicted this move
            if move_position in constraint.covered_neighbors:
                # Get predicted probability (would come from solver)
                predicted_prob = 0.5  # Placeholder

                # Determine if prediction was correct
                # For simplicity, assuming prediction was "safe"
                predicted_safe = predicted_prob < 0.5
                was_correct = predicted_safe and not was_mine

                outcome = ConstraintOutcome(
                    constraint_id=constraint.constraint_id,
                    constraint_type=constraint.constraint_type,
                    predicted_positions=[move_position],
                    predicted_probabilities={move_position: predicted_prob},
                    actual_mines={move_position} if was_mine else set(),
                    was_correct=was_correct,
                    confidence=abs(predicted_prob - 0.5) * 2
                )
                outcomes.append(outcome)

        # Learn from outcomes
        if outcomes:
            self.constraint_engine.learn_constraint_weights(outcomes)
            self.logger.info(f"Learned from {len(outcomes)} constraint outcomes")

            # Save updated weights
            self.knowledge_base.save_to_disk()

    def get_statistics(self) -> Dict:
        """Get statistics about learning performance."""
        if not self.use_learning:
            return {"learning_enabled": False}

        constraint_stats = self.constraint_engine.get_statistics()
        kb_summary = self.knowledge_base.get_summary()

        return {
            "learning_enabled": True,
            "constraint_learning": constraint_stats,
            "knowledge_base": kb_summary
        }


def demonstration():
    """
    Demonstrate the enhanced probability solver with constraint learning.
    """
    setup_logging()
    logger = logging.getLogger(__name__)

    print("=" * 70)
    print("ENHANCED PROBABILITY SOLVER DEMONSTRATION")
    print("=" * 70)

    # Create a simple test board
    print("\n1. Creating test board...")
    board = BoardState(5, 5)

    # Set up a simple constraint scenario
    # Center tile has value 2, with 3 covered neighbors
    board.set_tile(2, 2, TileState.UNCOVERED, 2)
    board.set_tile(1, 1, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(1, 2, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(1, 3, TileState.COVERED, TileValue.UNKNOWN)

    # Flag one neighbor
    board.set_tile(2, 1, TileState.FLAGGED, TileValue.MINE)

    # Uncover other tiles
    for row in range(5):
        for col in range(5):
            if board.states[row, col] == TileState.COVERED:
                if row > 2 or col > 3:
                    board.set_tile(row, col, TileState.UNCOVERED, 0)

    print(board.to_string())

    # Test with learning disabled
    print("\n2. Testing with learning DISABLED (baseline)...")
    solver_baseline = EnhancedProbabilitySolver(use_learning=False)
    probs_baseline = solver_baseline.calculate_probabilities(board)

    print("\nBaseline probabilities:")
    for row in range(board.rows):
        for col in range(board.cols):
            if board.states[row, col] == TileState.COVERED:
                print(f"  Tile ({row}, {col}): {probs_baseline[row, col]:.3f}")

    # Test with learning enabled
    print("\n3. Testing with learning ENABLED...")
    solver_enhanced = EnhancedProbabilitySolver(use_learning=True)

    # Simulate some training data
    print("\n4. Training with simulated outcomes...")
    from learning.constraint_engine import ConstraintOutcome

    training_outcomes = []
    for i in range(20):
        # Simulate successful three_tile constraint predictions
        outcome = ConstraintOutcome(
            constraint_id=f"train_{i}",
            constraint_type="three_tile",
            predicted_positions=[(1, 1)],
            predicted_probabilities={(1, 1): 0.33},
            actual_mines=set(),  # Was safe
            was_correct=True,
            confidence=0.8
        )
        training_outcomes.append(outcome)

    solver_enhanced.constraint_engine.learn_constraint_weights(training_outcomes)
    print(f"Trained with {len(training_outcomes)} outcomes")

    # Calculate enhanced probabilities
    probs_enhanced = solver_enhanced.calculate_probabilities(board)

    print("\nEnhanced probabilities:")
    for row in range(board.rows):
        for col in range(board.cols):
            if board.states[row, col] == TileState.COVERED:
                print(f"  Tile ({row}, {col}): {probs_enhanced[row, col]:.3f}")

    # Compare
    print("\n5. Comparison:")
    for row in range(board.rows):
        for col in range(board.cols):
            if board.states[row, col] == TileState.COVERED:
                baseline = probs_baseline[row, col]
                enhanced = probs_enhanced[row, col]
                diff = enhanced - baseline
                print(f"  Tile ({row}, {col}): baseline={baseline:.3f}, "
                      f"enhanced={enhanced:.3f}, diff={diff:+.3f}")

    # Get best move
    print("\n6. Best move selection:")
    row, col, prob = solver_enhanced.get_best_move(board)
    print(f"  Best move: ({row}, {col}) with probability {prob:.3f}")

    # Show statistics
    print("\n7. Learning statistics:")
    stats = solver_enhanced.get_statistics()
    if stats.get("learning_enabled"):
        constraint_stats = stats["constraint_learning"]
        print(f"  Total predictions: {constraint_stats['total_predictions']}")
        print(f"  Overall accuracy: {constraint_stats['overall_accuracy']:.1%}")
        print(f"  Best constraint type: {constraint_stats['best_constraint_type']}")

    print("\n" + "=" * 70)
    print("DEMONSTRATION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    demonstration()
