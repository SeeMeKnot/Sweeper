"""
Integration Example: Bayesian Probability Engine with CSP Solver

This example demonstrates how to integrate the BayesianProbabilityEngine
with the existing ProbabilitySolver to refine probability estimates.

Workflow:
1. CSP solver generates raw probabilities from constraints
2. Bayesian engine refines probabilities using learned priors
3. System learns from revealed tiles to improve future predictions
4. Confidence scores guide decision-making

Key Benefits:
- Improved accuracy over pure CSP
- Learns from experience
- Provides confidence intervals
- Adapts to different board patterns
"""

import sys
import os
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import logging
from typing import Tuple, List

# Import components
from solver.board_state import BoardState, TileState, TileValue
from solver.probability_solver import ProbabilitySolver
from learning.knowledge_base import KnowledgeBase
from learning.pattern_engine import PatternRecognitionEngine
from learning.probability_engine import BayesianProbabilityEngine


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BayesianMineSweeper:
    """
    Enhanced minesweeper solver using Bayesian probability refinement.

    Combines constraint satisfaction with statistical learning for
    improved probability estimates and confidence scoring.
    """

    def __init__(self, storage_dir: str = "learning_data"):
        """
        Initialize Bayesian minesweeper solver.

        Args:
            storage_dir: Directory for persistent learning data
        """
        self.logger = logging.getLogger(self.__class__.__name__)

        # Initialize components
        self.kb = KnowledgeBase(storage_dir)
        self.pattern_engine = PatternRecognitionEngine(self.kb)
        self.csp_solver = ProbabilitySolver()
        self.bayesian_engine = BayesianProbabilityEngine(
            knowledge_base=self.kb,
            pattern_engine=self.pattern_engine,
            storage_dir=storage_dir
        )

        # Load learned data
        self.kb.load_from_disk()
        self.bayesian_engine.load_from_disk()

        self.logger.info("BayesianMineSweeper initialized")

    def analyze_board(
        self,
        board: BoardState
    ) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Analyze board and return refined probabilities with confidence.

        Args:
            board: Current board state

        Returns:
            Tuple of (probabilities, confidence_scores, high_confidence_moves)
        """
        self.logger.info("Analyzing board...")

        # Step 1: Get raw probabilities from CSP solver
        self.logger.info("Computing CSP probabilities...")
        raw_probs = self.csp_solver.calculate_probabilities(board)

        # Step 2: Refine with Bayesian engine
        self.logger.info("Refining with Bayesian inference...")
        refined_probs, refinements = self.bayesian_engine.refine_probabilities(
            board,
            raw_probs
        )

        # Step 3: Calculate confidence scores
        confidence_scores = np.zeros_like(refined_probs)
        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] == TileState.COVERED:
                    confidence_scores[row, col] = \
                        self.bayesian_engine.get_probability_confidence(
                            (row, col),
                            board
                        )

        # Step 4: Find high-confidence moves
        high_confidence_moves = self._find_high_confidence_moves(
            board,
            refined_probs,
            confidence_scores
        )

        self.logger.info(
            f"Analysis complete: {len(high_confidence_moves)} "
            f"high-confidence moves found"
        )

        return refined_probs, confidence_scores, high_confidence_moves

    def _find_high_confidence_moves(
        self,
        board: BoardState,
        probabilities: np.ndarray,
        confidence: np.ndarray,
        conf_threshold: float = 0.7,
        prob_safe_threshold: float = 0.1,
        prob_mine_threshold: float = 0.9
    ) -> List[Tuple[int, int, str, float, float]]:
        """
        Find high-confidence safe or mine tiles.

        Args:
            board: Board state
            probabilities: Refined probabilities
            confidence: Confidence scores
            conf_threshold: Minimum confidence threshold
            prob_safe_threshold: Max probability for safe move
            prob_mine_threshold: Min probability for mine move

        Returns:
            List of (row, col, move_type, probability, confidence)
        """
        moves = []

        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] != TileState.COVERED:
                    continue

                prob = probabilities[row, col]
                conf = confidence[row, col]

                if conf < conf_threshold:
                    continue

                # High confidence safe move
                if prob <= prob_safe_threshold:
                    moves.append((row, col, "safe", prob, conf))

                # High confidence mine
                elif prob >= prob_mine_threshold:
                    moves.append((row, col, "mine", prob, conf))

        # Sort by confidence (descending)
        moves.sort(key=lambda x: x[4], reverse=True)

        return moves

    def learn_from_move(
        self,
        board: BoardState,
        position: Tuple[int, int],
        predicted_probability: float,
        actual_is_mine: bool
    ) -> None:
        """
        Learn from revealed tile outcome.

        Args:
            board: Board state before reveal
            position: Position of revealed tile
            predicted_probability: Probability that was predicted
            actual_is_mine: True if revealed tile was a mine
        """
        self.logger.info(
            f"Learning from outcome at {position}: "
            f"predicted={predicted_probability:.2f}, "
            f"actual={'mine' if actual_is_mine else 'safe'}"
        )

        # Update Bayesian engine
        self.bayesian_engine.learn_from_outcome(
            board,
            position,
            predicted_probability,
            actual_is_mine
        )

    def save_learning_data(self) -> None:
        """Save all learned data to disk."""
        self.logger.info("Saving learning data...")
        self.kb.save_to_disk()
        self.bayesian_engine.save_to_disk()
        self.logger.info("Learning data saved")

    def get_statistics(self) -> dict:
        """
        Get comprehensive statistics.

        Returns:
            Dictionary with statistics from all components
        """
        stats = {
            'knowledge_base': self.kb.get_summary(),
            'pattern_engine': self.pattern_engine.get_statistics(),
            'bayesian_engine': self.bayesian_engine.get_statistics()
        }

        return stats


def example_game_loop():
    """
    Example of using BayesianMineSweeper in a game loop.

    This simulates the workflow of analyzing a board, making moves,
    and learning from outcomes.
    """
    print("=" * 70)
    print("Bayesian Minesweeper Integration Example")
    print("=" * 70)

    # Initialize solver
    solver = BayesianMineSweeper(storage_dir="example_learning_data")

    # Create example board (simulating mid-game state)
    print("\nCreating example board...")
    board = BoardState(10, 10)

    # Set up a scenario (1-2-1 pattern)
    board.set_tile(5, 4, TileState.UNCOVERED, 1)
    board.set_tile(5, 5, TileState.UNCOVERED, 2)
    board.set_tile(5, 6, TileState.UNCOVERED, 1)

    # Some covered tiles
    for row in range(4, 7):
        for col in range(3, 8):
            if board.states[row, col] != TileState.UNCOVERED:
                board.set_tile(row, col, TileState.COVERED, TileValue.UNKNOWN)

    # Analyze board
    print("\n" + "=" * 70)
    print("STEP 1: Analyzing Board")
    print("=" * 70)

    probs, confidence, moves = solver.analyze_board(board)

    # Display results
    print("\nRefined Probabilities (covered tiles only):")
    print("-" * 70)
    for row in range(board.rows):
        for col in range(board.cols):
            if board.states[row, col] == TileState.COVERED:
                prob = probs[row, col]
                conf = confidence[row, col]
                if prob >= 0:  # Skip uncomputed
                    print(f"  ({row}, {col}): prob={prob:.2f}, conf={conf:.2f}")

    print("\nHigh-Confidence Moves:")
    print("-" * 70)
    if moves:
        for row, col, move_type, prob, conf in moves[:5]:  # Top 5
            print(f"  ({row}, {col}): {move_type.upper()} "
                  f"[prob={prob:.2f}, conf={conf:.2f}]")
    else:
        print("  No high-confidence moves found")

    # Simulate learning from outcomes
    print("\n" + "=" * 70)
    print("STEP 2: Learning from Outcomes")
    print("=" * 70)

    # Simulate revealing some tiles
    learning_examples = [
        ((4, 5), 0.7, True),   # Predicted 70% mine, was mine
        ((4, 4), 0.2, False),  # Predicted 20% mine, was safe
        ((4, 6), 0.6, True),   # Predicted 60% mine, was mine
    ]

    for position, pred_prob, is_mine in learning_examples:
        print(f"\nRevealing {position}: "
              f"predicted={pred_prob:.2f}, "
              f"actual={'MINE' if is_mine else 'SAFE'}")
        solver.learn_from_move(board, position, pred_prob, is_mine)

    # Show statistics
    print("\n" + "=" * 70)
    print("STEP 3: Learning Statistics")
    print("=" * 70)

    stats = solver.get_statistics()

    print("\nKnowledge Base:")
    kb_stats = stats['knowledge_base']
    print(f"  Patterns learned: {kb_stats['patterns_count']}")
    print(f"  High confidence patterns: {kb_stats['high_confidence_patterns']}")

    print("\nBayesian Engine:")
    bayes_stats = stats['bayesian_engine']
    print(f"  Prior distributions: {bayes_stats['total_priors']}")
    print(f"  Mature priors: {bayes_stats['mature_priors']}")
    print(f"  Learning updates: {bayes_stats['learning_updates']}")
    print(f"  Avg accuracy: {bayes_stats['avg_prediction_accuracy']:.2%}")

    # Save learning data
    print("\n" + "=" * 70)
    print("STEP 4: Saving Learning Data")
    print("=" * 70)
    solver.save_learning_data()
    print("Learning data saved to disk")

    print("\n" + "=" * 70)
    print("Example Complete!")
    print("=" * 70)


def example_comparison():
    """
    Compare raw CSP probabilities with Bayesian-refined probabilities.

    This demonstrates the improvement gained from Bayesian refinement.
    """
    print("\n" + "=" * 70)
    print("Comparison: CSP vs Bayesian Refinement")
    print("=" * 70)

    # Create components
    csp_solver = ProbabilitySolver()
    bayesian_solver = BayesianMineSweeper(storage_dir="comparison_data")

    # Create test board
    board = BoardState(8, 8)
    board.set_tile(4, 4, TileState.UNCOVERED, 2)
    board.set_tile(4, 5, TileState.UNCOVERED, 3)
    for row in range(3, 6):
        for col in range(3, 7):
            if board.states[row, col] != TileState.UNCOVERED:
                board.set_tile(row, col, TileState.COVERED, TileValue.UNKNOWN)

    # Get probabilities from both methods
    print("\nComputing probabilities...")
    raw_probs = csp_solver.calculate_probabilities(board)
    refined_probs, confidence, _ = bayesian_solver.analyze_board(board)

    # Display comparison
    print("\nProbability Comparison (covered tiles):")
    print("-" * 70)
    print(f"{'Position':<12} {'CSP':<8} {'Bayesian':<10} {'Confidence':<12} {'Diff'}")
    print("-" * 70)

    for row in range(board.rows):
        for col in range(board.cols):
            if board.states[row, col] == TileState.COVERED:
                raw = raw_probs[row, col]
                refined = refined_probs[row, col]
                conf = confidence[row, col]
                if raw >= 0 and refined >= 0:
                    diff = refined - raw
                    print(f"({row}, {col})<5 {raw:<8.2f} {refined:<10.2f} "
                          f"{conf:<12.2f} {diff:+.2f}")

    print("-" * 70)


if __name__ == "__main__":
    # Run examples
    example_game_loop()
    print("\n" * 2)
    example_comparison()

    print("\n" + "=" * 70)
    print("All examples completed successfully!")
    print("=" * 70)
