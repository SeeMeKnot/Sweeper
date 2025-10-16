"""
Integration Example: Learning Solver vs Baseline Solver

Demonstrates the integration of the learning-enhanced solver with the existing
probability solver, showing performance comparisons and usage patterns.
"""

import sys
import logging
import numpy as np
import time
from pathlib import Path
from typing import List, Tuple, Dict

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from solver.probability_solver import ProbabilitySolver
from solver.learning_solver import LearningSolver
from solver.board_state import BoardState, TileState


class SolverComparison:
    """Compare baseline and learning-enhanced solvers."""

    def __init__(self):
        """Initialize both solvers."""
        self.baseline_solver = ProbabilitySolver()
        self.learning_solver = LearningSolver(
            enable_learning=True,
            pattern_confidence_threshold=0.85
        )

        self.logger = logging.getLogger(__name__)

    def create_test_board_simple(self) -> BoardState:
        """Create a simple test board with known patterns."""
        board = BoardState(10, 10)

        # Set up 1-2-1 pattern (horizontal)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)

        # Add covered neighbors
        for col in range(4, 9):
            board.set_tile(4, col, TileState.COVERED, -1)
            board.set_tile(6, col, TileState.COVERED, -1)

        return board

    def create_test_board_complex(self) -> BoardState:
        """Create a complex test board with multiple constraint types."""
        board = BoardState(15, 15)

        # Corner constraint (trivial)
        board.set_tile(0, 0, TileState.UNCOVERED, 1)
        board.set_tile(0, 1, TileState.COVERED, -1)
        board.set_tile(1, 0, TileState.COVERED, -1)
        board.set_tile(1, 1, TileState.COVERED, -1)

        # Edge pattern
        board.set_tile(0, 5, TileState.UNCOVERED, 2)
        board.set_tile(0, 6, TileState.UNCOVERED, 2)
        board.set_tile(0, 7, TileState.UNCOVERED, 1)
        for col in range(5, 8):
            board.set_tile(1, col, TileState.COVERED, -1)

        # Complex interior pattern
        board.set_tile(8, 8, TileState.UNCOVERED, 3)
        board.set_tile(8, 9, TileState.UNCOVERED, 2)
        board.set_tile(8, 10, TileState.UNCOVERED, 2)
        board.set_tile(9, 8, TileState.UNCOVERED, 2)

        # Add surrounding covered tiles
        for row in range(7, 11):
            for col in range(7, 12):
                if board.states[row, col] == TileState.COVERED and board.grid[row, col] == -2:
                    board.set_tile(row, col, TileState.COVERED, -1)

        return board

    def create_test_board_edge_cases(self) -> BoardState:
        """Create board with edge cases and tricky patterns."""
        board = BoardState(12, 12)

        # 1-2-2-1 pattern (should have safe middle)
        board.set_tile(6, 3, TileState.UNCOVERED, 1)
        board.set_tile(6, 4, TileState.UNCOVERED, 2)
        board.set_tile(6, 5, TileState.UNCOVERED, 2)
        board.set_tile(6, 6, TileState.UNCOVERED, 1)

        # Add covered neighbors
        for col in range(3, 7):
            board.set_tile(5, col, TileState.COVERED, -1)
            board.set_tile(7, col, TileState.COVERED, -1)

        # All mines constraint
        board.set_tile(3, 3, TileState.UNCOVERED, 3)
        board.set_tile(2, 2, TileState.COVERED, -1)
        board.set_tile(2, 3, TileState.COVERED, -1)
        board.set_tile(2, 4, TileState.COVERED, -1)

        # All safe constraint
        board.set_tile(10, 10, TileState.UNCOVERED, 0)
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                r, c = 10 + dr, 10 + dc
                if board.is_valid_position(r, c):
                    if board.states[r, c] == TileState.COVERED and board.grid[r, c] == -2:
                        board.set_tile(r, c, TileState.COVERED, -1)

        return board

    def compare_solve(self, board: BoardState) -> Dict:
        """
        Compare both solvers on a board.

        Args:
            board: Board to solve

        Returns:
            Comparison results dictionary
        """
        results = {}

        # Baseline solver
        start_time = time.time()
        baseline_probs = self.baseline_solver.calculate_probabilities(board)
        baseline_time = (time.time() - start_time) * 1000  # Convert to ms

        baseline_safe = np.sum(baseline_probs == 0.0)
        baseline_mines = np.sum(baseline_probs == 1.0)
        baseline_uncertain = np.sum((baseline_probs > 0.0) & (baseline_probs < 1.0))

        results['baseline'] = {
            'solve_time_ms': baseline_time,
            'safe_tiles': int(baseline_safe),
            'mine_tiles': int(baseline_mines),
            'uncertain_tiles': int(baseline_uncertain)
        }

        # Learning solver
        start_time = time.time()
        learning_probs = self.learning_solver.calculate_probabilities(board)
        learning_time = (time.time() - start_time) * 1000

        learning_safe = np.sum(learning_probs == 0.0)
        learning_mines = np.sum(learning_probs == 1.0)
        learning_uncertain = np.sum((learning_probs > 0.0) & (learning_probs < 1.0))

        results['learning'] = {
            'solve_time_ms': learning_time,
            'safe_tiles': int(learning_safe),
            'mine_tiles': int(learning_mines),
            'uncertain_tiles': int(learning_uncertain)
        }

        # Calculate differences
        results['comparison'] = {
            'time_overhead_ms': learning_time - baseline_time,
            'additional_safe_tiles': int(learning_safe - baseline_safe),
            'additional_mine_tiles': int(learning_mines - baseline_mines),
            'uncertainty_reduction': int(baseline_uncertain - learning_uncertain)
        }

        # Get learning solver decisions
        decisions = self.learning_solver.get_decision_log(last_n=10)
        results['learning_decisions'] = [
            {
                'position': d.position,
                'source': d.decision_source,
                'confidence': d.confidence,
                'reasoning': d.reasoning
            }
            for d in decisions
        ]

        return results

    def run_comparison_suite(self) -> None:
        """Run full comparison suite on multiple test boards."""
        print("\n" + "=" * 80)
        print("SOLVER COMPARISON SUITE")
        print("=" * 80)

        test_cases = [
            ("Simple Pattern (1-2-1)", self.create_test_board_simple()),
            ("Complex Multi-Constraint", self.create_test_board_complex()),
            ("Edge Cases & Tricky Patterns", self.create_test_board_edge_cases())
        ]

        all_results = []

        for test_name, board in test_cases:
            print(f"\n{'=' * 80}")
            print(f"Test Case: {test_name}")
            print(f"{'=' * 80}")

            results = self.compare_solve(board)
            all_results.append((test_name, results))

            # Print results
            print(f"\nBaseline Solver:")
            print(f"  - Solve Time: {results['baseline']['solve_time_ms']:.2f} ms")
            print(f"  - Safe Tiles: {results['baseline']['safe_tiles']}")
            print(f"  - Mine Tiles: {results['baseline']['mine_tiles']}")
            print(f"  - Uncertain: {results['baseline']['uncertain_tiles']}")

            print(f"\nLearning Solver:")
            print(f"  - Solve Time: {results['learning']['solve_time_ms']:.2f} ms")
            print(f"  - Safe Tiles: {results['learning']['safe_tiles']}")
            print(f"  - Mine Tiles: {results['learning']['mine_tiles']}")
            print(f"  - Uncertain: {results['learning']['uncertain_tiles']}")

            print(f"\nComparison:")
            comp = results['comparison']
            print(f"  - Time Overhead: {comp['time_overhead_ms']:+.2f} ms")
            print(f"  - Additional Safe Tiles: {comp['additional_safe_tiles']:+d}")
            print(f"  - Additional Mine Tiles: {comp['additional_mine_tiles']:+d}")
            print(f"  - Uncertainty Reduction: {comp['uncertainty_reduction']:+d}")

            print(f"\nRecent Learning Decisions ({len(results['learning_decisions'])}):")
            for i, decision in enumerate(results['learning_decisions'][:5], 1):
                print(f"  {i}. {decision['source']:10s} @ {decision['position']} "
                      f"(conf={decision['confidence']:.2f})")
                if decision['reasoning']:
                    print(f"     Reason: {decision['reasoning']}")

        # Print summary
        print(f"\n{'=' * 80}")
        print("SUMMARY")
        print(f"{'=' * 80}")

        total_baseline_time = sum(r['baseline']['solve_time_ms'] for _, r in all_results)
        total_learning_time = sum(r['learning']['solve_time_ms'] for _, r in all_results)
        total_safe_improvement = sum(r['comparison']['additional_safe_tiles'] for _, r in all_results)
        total_mine_improvement = sum(r['comparison']['additional_mine_tiles'] for _, r in all_results)

        print(f"\nTotal Baseline Time: {total_baseline_time:.2f} ms")
        print(f"Total Learning Time: {total_learning_time:.2f} ms")
        print(f"Total Time Overhead: {total_learning_time - total_baseline_time:+.2f} ms "
              f"({((total_learning_time / total_baseline_time - 1) * 100):+.1f}%)")
        print(f"\nTotal Additional Safe Tiles Found: {total_safe_improvement:+d}")
        print(f"Total Additional Mine Tiles Found: {total_mine_improvement:+d}")

        # Performance metrics
        metrics = self.learning_solver.get_performance_metrics()
        print(f"\nLearning Solver Performance:")
        print(f"  - Pattern Successes: {metrics['statistics']['pattern_successes']}")
        print(f"  - Constraint Successes: {metrics['statistics']['constraint_successes']}")
        print(f"  - Learning Improvements: {metrics['statistics']['learning_improvements']}")

        if 'knowledge_base' in metrics:
            kb = metrics['knowledge_base']
            print(f"\nKnowledge Base:")
            print(f"  - Patterns Stored: {kb['patterns_count']}")
            print(f"  - High Confidence Patterns: {kb['high_confidence_patterns']}")
            print(f"  - Avg Pattern Confidence: {kb['avg_pattern_confidence']:.2f}")


