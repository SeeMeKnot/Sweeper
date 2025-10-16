"""
Board state representation for Minesweeper.

Stores and manages the current state of the minesweeper board.
"""

import numpy as np
from enum import Enum
from typing import List, Tuple, Optional
import logging


class TileState(Enum):
    """Possible states of a tile."""
    COVERED = "covered"
    UNCOVERED = "uncovered"
    FLAGGED = "flagged"
    MINE = "mine"
    EXPLODED = "exploded"


class TileValue:
    """Possible values of a tile."""
    UNKNOWN = -2
    MINE = -1
    EMPTY = 0
    # 1-8 are the numbers


class BoardState:
    """Represents the complete state of a minesweeper board."""

    def __init__(self, rows: int, cols: int):
        """
        Initialize board state.

        Args:
            rows: Number of rows
            cols: Number of columns
        """
        self.rows = rows
        self.cols = cols
        self.logger = logging.getLogger(__name__)

        # Initialize grids
        self.grid = np.full((rows, cols), TileValue.UNKNOWN, dtype=int)
        self.states = np.full((rows, cols), TileState.COVERED, dtype=object)
        self.probabilities = np.zeros((rows, cols), dtype=float)

    def get_tile(self, row: int, col: int) -> Tuple[TileState, int]:
        """
        Get tile state and value.

        Args:
            row: Row index
            col: Column index

        Returns:
            Tuple of (state, value)
        """
        if not self.is_valid_position(row, col):
            raise ValueError(f"Invalid position: ({row}, {col})")

        return self.states[row, col], self.grid[row, col]

    def set_tile(self, row: int, col: int, state: TileState, value: int):
        """
        Set tile state and value.

        Args:
            row: Row index
            col: Column index
            state: Tile state
            value: Tile value (-2 to 8)
        """
        if not self.is_valid_position(row, col):
            raise ValueError(f"Invalid position: ({row}, {col})")

        self.states[row, col] = state
        self.grid[row, col] = value

    def get_neighbors(self, row: int, col: int) -> List[Tuple[int, int]]:
        """
        Get all valid neighbor positions.

        Args:
            row: Row index
            col: Column index

        Returns:
            List of (row, col) tuples for valid neighbors
        """
        neighbors = []

        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue

                new_row = row + dr
                new_col = col + dc

                if self.is_valid_position(new_row, new_col):
                    neighbors.append((new_row, new_col))

        return neighbors

    def is_valid_position(self, row: int, col: int) -> bool:
        """
        Check if position is within board bounds.

        Args:
            row: Row index
            col: Column index

        Returns:
            True if position is valid
        """
        return 0 <= row < self.rows and 0 <= col < self.cols

    def count_covered_neighbors(self, row: int, col: int) -> int:
        """
        Count covered tiles around a position.

        Args:
            row: Row index
            col: Column index

        Returns:
            Number of covered neighbors
        """
        neighbors = self.get_neighbors(row, col)
        count = 0

        for n_row, n_col in neighbors:
            if self.states[n_row, n_col] == TileState.COVERED:
                count += 1

        return count

    def count_flagged_neighbors(self, row: int, col: int) -> int:
        """
        Count flagged tiles around a position.

        Args:
            row: Row index
            col: Column index

        Returns:
            Number of flagged neighbors
        """
        neighbors = self.get_neighbors(row, col)
        count = 0

        for n_row, n_col in neighbors:
            if self.states[n_row, n_col] == TileState.FLAGGED:
                count += 1

        return count

    def get_covered_neighbors(self, row: int, col: int) -> List[Tuple[int, int]]:
        """
        Get all covered neighbor positions.

        Args:
            row: Row index
            col: Column index

        Returns:
            List of covered neighbor positions
        """
        neighbors = self.get_neighbors(row, col)
        covered = []

        for n_row, n_col in neighbors:
            if self.states[n_row, n_col] == TileState.COVERED:
                covered.append((n_row, n_col))

        return covered

    def to_string(self) -> str:
        """
        Convert board to human-readable string.

        Returns:
            String representation of board
        """
        lines = []
        lines.append(f"Board: {self.rows}x{self.cols}")
        lines.append("")

        # Header (columns start at 1)
        header = "   " + "".join(f"{c:3d}" for c in range(1, self.cols + 1))
        lines.append(header)
        lines.append("   " + "---" * self.cols)

        # Rows (rows start at 1)
        for row in range(self.rows):
            row_str = f"{row + 1:2d} |"
            for col in range(self.cols):
                state = self.states[row, col]
                value = self.grid[row, col]

                if state == TileState.COVERED:
                    cell = " # "
                elif state == TileState.FLAGGED:
                    cell = " F "
                elif state == TileState.MINE:
                    cell = " * "
                elif value == TileValue.UNKNOWN:
                    cell = " ? "
                elif value == TileValue.EMPTY:
                    cell = " . "
                else:
                    cell = f" {value} "

                row_str += cell

            lines.append(row_str)

        return "\n".join(lines)

    def get_statistics(self) -> dict:
        """
        Get board statistics.

        Returns:
            Dictionary with statistics
        """
        total_tiles = self.rows * self.cols
        covered = np.sum(self.states == TileState.COVERED)
        uncovered = np.sum(self.states == TileState.UNCOVERED)
        flagged = np.sum(self.states == TileState.FLAGGED)

        return {
            'total_tiles': total_tiles,
            'covered': covered,
            'uncovered': uncovered,
            'flagged': flagged,
            'progress': (uncovered / total_tiles) * 100
        }
