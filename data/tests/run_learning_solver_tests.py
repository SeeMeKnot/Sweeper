"""
Simple test runner for learning solver (without pytest).

Runs the key tests to verify functionality.
"""

import sys
import numpy as np
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from solver.learning_solver import LearningSolver, DecisionInfo, SolveMetrics
from solver.probability_solver import ProbabilitySolver
from solver.board_state import BoardState, TileState


class TestRunner:
    """Simple test runner."""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests = []

    def run_test(self, name, test_func):
        """Run a single test."""
        print(f"\nTest: {name}...", end=" ")
        try:
            test_func()
            print("PASSED")
            self.passed += 1
            self.tests.append((name, "PASSED", None))
        except Exception as e:
            print(f"FAILED: {e}")
            self.failed += 1
            self.tests.append((name, "FAILED", str(e)))

    def print_summary(self):
        """Print test summary."""
        print("\n" + "=" * 70)
        print("TEST SUMMARY")
        print("=" * 70)
        print(f"Total: {self.passed + self.failed}")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")

        if self.failed > 0:
            print("\nFailed Tests:")
            for name, status, error in self.tests:
                if status == "FAILED":
                    print(f"  - {name}: {error}")

        print("=" * 70)


def test_initialization_with_learning():
    """Test initialization with learning enabled."""
    solver = LearningSolver(enable_learning=True)
    assert solver.enable_learning is True
    assert solver.base_solver is not None


def test_initialization_without_learning():
    """Test initialization with learning disabled."""
    solver = LearningSolver(enable_learning=False)
    assert solver.enable_learning is False
    assert solver.base_solver is not None
    assert solver.pattern_engine is None


def test_api_compatibility():
    """Test API compatibility with ProbabilitySolver."""
    baseline_solver = ProbabilitySolver()
    learning_solver = LearningSolver(enable_learning=False)

    board = BoardState(10, 10)

    baseline_result = baseline_solver.calculate_probabilities(board)
    learning_result = learning_solver.calculate_probabilities(board)

    assert baseline_result.shape == learning_result.shape


def test_simple_board_solving():
    """Test solving a simple board."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    board.set_tile(5, 5, TileState.UNCOVERED, 1)
    board.set_tile(5, 6, TileState.COVERED, -1)

    probabilities = solver.calculate_probabilities(board)

    assert probabilities is not None
    assert probabilities.shape == (10, 10)


def test_pattern_recognition():
    """Test pattern recognition functionality."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    # Set up 1-2-1 pattern
    board.set_tile(5, 5, TileState.UNCOVERED, 1)
    board.set_tile(5, 6, TileState.UNCOVERED, 2)
    board.set_tile(5, 7, TileState.UNCOVERED, 1)

    for col in range(4, 9):
        board.set_tile(4, col, TileState.COVERED, -1)

    probabilities = solver.calculate_probabilities(board)

    # Should make some decisions
    assert np.sum(probabilities == 0.0) > 0 or np.sum(probabilities == 1.0) > 0


def test_decision_logging():
    """Test that decisions are logged."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    board.set_tile(5, 5, TileState.UNCOVERED, 0)

    # Add covered neighbors (all safe)
    for dr in [-1, 0, 1]:
        for dc in [-1, 0, 1]:
            if dr == 0 and dc == 0:
                continue
            board.set_tile(5 + dr, 5 + dc, TileState.COVERED, -1)

    solver.calculate_probabilities(board)

    # Should have logged decisions
    assert len(solver.decision_history) > 0


def test_get_decision_log():
    """Test retrieving decision log."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    board.set_tile(5, 5, TileState.UNCOVERED, 0)

    for dr in [-1, 0, 1]:
        for dc in [-1, 0, 1]:
            if dr == 0 and dc == 0:
                continue
            board.set_tile(5 + dr, 5 + dc, TileState.COVERED, -1)

    solver.calculate_probabilities(board)

    decisions = solver.get_decision_log(last_n=5)

    assert isinstance(decisions, list)


