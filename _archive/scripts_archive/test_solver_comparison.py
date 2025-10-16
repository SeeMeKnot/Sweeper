"""
ProbabilitySolver vs LearningSolver Comparison Test

Compares baseline ProbabilitySolver against enhanced LearningSolver to show:
1. Execution time differences
2. Probability calculation differences
3. Recommendation differences
4. Learning features value-add

This demonstrates whether LearningSolver provides tangible improvements
over the baseline solver.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import time
from solver.board_state import BoardState, TileState
from solver.probability_solver import ProbabilitySolver
import logging

# Setup logging
logging.basicConfig(
    level=logging.WARNING,  # Suppress debug logs for cleaner output
    format='%(levelname)-8s [%(name)s] %(message)s'
)

logger = logging.getLogger(__name__)


def create_test_boards():
    """Create various test board scenarios."""
    boards = {}

    # Board 1: Simple pattern (1-2-1)
    board1 = BoardState(5, 5)
    board1.set_tile(2, 1, TileState.UNCOVERED, 1)
    board1.set_tile(2, 2, TileState.UNCOVERED, 2)
    board1.set_tile(2, 3, TileState.UNCOVERED, 1)
    boards["Simple 1-2-1 Pattern"] = board1

    # Board 2: Corner scenario
    board2 = BoardState(5, 5)
    board2.set_tile(0, 0, TileState.UNCOVERED, 1)
    board2.set_tile(0, 1, TileState.UNCOVERED, 1)
    board2.set_tile(1, 0, TileState.UNCOVERED, 1)
    boards["Corner Configuration"] = board2

    # Board 3: Multiple constraints
    board3 = BoardState(8, 8)
    board3.set_tile(3, 3, TileState.UNCOVERED, 2)
    board3.set_tile(3, 4, TileState.UNCOVERED, 3)
    board3.set_tile(3, 5, TileState.UNCOVERED, 2)
    board3.set_tile(4, 3, TileState.UNCOVERED, 2)
    board3.set_tile(4, 5, TileState.UNCOVERED, 2)
    boards["Complex Multi-Constraint"] = board3

    # Board 4: Large board with sparse constraints
    board4 = BoardState(16, 16)
    board4.set_tile(5, 5, TileState.UNCOVERED, 1)
    board4.set_tile(10, 10, TileState.UNCOVERED, 2)
    board4.set_tile(8, 8, TileState.UNCOVERED, 1)
    boards["Large Sparse Board"] = board4

    return boards


def analyze_probabilities(probabilities, board):
    """Analyze probability results and extract insights."""
    safe_tiles = []
    mine_tiles = []
    uncertain_tiles = []

    for row in range(board.rows):
        for col in range(board.cols):
            prob = probabilities[row, col]
            if prob < 0:
                continue  # Skip revealed tiles
            elif prob == 0.0:
                safe_tiles.append((row, col))
            elif prob == 1.0:
                mine_tiles.append((row, col))
            elif 0.0 < prob < 1.0:
                uncertain_tiles.append((row, col, prob))

    # Sort uncertain by probability (safest first)
    uncertain_tiles.sort(key=lambda x: x[2])

    return {
        'safe': safe_tiles,
        'mines': mine_tiles,
        'uncertain': uncertain_tiles,
        'total_covered': len(safe_tiles) + len(mine_tiles) + len(uncertain_tiles)
    }


def get_recommendations(analysis):
    """Generate move recommendations from analysis."""
    recommendations = []

    # Priority 1: Safe moves
    if analysis['safe']:
        recommendations.append({
            'type': 'safe',
            'tiles': analysis['safe'][:3],  # Top 3
            'total': len(analysis['safe'])
        })

    # Priority 2: Certain mines
    if analysis['mines']:
        recommendations.append({
            'type': 'mine',
            'tiles': analysis['mines'][:3],  # Top 3
            'total': len(analysis['mines'])
        })

    # Priority 3: Best probability guess
    if analysis['uncertain']:
        best_guesses = analysis['uncertain'][:3]  # Top 3 safest
        recommendations.append({
            'type': 'guess',
            'tiles': [(t[0], t[1], t[2]) for t in best_guesses]
        })

    return recommendations


def compare_solvers(board_name, board):
    """Run comparison between both solvers on a board."""
    print("\n" + "="*80)
    print(f"TEST: {board_name}")
    print("="*80)

    # Display board
    print("\nBoard Configuration:")
    print(board.to_string())

    # Test ProbabilitySolver
    print("\n--- Testing ProbabilitySolver (Baseline) ---")
    solver_baseline = ProbabilitySolver(use_ortools=False, ortools_threshold=15)

    start_time = time.perf_counter()
    probs_baseline = solver_baseline.calculate_probabilities(board)
    time_baseline = (time.perf_counter() - start_time) * 1000  # Convert to ms

    analysis_baseline = analyze_probabilities(probs_baseline, board)

    print(f"Execution time: {time_baseline:.3f} ms")
    print(f"Safe tiles: {len(analysis_baseline['safe'])}")
    print(f"Mine tiles: {len(analysis_baseline['mines'])}")
    print(f"Uncertain tiles: {len(analysis_baseline['uncertain'])}")

    # Test LearningSolver
    print("\n--- Testing LearningSolver (Enhanced) ---")
    try:
        from solver.learning_solver import LearningSolver

        solver_learning = LearningSolver(
            enable_learning=True,
            pattern_confidence_threshold=0.85,
            learning_rate=0.1
        )

        start_time = time.perf_counter()
        probs_learning = solver_learning.calculate_probabilities(board)
        time_learning = (time.perf_counter() - start_time) * 1000  # Convert to ms

        analysis_learning = analyze_probabilities(probs_learning, board)

        print(f"Execution time: {time_learning:.3f} ms")
        print(f"Safe tiles: {len(analysis_learning['safe'])}")
        print(f"Mine tiles: {len(analysis_learning['mines'])}")
        print(f"Uncertain tiles: {len(analysis_learning['uncertain'])}")

        # Check for learning features used
        try:
            decisions = solver_learning.get_decision_log(last_n=10)
            pattern_decisions = [d for d in decisions if d.decision_source == "pattern"]
            learned_decisions = [d for d in decisions if "learned" in d.decision_source.lower()]

            if pattern_decisions or learned_decisions:
                print(f"\nLearning features activated:")
                print(f"  Pattern-based decisions: {len(pattern_decisions)}")
                print(f"  Learned enhancements: {len(learned_decisions)}")
            else:
                print("\nLearning features: Not activated (no matching patterns)")
        except:
            pass

        learning_available = True

    except ImportError as e:
        print(f"[X] LearningSolver not available: {e}")
        print("    Cannot compare - skipping this board")
        learning_available = False
        probs_learning = None
        analysis_learning = None
        time_learning = 0

    # Comparison
    if learning_available:
        print("\n" + "-"*80)
        print("COMPARISON")
        print("-"*80)

        # Time comparison
        speedup = time_baseline / time_learning if time_learning > 0 else 1.0
        print(f"\nExecution Time:")
        print(f"  Baseline:  {time_baseline:.3f} ms")
        print(f"  Learning:  {time_learning:.3f} ms")
        if speedup > 1.1:
            print(f"  Result:    Learning is {speedup:.2f}x FASTER")
        elif speedup < 0.9:
            print(f"  Result:    Learning is {1/speedup:.2f}x SLOWER")
        else:
            print(f"  Result:    Similar performance (~{speedup:.2f}x)")

        # Probability differences
        prob_diff = np.abs(probs_baseline - probs_learning)
        covered_mask = probs_baseline >= 0
        max_diff = np.max(prob_diff[covered_mask]) if np.any(covered_mask) else 0
        avg_diff = np.mean(prob_diff[covered_mask]) if np.any(covered_mask) else 0

        print(f"\nProbability Differences:")
        print(f"  Max difference:  {max_diff:.6f}")
        print(f"  Avg difference:  {avg_diff:.6f}")

        if max_diff < 0.001:
            print(f"  Result:          IDENTICAL (< 0.001)")
        elif max_diff < 0.05:
            print(f"  Result:          NEARLY IDENTICAL (< 0.05)")
        else:
            print(f"  Result:          DIFFERENT (>{max_diff:.3f})")

            # Show tiles with biggest differences
            diff_tiles = []
            for row in range(board.rows):
                for col in range(board.cols):
                    if probs_baseline[row, col] >= 0:  # Covered tile
                        diff = abs(probs_baseline[row, col] - probs_learning[row, col])
                        if diff > 0.01:
                            diff_tiles.append((row, col, probs_baseline[row, col],
                                             probs_learning[row, col], diff))

            if diff_tiles:
                diff_tiles.sort(key=lambda x: x[4], reverse=True)
                print(f"\n  Tiles with largest differences:")
                for row, col, p_base, p_learn, diff in diff_tiles[:5]:
                    print(f"    ({row},{col}): {p_base:.4f} -> {p_learn:.4f} (diff={diff:.4f})")

        # Recommendations comparison
        print(f"\nRecommendations:")
        recs_baseline = get_recommendations(analysis_baseline)
        recs_learning = get_recommendations(analysis_learning)

        print(f"\n  Baseline Recommendations:")
        for rec in recs_baseline:
            if rec['type'] == 'safe':
                print(f"    - Click SAFE tiles: {rec['tiles'][:3]} (total: {rec['total']})")
            elif rec['type'] == 'mine':
                print(f"    - Flag MINES: {rec['tiles'][:3]} (total: {rec['total']})")
            elif rec['type'] == 'guess':
                tiles = [(t[0], t[1], f"{t[2]*100:.1f}%") for t in rec['tiles']]
                print(f"    - Best guesses: {tiles}")

        print(f"\n  Learning Recommendations:")
        for rec in recs_learning:
            if rec['type'] == 'safe':
                print(f"    - Click SAFE tiles: {rec['tiles'][:3]} (total: {rec['total']})")
            elif rec['type'] == 'mine':
                print(f"    - Flag MINES: {rec['tiles'][:3]} (total: {rec['total']})")
            elif rec['type'] == 'guess':
                tiles = [(t[0], t[1], f"{t[2]*100:.1f}%") for t in rec['tiles']]
                print(f"    - Best guesses: {tiles}")

        # Check if recommendations differ
        if recs_baseline == recs_learning:
            print(f"\n  Result: IDENTICAL recommendations")
        else:
            print(f"\n  Result: DIFFERENT recommendations (learning provides refinement)")

        return {
            'board_name': board_name,
            'time_baseline': time_baseline,
            'time_learning': time_learning,
            'speedup': speedup,
            'max_prob_diff': max_diff,
            'avg_prob_diff': avg_diff,
            'identical': max_diff < 0.001
        }


def run_all_comparisons():
    """Run comparisons on all test boards."""
    print("\n" + "="*80)
    print("SOLVER COMPARISON: ProbabilitySolver vs LearningSolver")
    print("="*80)
    print("\nThis test compares the baseline solver against the learning-enhanced")
    print("solver to measure performance and accuracy improvements.")

    boards = create_test_boards()
    results = []

    for board_name, board in boards.items():
        result = compare_solvers(board_name, board)
        if result:
            results.append(result)

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    if not results:
        print("\n[X] LearningSolver not available - cannot generate summary")
        print("    Install required dependencies or check solver/learning_solver.py")
        return

    print(f"\nTested {len(results)} board(s)\n")

    # Performance summary
    avg_speedup = np.mean([r['speedup'] for r in results])
    print("Performance:")
    print(f"  Average speedup: {avg_speedup:.2f}x")

    if avg_speedup > 1.1:
        print(f"  Result: LearningSolver is FASTER on average")
    elif avg_speedup < 0.9:
        print(f"  Result: LearningSolver is SLOWER on average")
    else:
        print(f"  Result: Similar performance")

    # Accuracy summary
    identical_count = sum(1 for r in results if r['identical'])
    print(f"\nAccuracy:")
    print(f"  Identical results: {identical_count}/{len(results)} boards")

    if identical_count == len(results):
        print(f"  Result: No accuracy improvements (same as baseline)")
        print(f"         Learning features may require training data or pattern history")
    else:
        avg_diff = np.mean([r['max_prob_diff'] for r in results])
        print(f"  Average max difference: {avg_diff:.4f}")
        print(f"  Result: Learning provides probability refinements")

    # Value proposition
    print(f"\n" + "-"*80)
    print("VALUE PROPOSITION OF LEARNINGSOLVER")
    print("-"*80)

    if avg_speedup > 1.1 or identical_count < len(results):
        print("\n[OK] LearningSolver provides value:")
        if avg_speedup > 1.1:
            print(f"     - {avg_speedup:.2f}x faster execution")
        if identical_count < len(results):
            print(f"     - Refined probabilities on {len(results)-identical_count}/{len(results)} boards")
            print(f"     - Pattern recognition active")
    else:
        print("\n[~] LearningSolver currently provides minimal value:")
        print("    - Same accuracy as baseline")
        print("    - Similar or slower performance")
        print("\n    Reasons:")
        print("    1. No training data (fresh instance)")
        print("    2. Test boards don't match learned patterns")
        print("    3. Learning requires gameplay history")
        print("\n    To unlock value:")
        print("    - Play multiple games to build pattern library")
        print("    - Use outcome learning (learn_from_outcome)")
        print("    - Provide pre-trained pattern database")

    # Details table
    print(f"\n" + "-"*80)
    print("DETAILED RESULTS")
    print("-"*80)
    print(f"\n{'Board':<30} {'Baseline':<12} {'Learning':<12} {'Speedup':<10} {'Diff':<10}")
    print("-"*80)
    for r in results:
        print(f"{r['board_name']:<30} {r['time_baseline']:>8.3f} ms  {r['time_learning']:>8.3f} ms  "
              f"{r['speedup']:>6.2f}x    {r['max_prob_diff']:>8.6f}")


def main():
    """Main entry point."""
    print("\n" + "="*80)
    print("MINESWEEPER ANALYZER - SOLVER COMPARISON TEST")
    print("="*80)
    print("\nComparing ProbabilitySolver (baseline) vs LearningSolver (enhanced)")

    try:
        run_all_comparisons()
    except Exception as e:
        print(f"\n[X] Test failed with error: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)


if __name__ == "__main__":
    main()