class UsageExamples:
    """Demonstrates various usage patterns."""

    @staticmethod
    def example_1_basic_usage():
        """Example 1: Basic usage as drop-in replacement."""
        print("\n" + "=" * 80)
        print("Example 1: Basic Usage (Drop-in Replacement)")
        print("=" * 80)

        # Create board
        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)

        # Old way (baseline solver)
        baseline_solver = ProbabilitySolver()
        baseline_probs = baseline_solver.calculate_probabilities(board)

        # New way (learning solver - same API!)
        learning_solver = LearningSolver(enable_learning=True)
        learning_probs = learning_solver.calculate_probabilities(board)

        print("\nDrop-in replacement successful!")
        print(f"Baseline safe tiles: {np.sum(baseline_probs == 0.0)}")
        print(f"Learning safe tiles: {np.sum(learning_probs == 0.0)}")

    @staticmethod
    def example_2_learning_workflow():
        """Example 2: Learning from outcomes workflow."""
        print("\n" + "=" * 80)
        print("Example 2: Learning from Outcomes")
        print("=" * 80)

        solver = LearningSolver(enable_learning=True, auto_save=True)

        # Create board
        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)

        # Solve
        probabilities = solver.calculate_probabilities(board)
        print(f"Calculated probabilities for {board.rows}x{board.cols} board")

        # Simulate making a move
        move_position = (4, 5)
        was_safe = True
        revealed_value = 0

        # Learn from the outcome
        solver.learn_from_outcome(
            board=board,
            move_position=move_position,
            was_safe=was_safe,
            revealed_value=revealed_value
        )

        print(f"\nLearned from move: {move_position} (safe={was_safe})")
        print(f"Learning improvements: {solver.stats['learning_improvements']}")

    @staticmethod
    def example_3_performance_monitoring():
        """Example 3: Performance monitoring and metrics."""
        print("\n" + "=" * 80)
        print("Example 3: Performance Monitoring")
        print("=" * 80)

        solver = LearningSolver(enable_learning=True)

        # Create and solve multiple boards
        for i in range(3):
            board = BoardState(10, 10)
            board.set_tile(5, i + 5, TileState.UNCOVERED, i + 1)
            solver.calculate_probabilities(board)

        # Get performance metrics
        metrics = solver.get_performance_metrics()

        print(f"\nPerformance Metrics:")
        print(f"  Total Solves: {metrics['statistics']['total_solves']}")
        print(f"  Recent Solves Tracked: {metrics['recent_solves']}")
        print(f"  Decisions Logged: {metrics['decisions_logged']}")

        if 'avg_solve_time_ms' in metrics:
            print(f"  Average Solve Time: {metrics['avg_solve_time_ms']:.2f} ms")

    @staticmethod
    def example_4_configuration_options():
        """Example 4: Configuration options."""
        print("\n" + "=" * 80)
        print("Example 4: Configuration Options")
        print("=" * 80)

        # High confidence threshold (conservative)
        conservative_solver = LearningSolver(
            enable_learning=True,
            pattern_confidence_threshold=0.95,
            learning_rate=0.05,
            auto_save=True
        )
        print("Conservative solver: high confidence threshold (0.95)")

        # Lower confidence threshold (aggressive)
        aggressive_solver = LearningSolver(
            enable_learning=True,
            pattern_confidence_threshold=0.75,
            learning_rate=0.2,
            auto_save=False
        )
        print("Aggressive solver: lower confidence threshold (0.75)")

        # Learning disabled (baseline only)
        baseline_only = LearningSolver(enable_learning=False)
        print("Baseline-only solver: learning disabled")

    @staticmethod
    def example_5_decision_transparency():
        """Example 5: Decision transparency and logging."""
        print("\n" + "=" * 80)
        print("Example 5: Decision Transparency")
        print("=" * 80)

        solver = LearningSolver(enable_learning=True)

        # Create board with patterns
        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)

        # Solve
        solver.calculate_probabilities(board)

        # Get decision log
        decisions = solver.get_decision_log(last_n=10)

        print(f"\nRecent Decisions ({len(decisions)}):")
        for i, decision in enumerate(decisions, 1):
            print(f"\n  Decision {i}:")
            print(f"    Position: {decision.position}")
            print(f"    Probability: {decision.probability:.3f}")
            print(f"    Confidence: {decision.confidence:.3f}")
            print(f"    Source: {decision.decision_source}")
            if decision.pattern_id:
                print(f"    Pattern ID: {decision.pattern_id}")
            if decision.reasoning:
                print(f"    Reasoning: {decision.reasoning}")


def main():
    """Main demonstration function."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("\n" + "=" * 80)
    print("LEARNING SOLVER INTEGRATION DEMONSTRATION")
    print("=" * 80)

    # Run usage examples
    print("\n" + "#" * 80)
    print("# USAGE EXAMPLES")
    print("#" * 80)

    UsageExamples.example_1_basic_usage()
    UsageExamples.example_2_learning_workflow()
    UsageExamples.example_3_performance_monitoring()
    UsageExamples.example_4_configuration_options()
    UsageExamples.example_5_decision_transparency()

    # Run performance comparison
    print("\n" + "#" * 80)
    print("# PERFORMANCE COMPARISON")
    print("#" * 80)

    comparison = SolverComparison()
    comparison.run_comparison_suite()

    print("\n" + "=" * 80)
    print("DEMONSTRATION COMPLETED")
    print("=" * 80)
    print("\nKey Takeaways:")
    print("1. Learning solver is a drop-in replacement for ProbabilitySolver")
    print("2. Provides additional pattern recognition and constraint learning")
    print("3. Comprehensive decision logging for transparency")
    print("4. Configurable learning parameters for different use cases")
    print("5. Graceful fallback to baseline solver if learning fails")
    print("6. Automatic knowledge base updates from game outcomes")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
