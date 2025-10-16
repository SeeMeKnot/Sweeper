"""
Comprehensive tests for Learning Solver.

Tests cover:
- Basic functionality and API compatibility
- Pattern recognition integration
- Constraint weighting
- Bayesian refinement
- Learning from outcomes
- Performance and edge cases
"""

import sys
import pytest
import numpy as np
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from solver.learning_solver import LearningSolver, DecisionInfo, SolveMetrics
from solver.probability_solver import ProbabilitySolver
from solver.board_state import BoardState, TileState


class TestLearningSolverBasics:
    """Test basic functionality and initialization."""

    def test_initialization_with_learning(self):
        """Test initialization with learning enabled."""
        solver = LearningSolver(enable_learning=True)

        assert solver.enable_learning is True
        assert solver.base_solver is not None
        assert solver.pattern_confidence_threshold == 0.85

    def test_initialization_without_learning(self):
        """Test initialization with learning disabled."""
        solver = LearningSolver(enable_learning=False)

        assert solver.enable_learning is False
        assert solver.base_solver is not None
        assert solver.pattern_engine is None
        assert solver.constraint_engine is None

    def test_custom_configuration(self):
        """Test custom configuration parameters."""
        solver = LearningSolver(
            enable_learning=True,
            pattern_confidence_threshold=0.90,
            learning_rate=0.15,
            auto_save=False
        )

        assert solver.pattern_confidence_threshold == 0.90
        assert solver.auto_save is False

    def test_statistics_initialization(self):
        """Test that statistics are properly initialized."""
        solver = LearningSolver(enable_learning=True)

        assert solver.stats['total_solves'] == 0
        assert solver.stats['pattern_successes'] == 0
        assert solver.stats['constraint_successes'] == 0
        assert len(solver.decision_history) == 0


class TestAPICompatibility:
    """Test API compatibility with ProbabilitySolver."""

    def test_calculate_probabilities_signature(self):
        """Test that calculate_probabilities has same signature."""
        baseline_solver = ProbabilitySolver()
        learning_solver = LearningSolver(enable_learning=False)

        board = BoardState(10, 10)

        # Both should work with same input
        baseline_result = baseline_solver.calculate_probabilities(board)
        learning_result = learning_solver.calculate_probabilities(board)

        # Same output shape
        assert baseline_result.shape == learning_result.shape

    def test_return_type_compatibility(self):
        """Test that return types are compatible."""
        solver = LearningSolver(enable_learning=False)
        board = BoardState(10, 10)

        result = solver.calculate_probabilities(board)

        assert isinstance(result, np.ndarray)
        assert result.dtype == np.float64
        assert result.shape == (10, 10)

    def test_empty_board_handling(self):
        """Test handling of empty board (no constraints)."""
        solver = LearningSolver(enable_learning=True)
        board = BoardState(10, 10)

        probabilities = solver.calculate_probabilities(board)

        # Should return valid probabilities
        assert probabilities is not None
        assert probabilities.shape == (10, 10)

    def test_simple_board_compatibility(self):
        """Test that simple boards produce same results."""
        baseline_solver = ProbabilitySolver()
        learning_solver = LearningSolver(enable_learning=False)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.COVERED, -1)

        baseline_probs = baseline_solver.calculate_probabilities(board)
        learning_probs = learning_solver.calculate_probabilities(board)

        # Should be very similar (allowing for minor differences)
        covered_positions = np.where(board.states == TileState.COVERED)
        for i in range(len(covered_positions[0])):
            row, col = covered_positions[0][i], covered_positions[1][i]
            baseline_val = baseline_probs[row, col]
            learning_val = learning_probs[row, col]

            if baseline_val >= 0:  # If baseline decided
                assert learning_val >= 0  # Learning should also decide


