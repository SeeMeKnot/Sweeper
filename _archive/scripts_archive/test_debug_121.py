"""
Debug the 1-2-1 pattern to understand why middle tile shows 0%.
"""

import sys
import numpy as np
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from solver.board_state import BoardState, TileState, TileValue
from solver.probability_solver import ProbabilitySolver

# Enable DEBUG logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(levelname)s: %(message)s'
)

def main():
    print("="*70)
    print("DEBUG: 1-2-1 Pattern Analysis")
    print("="*70)
    print("\nBoard layout:")
    print("     1   2   3")
    print("1    1   #   1")
    print("2    2   #   2")
    print("3    1   #   1")
    print()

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

    print("Creating solver...")
    solver = ProbabilitySolver()

    print("\nCalculating probabilities...")
    probabilities = solver.calculate_probabilities(board)

    print("\n" + "="*70)
    print("RESULTS")
    print("="*70)
    print(f"Tile (1,2): {probabilities[0,1]*100:.1f}%")
    print(f"Tile (2,2): {probabilities[1,1]*100:.1f}%")
    print(f"Tile (3,2): {probabilities[2,1]*100:.1f}%")

if __name__ == "__main__":
    main()