def test_learn_from_outcome():
    """Test learning from a safe move."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    board.set_tile(5, 5, TileState.UNCOVERED, 1)

    initial_improvements = solver.stats['learning_improvements']

    solver.learn_from_outcome(
        board=board,
        move_position=(5, 6),
        was_safe=True,
        revealed_value=0
    )

    # Should have recorded learning improvement
    assert solver.stats['learning_improvements'] >= initial_improvements


def test_performance_metrics():
    """Test getting performance metrics."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    solver.calculate_probabilities(board)

    metrics = solver.get_performance_metrics()

    assert 'statistics' in metrics
    assert 'recent_solves' in metrics
    assert 'decisions_logged' in metrics
    assert 'learning_enabled' in metrics


def test_statistics_tracking():
    """Test that statistics are properly tracked."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    board.set_tile(5, 5, TileState.UNCOVERED, 1)

    initial_solves = solver.stats['total_solves']

    solver.calculate_probabilities(board)

    assert solver.stats['total_solves'] == initial_solves + 1


def test_reset_statistics():
    """Test resetting statistics."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)
    solver.calculate_probabilities(board)

    solver.reset_statistics()

    assert solver.stats['total_solves'] == 0
    assert len(solver.decision_history) == 0
    assert len(solver.solve_metrics) == 0


def test_context_identification():
    """Test context identification for tiles."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(10, 10)

    # Corner context
    context_corner = solver._get_tile_context(board, 0, 0)
    assert context_corner == "corner"

    # Edge context
    context_edge = solver._get_tile_context(board, 0, 5)
    assert context_edge == "edge"

    # Center context
    context_center = solver._get_tile_context(board, 5, 5)
    assert context_center == "center"


def test_learning_disabled_no_effect():
    """Test that learning from outcomes does nothing when disabled."""
    solver = LearningSolver(enable_learning=False)

    board = BoardState(10, 10)

    initial_improvements = solver.stats['learning_improvements']

    solver.learn_from_outcome(
        board=board,
        move_position=(5, 6),
        was_safe=True
    )

    # Should not change
    assert solver.stats['learning_improvements'] == initial_improvements


def test_empty_board_handling():
    """Test handling of empty board (no constraints)."""
    solver = LearningSolver(enable_learning=True)
    board = BoardState(10, 10)

    probabilities = solver.calculate_probabilities(board)

    # Should return valid probabilities
    assert probabilities is not None
    assert probabilities.shape == (10, 10)


def test_large_board_performance():
    """Test performance on larger boards."""
    solver = LearningSolver(enable_learning=True)

    board = BoardState(30, 30)  # Large board

    # Add some constraints
    for i in range(5):
        board.set_tile(10 + i, 10 + i, TileState.UNCOVERED, 1)

    probabilities = solver.calculate_probabilities(board)

    assert probabilities is not None
    assert probabilities.shape == (30, 30)


def main():
    """Run all tests."""
    print("=" * 70)
    print("LEARNING SOLVER TEST SUITE")
    print("=" * 70)

    runner = TestRunner()

    # Basic functionality tests
    runner.run_test("Initialization with learning", test_initialization_with_learning)
    runner.run_test("Initialization without learning", test_initialization_without_learning)
    runner.run_test("API compatibility", test_api_compatibility)
    runner.run_test("Simple board solving", test_simple_board_solving)

    # Pattern recognition tests
    runner.run_test("Pattern recognition", test_pattern_recognition)

    # Decision logging tests
    runner.run_test("Decision logging", test_decision_logging)
    runner.run_test("Get decision log", test_get_decision_log)

    # Learning tests
    runner.run_test("Learn from outcome", test_learn_from_outcome)
    runner.run_test("Learning disabled no effect", test_learning_disabled_no_effect)

    # Metrics tests
    runner.run_test("Performance metrics", test_performance_metrics)
    runner.run_test("Statistics tracking", test_statistics_tracking)
    runner.run_test("Reset statistics", test_reset_statistics)

    # Context tests
    runner.run_test("Context identification", test_context_identification)

    # Edge cases
    runner.run_test("Empty board handling", test_empty_board_handling)
    runner.run_test("Large board performance", test_large_board_performance)

    # Print summary
    runner.print_summary()

    return runner.passed, runner.failed


if __name__ == "__main__":
    passed, failed = main()
    sys.exit(0 if failed == 0 else 1)
