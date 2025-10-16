"""
learning/utils.py

Utility functions for the learning system.
Includes pattern hashing, board normalization, distance metrics, and helpers.
"""

import hashlib
import numpy as np
import logging
from typing import List, Tuple, Dict, Any, Set, Optional
from dataclasses import dataclass


logger = logging.getLogger(__name__)


@dataclass
class Position:
    """Represents a board position."""
    row: int
    col: int

    def to_tuple(self) -> Tuple[int, int]:
        """Convert to tuple."""
        return (self.row, self.col)

    def __hash__(self):
        """Make hashable."""
        return hash((self.row, self.col))

    def __eq__(self, other):
        """Equality comparison."""
        if isinstance(other, Position):
            return self.row == other.row and self.col == other.col
        return False


def hash_pattern(values: List[int], positions: Optional[List[Tuple[int, int]]] = None) -> str:
    """
    Create a deterministic hash for a pattern.

    Args:
        values: List of tile values
        positions: Optional list of positions (for position-dependent hashing)

    Returns:
        Hexadecimal hash string
    """
    if positions:
        # Normalize positions to relative coordinates
        if not positions:
            pattern_str = ",".join(map(str, values))
        else:
            min_row = min(r for r, c in positions)
            min_col = min(c for r, c in positions)
            relative_positions = [(r - min_row, c - min_col) for r, c in positions]

            # Create string representation
            pattern_parts = [f"{v}@({r},{c})" for v, (r, c) in zip(values, relative_positions)]
            pattern_str = "|".join(pattern_parts)
    else:
        pattern_str = ",".join(map(str, values))

    # Create hash
    hash_obj = hashlib.sha256(pattern_str.encode('utf-8'))
    return hash_obj.hexdigest()[:16]  # Use first 16 chars


def normalize_board_region(
    board_values: np.ndarray,
    center: Tuple[int, int],
    window_size: int = 3
) -> np.ndarray:
    """
    Extract and normalize a region around a center point.

    Args:
        board_values: Full board value array
        center: Center position (row, col)
        window_size: Size of window to extract

    Returns:
        Normalized window array
    """
    rows, cols = board_values.shape
    center_row, center_col = center

    # Calculate window bounds
    half_window = window_size // 2
    start_row = max(0, center_row - half_window)
    end_row = min(rows, center_row + half_window + 1)
    start_col = max(0, center_col - half_window)
    end_col = min(cols, center_col + half_window + 1)

    # Extract region
    region = board_values[start_row:end_row, start_col:end_col].copy()

    # Pad if necessary to maintain window size
    if region.shape != (window_size, window_size):
        padded = np.full((window_size, window_size), -2, dtype=region.dtype)
        row_offset = half_window - (center_row - start_row)
        col_offset = half_window - (center_col - start_col)
        padded[row_offset:row_offset + region.shape[0],
               col_offset:col_offset + region.shape[1]] = region
        region = padded

    return region


def calculate_pattern_distance(pattern1: List[int], pattern2: List[int]) -> float:
    """
    Calculate distance between two patterns.

    Uses normalized Hamming distance.

    Args:
        pattern1: First pattern values
        pattern2: Second pattern values

    Returns:
        Distance value (0.0 = identical, 1.0 = completely different)
    """
    if len(pattern1) != len(pattern2):
        # Different lengths, can't compare directly
        return 1.0

    if not pattern1:
        return 0.0

    # Count differences
    differences = sum(1 for v1, v2 in zip(pattern1, pattern2) if v1 != v2)

    # Normalize to 0-1 range
    return differences / len(pattern1)


def calculate_board_similarity(
    board1: np.ndarray,
    board2: np.ndarray,
    mask: Optional[np.ndarray] = None
) -> float:
    """
    Calculate similarity between two board states.

    Args:
        board1: First board value array
        board2: Second board value array
        mask: Optional mask of positions to compare (True = compare)

    Returns:
        Similarity score (0.0 = completely different, 1.0 = identical)
    """
    if board1.shape != board2.shape:
        return 0.0

    if mask is not None:
        # Only compare masked positions
        board1_masked = board1[mask]
        board2_masked = board2[mask]
    else:
        board1_masked = board1.flatten()
        board2_masked = board2.flatten()

    if len(board1_masked) == 0:
        return 1.0

    # Count matching positions
    matches = np.sum(board1_masked == board2_masked)
    total = len(board1_masked)

    return matches / total