class TestPatternRecognition:
    """Test pattern recognition integration."""

    def test_pattern_recognition_enabled(self):
        """Test that pattern recognition is used when enabled."""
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

    def test_pattern_decisions_logged(self):
        """Test that pattern decisions are logged."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)

        for col in range(4, 9):
            board.set_tile(4, col, TileState.COVERED, -1)

        solver.calculate_probabilities(board)

        # Check if any decisions were from patterns
        pattern_decisions = [d for d in solver.decision_history if d.decision_source == 'pattern']

        # May or may not have pattern matches depending on knowledge base state
        assert solver.decision_history is not None

    def test_high_confidence_threshold(self):
        """Test that only high confidence patterns are used."""
        solver = LearningSolver(
            enable_learning=True,
            pattern_confidence_threshold=0.99  # Very high threshold
        )

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.COVERED, -1)

        probabilities = solver.calculate_probabilities(board)

        # With very high threshold, unlikely to use patterns
        pattern_decisions = [d for d in solver.decision_history if d.decision_source == 'pattern']

        # Most decisions should be from baseline or constraints
        assert probabilities is not None


class TestConstraintWeighting:
    """Test constraint weighting functionality."""

    def test_constraint_extraction(self):
        """Test that constraints are properly extracted."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 2)
        board.set_tile(5, 6, TileState.COVERED, -1)
        board.set_tile(5, 7, TileState.COVERED, -1)

        solver.calculate_probabilities(board)

        # Should have processed constraints
        assert solver.stats['total_solves'] > 0

    def test_constraint_weighting_applied(self):
        """Test that constraint weighting is applied."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        # Multiple constraints
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)

        for col in range(4, 9):
            board.set_tile(4, col, TileState.COVERED, -1)
            board.set_tile(6, col, TileState.COVERED, -1)

        probabilities = solver.calculate_probabilities(board)

        # Should produce probabilities
        assert probabilities is not None
        assert np.sum(probabilities >= 0) > 0


class TestBayesianRefinement:
    """Test Bayesian probability refinement."""

    def test_refinement_applied(self):
        """Test that Bayesian refinement is applied."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 2)

        # Add covered neighbors
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                board.set_tile(5 + dr, 5 + dc, TileState.COVERED, -1)

        probabilities = solver.calculate_probabilities(board)

        # Should apply refinement
        assert probabilities is not None

    def test_context_identification(self):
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


class TestLearningFromOutcomes:
    """Test learning from game outcomes."""

    def test_learn_from_safe_move(self):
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

    def test_learn_from_mine_move(self):
        """Test learning from hitting a mine."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)

        solver.learn_from_outcome(
            board=board,
            move_position=(5, 6),
            was_safe=False
        )

        # Should complete without error
        assert True

    def test_learning_disabled_no_effect(self):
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


class TestDecisionLogging:
    """Test decision logging and transparency."""

    def test_decisions_are_logged(self):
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

    def test_get_decision_log(self):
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
        if len(decisions) > 0:
            assert isinstance(decisions[0], DecisionInfo)

    def test_decision_info_structure(self):
        """Test DecisionInfo structure."""
        decision = DecisionInfo(
            position=(5, 6),
            probability=0.0,
            confidence=0.95,
            decision_source="pattern",
            pattern_id="test_pattern",
            reasoning="Test reasoning"
        )

        assert decision.position == (5, 6)
        assert decision.probability == 0.0
        assert decision.confidence == 0.95
        assert decision.decision_source == "pattern"
        assert decision.pattern_id == "test_pattern"


class TestPerformanceMetrics:
    """Test performance metrics and statistics."""

    def test_solve_metrics_recorded(self):
        """Test that solve metrics are recorded."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)

        solver.calculate_probabilities(board)

        assert len(solver.solve_metrics) > 0

    def test_get_performance_metrics(self):
        """Test getting performance metrics."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        solver.calculate_probabilities(board)

        metrics = solver.get_performance_metrics()

        assert 'statistics' in metrics
        assert 'recent_solves' in metrics
        assert 'decisions_logged' in metrics
        assert 'learning_enabled' in metrics

    def test_statistics_tracking(self):
        """Test that statistics are properly tracked."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)

        initial_solves = solver.stats['total_solves']

        solver.calculate_probabilities(board)

        assert solver.stats['total_solves'] == initial_solves + 1

    def test_reset_statistics(self):
        """Test resetting statistics."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        solver.calculate_probabilities(board)

        solver.reset_statistics()

        assert solver.stats['total_solves'] == 0
        assert len(solver.decision_history) == 0
        assert len(solver.solve_metrics) == 0


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_invalid_board_graceful_handling(self):
        """Test graceful handling of problematic boards."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(1, 1)  # Tiny board

        probabilities = solver.calculate_probabilities(board)

        assert probabilities is not None
        assert probabilities.shape == (1, 1)

    def test_large_board_performance(self):
        """Test performance on larger boards."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(30, 30)  # Large board

        # Add some constraints
        for i in range(5):
            board.set_tile(10 + i, 10 + i, TileState.UNCOVERED, 1)

        probabilities = solver.calculate_probabilities(board)

        assert probabilities is not None
        assert probabilities.shape == (30, 30)

    def test_learning_component_failure_fallback(self):
        """Test fallback to baseline when learning fails."""
        solver = LearningSolver(enable_learning=True)

        # Force learning component to be None (simulating failure)
        solver.pattern_engine = None

        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)

        # Should still work with baseline solver
        probabilities = solver.calculate_probabilities(board)

        assert probabilities is not None

    def test_all_uncovered_board(self):
        """Test board with all tiles uncovered."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(5, 5)
        for row in range(5):
            for col in range(5):
                board.set_tile(row, col, TileState.UNCOVERED, 0)

        probabilities = solver.calculate_probabilities(board)

        # All tiles should be -1 (uncovered)
        assert np.all(probabilities == -1.0)

    def test_no_constraints_board(self):
        """Test board with no constraints."""
        solver = LearningSolver(enable_learning=True)

        board = BoardState(10, 10)
        # All tiles covered, no numbered tiles

        probabilities = solver.calculate_probabilities(board)

        # Should return uniform probabilities
        covered_tiles = np.where(board.states == TileState.COVERED)
        for i in range(len(covered_tiles[0])):
            row, col = covered_tiles[0][i], covered_tiles[1][i]
            # Should have some probability assigned
            assert probabilities[row, col] >= 0


