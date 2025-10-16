"""
Test constraint generation and validation for specific Minesweeper pattern.

Test case:
     a   b   c   d   e   f
1    2   2   1   1   g   1
2                    1   1   1

Expected solution:
- a=Mine, b=Mine (to satisfy the "2" at position 1,1)
- c=Safe, d=Safe (to satisfy the "1" at positions 1,3 and 1,4)
- e=Safe (to satisfy the "1" at 1,4)
- f=Safe (to satisfy the "1" at 1,6 and 2,6)
- g=Mine (to satisfy the "1" at 1,6, 2,5, 2,6, 2,7)

Current bug: g shows 50% probability (should be 100%)
Root cause: Constraint from tile (1,4) value=1 may not be enforcing properly
"""

import sys
import numpy as np
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from solver.board_state import BoardState, TileState, TileValue
from solver.probability_solver import ProbabilitySolver

# Enable debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(levelname)s: %(message)s'
)

def create_test_board():
    """
    Create the test board pattern.

    Board layout (using 0-indexed internally):
         0   1   2   3   4   5
    0    2   2   1   1   #   1
    1    .   .   .   .   1   1   1

    Legend:
    - Numbers (2,2,1,1,1,1,1,1) = UNCOVERED tiles with values
    - # = COVERED tile (unknown)
    - . = EMPTY uncovered tiles (value 0)
    """
    board = BoardState(rows=2, cols=7)

    # Row 0: 2, 2, 1, 1, COVERED, 1, .
    board.set_tile(0, 0, TileState.UNCOVERED, 2)  # a neighbors
    board.set_tile(0, 1, TileState.UNCOVERED, 2)  # b neighbors
    board.set_tile(0, 2, TileState.UNCOVERED, 1)  # c neighbors
    board.set_tile(0, 3, TileState.UNCOVERED, 1)  # d neighbors
    board.set_tile(0, 4, TileState.COVERED, TileValue.UNKNOWN)  # g - the tile we're testing
    board.set_tile(0, 5, TileState.UNCOVERED, 1)  # f neighbors
    board.set_tile(0, 6, TileState.UNCOVERED, 0)  # empty

    # Row 1: ., ., ., ., 1, 1, 1
    board.set_tile(1, 0, TileState.UNCOVERED, 0)  # empty
    board.set_tile(1, 1, TileState.UNCOVERED, 0)  # empty
    board.set_tile(1, 2, TileState.UNCOVERED, 0)  # empty
    board.set_tile(1, 3, TileState.UNCOVERED, 0)  # empty
    board.set_tile(1, 4, TileState.UNCOVERED, 1)
    board.set_tile(1, 5, TileState.UNCOVERED, 1)
    board.set_tile(1, 6, TileState.UNCOVERED, 1)

    return board


def main():
    print("="*70)
    print("CONSTRAINT AUDIT TEST")
    print("="*70)
    print()
    print("Test pattern:")
    print("     1   2   3   4   5   6   7")
    print("1    2   2   1   1   #   1   .")
    print("2    .   .   .   .   1   1   1")
    print()
    print("Expected solution: Tile (1,5) should be 100% mine")
    print("="*70)
    print()

    # Create test board
    board = create_test_board()

    # Print board state
    print("Board state:")
    print(board.to_string())
    print()

    # Create solver with debug logging
    solver = ProbabilitySolver()

    print("="*70)
    print("RUNNING PROBABILITY CALCULATION")
    print("="*70)
    print()

    # Calculate probabilities
    probabilities = solver.calculate_probabilities(board)

    print()
    print("="*70)
    print("FINAL RESULTS")
    print("="*70)
    print()

    # Display results for covered tiles
    for row in range(board.rows):
        for col in range(board.cols):
            if board.states[row, col] == TileState.COVERED:
                prob = probabilities[row, col]
                percentage = prob * 100
                status = "CORRECT" if prob == 1.0 else "INCORRECT"
                print(f"Tile ({row+1},{col+1}): {percentage:.1f}% mine - {status}")

    print()

    # Check if test passed
    g_prob = probabilities[0, 4]  # Tile (1,5) in 1-indexed
    if abs(g_prob - 1.0) < 0.001:
        print("[OK] TEST PASSED: Tile (1,5) correctly identified as 100% mine")
        return 0
    else:
        print(f"[FAIL] TEST FAILED: Tile (1,5) shows {g_prob*100:.1f}% mine (expected 100%)")
        print()
        print("DIAGNOSIS:")
        print("- Check if all numbered tiles generated constraints")
        print("- Verify constraint from tile (1,4) exists and affects tile (1,5)")
        print("- Confirm constraint validation is testing ALL constraints")
        return 1


if __name__ == "__main__":
    sys.exit(main())