def rotate_pattern(values: List[int], positions: List[Tuple[int, int]]) -> Tuple[List[int], List[Tuple[int, int]]]:
    """
    Rotate pattern 90 degrees clockwise.

    Args:
        values: Pattern values
        positions: Pattern positions

    Returns:
        Tuple of (rotated_values, rotated_positions)
    """
    if not positions:
        return values, positions

    # Find bounding box
    min_row = min(r for r, c in positions)
    max_row = max(r for r, c in positions)
    min_col = min(c for r, c in positions)
    max_col = max(c for r, c in positions)

    # Center of rotation
    center_row = (min_row + max_row) / 2
    center_col = (min_col + max_col) / 2

    # Rotate each position
    rotated_positions = []
    for r, c in positions:
        # Translate to origin
        r_rel = r - center_row
        c_rel = c - center_col

        # Rotate 90 degrees clockwise: (x, y) -> (y, -x)
        r_new = c_rel
        c_new = -r_rel

        # Translate back
        r_final = int(round(r_new + center_row))
        c_final = int(round(c_new + center_col))

        rotated_positions.append((r_final, c_final))

    return values, rotated_positions


def flip_pattern_horizontal(
    values: List[int],
    positions: List[Tuple[int, int]]
) -> Tuple[List[int], List[Tuple[int, int]]]:
    """
    Flip pattern horizontally (mirror left-right).

    Args:
        values: Pattern values
        positions: Pattern positions

    Returns:
        Tuple of (flipped_values, flipped_positions)
    """
    if not positions:
        return values, positions

    # Find center column
    min_col = min(c for r, c in positions)
    max_col = max(c for r, c in positions)
    center_col = (min_col + max_col) / 2

    # Flip each position
    flipped_positions = []
    for r, c in positions:
        c_new = int(round(2 * center_col - c))
        flipped_positions.append((r, c_new))

    return values, flipped_positions


