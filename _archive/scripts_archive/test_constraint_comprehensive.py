"""
Comprehensive constraint validation test.

Tests multiple patterns to ensure all constraints are generated and enforced.
"""

import sys
import numpy as np
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from solver.board_state import BoardState, TileState, TileValue
from solver.probability_solver import ProbabilitySolver

# Set logging to INFO to reduce output noise
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)


def test_pattern_1():
    """
    Test pattern 1: Single covered tile with multiple constraints.

         1   2   3
    1    2   2   1   1   #   1
    2                    1   1   1

    Expected: Tile (1,5) = 100% mine
    """
    print("\n" + "="*70)
    print("TEST 1: Single covered tile with multiple constraints")
    print("="*70)

    board = BoardState(rows=2, cols=7)
    board.set_tile(0, 0, TileState.UNCOVERED, 2)
    board.set_tile(0, 1, TileState.UNCOVERED, 2)
    board.set_tile(0, 2, TileState.UNCOVERED, 1)
    board.set_tile(0, 3, TileState.UNCOVERED, 1)
    board.set_tile(0, 4, TileState.COVERED, TileValue.UNKNOWN)  # Test tile
    board.set_tile(0, 5, TileState.UNCOVERED, 1)
    board.set_tile(0, 6, TileState.UNCOVERED, 0)
    board.set_tile(1, 0, TileState.UNCOVERED, 0)
    board.set_tile(1, 1, TileState.UNCOVERED, 0)
    board.set_tile(1, 2, TileState.UNCOVERED, 0)
    board.set_tile(1, 3, TileState.UNCOVERED, 0)
    board.set_tile(1, 4, TileState.UNCOVERED, 1)
    board.set_tile(1, 5, TileState.UNCOVERED, 1)
    board.set_tile(1, 6, TileState.UNCOVERED, 1)

    solver = ProbabilitySolver()
    probabilities = solver.calculate_probabilities(board)

    result = probabilities[0, 4]
    expected = 1.0
    passed = abs(result - expected) < 0.001

    print(f"\nTile (1,5) probability: {result*100:.1f}% (expected {expected*100:.1f}%)")
    print(f"Status: {'PASS' if passed else 'FAIL'}")

    return passed


def test_pattern_2():
    """
    Test pattern 2: Two covered tiles with shared constraints.

         1   2
    1    1   #   #
    2        1   1

    Expected: Both tiles should be 50% (1 mine in 2 tiles)
    """
    print("\n" + "="*70)
    print("TEST 2: Two covered tiles with shared constraints")
    print("="*70)

    board = BoardState(rows=2, cols=3)
    board.set_tile(0, 0, TileState.UNCOVERED, 1)
    board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(0, 2, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(1, 0, TileState.UNCOVERED, 0)
    board.set_tile(1, 1, TileState.UNCOVERED, 1)
    board.set_tile(1, 2, TileState.UNCOVERED, 1)

    solver = ProbabilitySolver()
    probabilities = solver.calculate_probabilities(board)

    result1 = probabilities[0, 1]
    result2 = probabilities[0, 2]
    expected = 0.5

    passed = (abs(result1 - expected) < 0.001 and
              abs(result2 - expected) < 0.001)

    print(f"\nTile (1,2) probability: {result1*100:.1f}% (expected {expected*100:.1f}%)")
    print(f"Tile (1,3) probability: {result2*100:.1f}% (expected {expected*100:.1f}%)")
    print(f"Status: {'PASS' if passed else 'FAIL'}")

    return passed


def test_pattern_3():
    """
    Test pattern 3: Classic 1-2-1 pattern.

         1   2   3
    1    1   #   1
    2    2   #   2
    3    1   #   1

    Expected: All three covered tiles should be 100% mine
    """
    print("\n" + "="*70)
    print("TEST 3: Classic 1-2-1 pattern")
    print("="*70)

    board = BoardState(rows=3, cols=3)
    board.set_tile(0, 0, TileState.UNCOVERED, 1)
    board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(0, 2, TileState.UNCOVERED, 1)
    board.set_tile(1, 0, TileState.UNCOVERED, 2)
    board.set_tile(1, 1, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(1, 2, TileState.UNCOVERED, 2)
    board.set_tile(2, 0, TileState.UNCOVERED, 1)
    board.set_tile(2, 1, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(2, 2, TileState.UNCOVERED, 1)

    solver = ProbabilitySolver()
    probabilities = solver.calculate_probabilities(board)

    result1 = probabilities[0, 1]
    result2 = probabilities[1, 1]
    result3 = probabilities[2, 1]
    expected = 1.0

    passed = (abs(result1 - expected) < 0.001 and
              abs(result2 - expected) < 0.001 and
              abs(result3 - expected) < 0.001)

    print(f"\nTile (1,2) probability: {result1*100:.1f}% (expected {expected*100:.1f}%)")
    print(f"Tile (2,2) probability: {result2*100:.1f}% (expected {expected*100:.1f}%)")
    print(f"Tile (3,2) probability: {result3*100:.1f}% (expected {expected*100:.1f}%)")
    print(f"Status: {'PASS' if passed else 'FAIL'}")

    return passed


def test_pattern_4():
    """
    Test pattern 4: Tile with all neighbors flagged.

         1   2   3
    1    F   1   F
    2    1   .   1
    3    F   1   F

    Expected: No covered tiles, but validation should confirm 1s are satisfied
    """
    print("\n" + "="*70)
    print("TEST 4: Validation with flagged neighbors")
    print("="*70)

    board = BoardState(rows=3, cols=3)
    board.set_tile(0, 0, TileState.FLAGGED, TileValue.MINE)
    board.set_tile(0, 1, TileState.UNCOVERED, 1)
    board.set_tile(0, 2, TileState.FLAGGED, TileValue.MINE)
    board.set_tile(1, 0, TileState.UNCOVERED, 1)
    board.set_tile(1, 1, TileState.UNCOVERED, 0)
    board.set_tile(1, 2, TileState.UNCOVERED, 1)
    board.set_tile(2, 0, TileState.FLAGGED, TileValue.MINE)
    board.set_tile(2, 1, TileState.UNCOVERED, 1)
    board.set_tile(2, 2, TileState.FLAGGED, TileValue.MINE)

    solver = ProbabilitySolver()
    probabilities = solver.calculate_probabilities(board)

    # Should have no covered tiles
    covered_count = np.sum(probabilities >= 0)

    passed = covered_count == 0

    print(f"\nCovered tiles found: {covered_count} (expected 0)")
    print(f"Status: {'PASS' if passed else 'FAIL'}")
    print("Note: Check logs for validation-only constraints")

    return passed


def main():
    print("\n" + "="*70)
    print("COMPREHENSIVE CONSTRAINT VALIDATION TEST SUITE")
    print("="*70)

    tests = [
        ("Single covered tile", test_pattern_1),
        ("Shared constraints", test_pattern_2),
        ("Classic 1-2-1", test_pattern_3),
        ("Flagged validation", test_pattern_4),
    ]

    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"\nERROR in {name}: {e}")
            results.append((name, False))

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} {name}")

    total = len(results)
    passed_count = sum(1 for _, p in results if p)

    print(f"\nTotal: {passed_count}/{total} tests passed")

    if passed_count == total:
        print("\n[OK] All tests passed!")
        return 0
    else:
        print(f"\n[FAIL] {total - passed_count} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