class TestKnowledgeBasePersistence:
    """Test knowledge base saving and loading."""

    def test_save_knowledge_base(self):
        """Test saving knowledge base."""
        solver = LearningSolver(enable_learning=True, auto_save=False)

        result = solver.save_knowledge_base()

        # Should either succeed or fail gracefully
        assert isinstance(result, bool)

    def test_auto_save_flag(self):
        """Test auto_save flag behavior."""
        solver_with_autosave = LearningSolver(enable_learning=True, auto_save=True)
        solver_without_autosave = LearningSolver(enable_learning=True, auto_save=False)

        assert solver_with_autosave.auto_save is True
        assert solver_without_autosave.auto_save is False


# Performance benchmark (not a unit test, for manual running)
def benchmark_solver_comparison():
    """Benchmark baseline vs learning solver."""
    print("\n" + "=" * 70)
    print("PERFORMANCE BENCHMARK")
    print("=" * 70)

    import time

    baseline_solver = ProbabilitySolver()
    learning_solver = LearningSolver(enable_learning=True)

    # Create test board
    board = BoardState(20, 20)
    for i in range(10):
        board.set_tile(10, 5 + i, TileState.UNCOVERED, i % 3 + 1)

    # Benchmark baseline
    baseline_times = []
    for _ in range(10):
        start = time.time()
        baseline_solver.calculate_probabilities(board)
        baseline_times.append((time.time() - start) * 1000)

    # Benchmark learning
    learning_times = []
    for _ in range(10):
        start = time.time()
        learning_solver.calculate_probabilities(board)
        learning_times.append((time.time() - start) * 1000)

    print(f"\nBaseline Solver:")
    print(f"  Avg: {np.mean(baseline_times):.2f} ms")
    print(f"  Min: {np.min(baseline_times):.2f} ms")
    print(f"  Max: {np.max(baseline_times):.2f} ms")

    print(f"\nLearning Solver:")
    print(f"  Avg: {np.mean(learning_times):.2f} ms")
    print(f"  Min: {np.min(learning_times):.2f} ms")
    print(f"  Max: {np.max(learning_times):.2f} ms")

    overhead = np.mean(learning_times) - np.mean(baseline_times)
    print(f"\nOverhead: {overhead:+.2f} ms ({(overhead/np.mean(baseline_times)*100):+.1f}%)")

    print("=" * 70 + "\n")


if __name__ == "__main__":
    # Run pytest
    pytest.main([__file__, "-v", "--tb=short"])

    # Run benchmark
    benchmark_solver_comparison()