def canonicalize_pattern_positions(positions: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """
    Normalize pattern positions to canonical form.

    Translates pattern so minimum row and column are at (0, 0).

    Args:
        positions: List of positions

    Returns:
        Canonical positions
    """
    if not positions:
        return []

    min_row = min(r for r, c in positions)
    min_col = min(c for r, c in positions)

    canonical = [(r - min_row, c - min_col) for r, c in positions]
    return sorted(canonical)  # Sort for consistency


def get_constraint_key(constraint_type: str, num_variables: int) -> str:
    """
    Generate a key for constraint type storage.

    Args:
        constraint_type: Type of constraint (e.g., "adjacent", "shared")
        num_variables: Number of variables in constraint

    Returns:
        Constraint key string
    """
    return f"{constraint_type}_{num_variables}v"


def merge_constraints(
    constraints: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Merge duplicate or overlapping constraints.

    Args:
        constraints: List of constraint dictionaries

    Returns:
        Merged list of constraints
    """
    # Simple deduplication based on string representation
    unique_constraints = []
    seen = set()

    for constraint in constraints:
        # Create hashable representation
        key_parts = []
        if "center_tile" in constraint:
            key_parts.append(str(constraint["center_tile"]))
        if "number_value" in constraint:
            key_parts.append(str(constraint["number_value"]))
        if "covered_neighbors" in constraint:
            neighbors = tuple(sorted(map(tuple, constraint["covered_neighbors"])))
            key_parts.append(str(neighbors))

        key = "|".join(key_parts)

        if key not in seen:
            seen.add(key)
            unique_constraints.append(constraint)

    return unique_constraints


def calculate_constraint_overlap(
    constraint1: Dict[str, Any],
    constraint2: Dict[str, Any]
) -> int:
    """
    Calculate number of shared variables between constraints.

    Args:
        constraint1: First constraint
        constraint2: Second constraint

    Returns:
        Number of shared covered neighbors
    """
    neighbors1 = set(tuple(n) if isinstance(n, list) else n
                     for n in constraint1.get("covered_neighbors", []))
    neighbors2 = set(tuple(n) if isinstance(n, list) else n
                     for n in constraint2.get("covered_neighbors", []))

    overlap = neighbors1 & neighbors2
    return len(overlap)


def extract_frontier_tiles(
    board_values: np.ndarray,
    board_states: np.ndarray,
    covered_value: int = -2
) -> List[Tuple[int, int]]:
    """
    Extract frontier tiles (covered tiles adjacent to uncovered tiles).

    Args:
        board_values: Board value array
        board_states: Board state array (TileState enum values)
        covered_value: Value representing covered tiles

    Returns:
        List of frontier tile positions
    """
    rows, cols = board_values.shape
    frontier = []

    for r in range(rows):
        for c in range(cols):
            # Skip if not covered
            if board_values[r, c] != covered_value:
                continue

            # Check if adjacent to any uncovered tile
            is_frontier = False
            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    if dr == 0 and dc == 0:
                        continue

                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols:
                        if board_values[nr, nc] >= 0:  # Uncovered tile
                            is_frontier = True
                            break
                if is_frontier:
                    break

            if is_frontier:
                frontier.append((r, c))

    return frontier


def validate_pattern_structure(pattern_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validate pattern data structure.

    Args:
        pattern_data: Pattern dictionary to validate

    Returns:
        Tuple of (is_valid, list of errors)
    """
    errors = []

    # Check required fields
    required_fields = [
        "pattern_id",
        "canonical_form",
        "confidence"
    ]

    for field in required_fields:
        if field not in pattern_data:
            errors.append(f"Missing required field: {field}")

    # Validate confidence range
    if "confidence" in pattern_data:
        confidence = pattern_data["confidence"]
        if not isinstance(confidence, (int, float)):
            errors.append("Confidence must be numeric")
        elif not 0.0 <= confidence <= 1.0:
            errors.append(f"Confidence out of range: {confidence}")

    # Validate relative tiles
    for field in ["safe_tiles_relative", "mine_tiles_relative"]:
        if field in pattern_data:
            tiles = pattern_data[field]
            if not isinstance(tiles, list):
                errors.append(f"{field} must be a list")
            else:
                for i, tile in enumerate(tiles):
                    if not isinstance(tile, dict):
                        errors.append(f"{field}[{i}] must be a dict")
                    elif "dr" not in tile or "dc" not in tile:
                        errors.append(f"{field}[{i}] missing dr/dc")

    is_valid = len(errors) == 0
    return is_valid, errors


def exponential_moving_average(
    current_value: float,
    new_value: float,
    alpha: float = 0.1
) -> float:
    """
    Calculate exponential moving average.

    Args:
        current_value: Current EMA value
        new_value: New observation
        alpha: Smoothing factor (0 < alpha <= 1)

    Returns:
        Updated EMA value
    """
    return alpha * new_value + (1 - alpha) * current_value


def calculate_confidence_interval(
    success_rate: float,
    sample_size: int,
    confidence_level: float = 0.95
) -> Tuple[float, float]:
    """
    Calculate confidence interval for success rate.

    Uses Wilson score interval (better for small samples).

    Args:
        success_rate: Observed success rate (0.0 - 1.0)
        sample_size: Number of samples
        confidence_level: Confidence level (default 0.95 for 95%)

    Returns:
        Tuple of (lower_bound, upper_bound)
    """
    if sample_size == 0:
        return (0.0, 1.0)

    # Z-score for confidence level (approximation)
    z = 1.96 if confidence_level >= 0.95 else 1.645

    # Wilson score interval
    denominator = 1 + z**2 / sample_size
    center = (success_rate + z**2 / (2 * sample_size)) / denominator
    margin = z * np.sqrt(success_rate * (1 - success_rate) / sample_size +
                         z**2 / (4 * sample_size**2)) / denominator

    lower = max(0.0, center - margin)
    upper = min(1.0, center + margin)

    return (lower, upper)


def format_pattern_summary(pattern: Dict[str, Any]) -> str:
    """
    Format pattern as human-readable summary.

    Args:
        pattern: Pattern dictionary

    Returns:
        Formatted string
    """
    parts = [
        f"Pattern: {pattern.get('pattern_id', 'unknown')}",
        f"Form: {pattern.get('canonical_form', 'N/A')}",
        f"Confidence: {pattern.get('confidence', 0.0):.2%}",
        f"Occurrences: {pattern.get('occurrences', 0)}"
    ]

    if "safe_tiles_relative" in pattern:
        parts.append(f"Safe tiles: {len(pattern['safe_tiles_relative'])}")

    if "mine_tiles_relative" in pattern:
        parts.append(f"Mine tiles: {len(pattern['mine_tiles_relative'])}")

    return " | ".join(parts)


def serialize_board_state(
    board_values: np.ndarray,
    board_states: np.ndarray
) -> Dict[str, Any]:
    """
    Serialize board state to JSON-compatible format.

    Args:
        board_values: Board value array
        board_states: Board state array

    Returns:
        Dictionary representation
    """
    rows, cols = board_values.shape

    tiles = []
    for r in range(rows):
        for c in range(cols):
            tiles.append({
                "row": r,
                "col": c,
                "value": int(board_values[r, c]),
                "state": str(board_states[r, c].value) if hasattr(board_states[r, c], 'value') else str(board_states[r, c])
            })

    return {
        "rows": rows,
        "cols": cols,
        "tiles": tiles
    }


def deserialize_board_state(
    data: Dict[str, Any]
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Deserialize board state from JSON format.

    Args:
        data: Dictionary representation

    Returns:
        Tuple of (board_values, board_states)
    """
    rows = data["rows"]
    cols = data["cols"]

    board_values = np.full((rows, cols), -2, dtype=int)
    board_states = np.full((rows, cols), "covered", dtype=object)

    for tile in data["tiles"]:
        r = tile["row"]
        c = tile["col"]
        board_values[r, c] = tile["value"]
        board_states[r, c] = tile["state"]

    return board_values, board_states
