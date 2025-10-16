"""
Probability solver for Minesweeper.

Calculates mine probabilities using constraint satisfaction.

Enhanced with Google OR-Tools CP-SAT solver for accurate handling
of large constraint regions (>15 tiles).
"""

import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Dict, Set, Optional
import logging

from solver.board_state import BoardState, TileState, TileValue
from solver.constraint_solver import ConstraintSolver
from utils.tracking import TrackedOperation

# Import OR-Tools solver (optional dependency)
try:
    from solver.ortools_solver import ORToolsSolver
    ORTOOLS_AVAILABLE = True
except ImportError:
    ORTOOLS_AVAILABLE = False
    ORToolsSolver = None


@dataclass
class Constraint:
    """Represents a constraint from a numbered tile."""
    center: Tuple[int, int]  # Position of numbered tile
    number: int  # The number on the tile
    covered_neighbors: List[Tuple[int, int]]  # Covered tiles around it
    flagged_count: int  # Already flagged neighbors


class ProbabilitySolver:
    """
    Calculates mine probabilities for minesweeper boards.

    Uses hybrid approach:
    - Small regions (≤15 tiles): Fast brute-force enumeration
    - Large regions (>15 tiles): OR-Tools CP-SAT solver (if available)
    - Fallback: 0.5 approximation if OR-Tools unavailable
    """

    def __init__(self, use_ortools: bool = True, ortools_threshold: int = 15):
        """
        Initialize probability solver.

        Args:
            use_ortools: Whether to use OR-Tools for large regions
            ortools_threshold: Minimum tiles to trigger OR-Tools (default: 15)
        """
        self.logger = logging.getLogger(__name__)
        self.constraint_solver = ConstraintSolver()
        self.use_ortools = use_ortools and ORTOOLS_AVAILABLE
        self.ortools_threshold = ortools_threshold

        # Initialize OR-Tools solver if available
        self.ortools_solver: Optional[ORToolsSolver] = None
        if self.use_ortools:
            try:
                self.ortools_solver = ORToolsSolver(max_solutions=10000)
                if self.ortools_solver.is_available():
                    self.logger.info(
                        f"OR-Tools solver enabled for regions >{ortools_threshold} tiles"
                    )
                else:
                    self.use_ortools = False
                    self.logger.warning("OR-Tools solver unavailable")
            except Exception as e:
                self.logger.warning(f"Failed to initialize OR-Tools: {e}")
                self.use_ortools = False

        if not self.use_ortools:
            self.logger.info(
                f"Using brute-force enumeration (≤{ortools_threshold} tiles) "
                "with 0.5 approximation for larger regions"
            )

    def calculate_probabilities(self, board: BoardState) -> np.ndarray:
        """
        Calculate mine probability for each tile.

        Args:
            board: Current board state

        Returns:
            2D array of probabilities (0.0 to 1.0), -1 for uncovered tiles
        """
        with TrackedOperation("probability-solver", "Calculating mine probabilities") as tracker:
            probabilities = np.full((board.rows, board.cols), -1.0, dtype=float)

            try:
                tracker.update("Finding constraint regions...")

                # Find all constraints
                constraints = self.find_constraints(board)

                if not constraints:
                    self.logger.info("No constraints found")
                    tracker.update("No constraints found, using uniform probabilities...")
                    # Return uniform probability for all covered tiles
                    for row in range(board.rows):
                        for col in range(board.cols):
                            if board.states[row, col] == TileState.COVERED:
                                probabilities[row, col] = 0.5
                    tracker.complete("Probability calculation complete: uniform distribution")
                    return probabilities

                self.logger.info(f"Found {len(constraints)} constraints")
                tracker.update(f"Found {len(constraints)} constraints, checking for trivial moves...")

                # Check for trivial moves first
                trivial_moves = self.get_trivial_moves(board)

                if trivial_moves:
                    self.logger.info(f"Found {len(trivial_moves)} trivial moves")
                    tracker.update(f"Found {len(trivial_moves)} trivial moves, marking safe/mine tiles...")
                    for row, col, move_type in trivial_moves:
                        if move_type == "safe":
                            probabilities[row, col] = 0.0
                        elif move_type == "mine":
                            probabilities[row, col] = 1.0

                tracker.update(f"Solving {len(constraints)} constraint equations...")

                # Solve constraints for non-trivial tiles
                constraint_probs = self.solve_constraints(constraints)

                # Update probabilities
                for pos, prob in constraint_probs.items():
                    row, col = pos
                    probabilities[row, col] = prob

                # Set default probability for remaining covered tiles
                for row in range(board.rows):
                    for col in range(board.cols):
                        if board.states[row, col] == TileState.COVERED:
                            if probabilities[row, col] < 0:
                                probabilities[row, col] = 0.5

                safe_tiles = np.sum(probabilities == 0.0)
                mine_tiles = np.sum(probabilities == 1.0)
                tracker.complete(f"Probabilities calculated: {safe_tiles} safe, {mine_tiles} mines")

            except Exception as e:
                self.logger.error(f"Probability calculation failed: {e}", exc_info=True)

            return probabilities

    def find_constraints(self, board: BoardState) -> List[Constraint]:
        """
        Find all constraint regions in the board.

        Args:
            board: Current board state

        Returns:
            List of constraints
        """
        constraints = []

        self.logger.debug("\n=== CONSTRAINT GENERATION AUDIT ===")
        numbered_tiles_found = 0
        constraints_created = 0
        skipped_tiles = []

        for row in range(board.rows):
            for col in range(board.cols):
                state, value = board.get_tile(row, col)

                # Only consider uncovered numbered tiles
                if state != TileState.UNCOVERED:
                    continue

                if value <= 0 or value > 8:
                    continue

                numbered_tiles_found += 1

                # Get covered neighbors (unknown tiles)
                covered_neighbors = board.get_covered_neighbors(row, col)

                # Count already flagged neighbors
                flagged_count = board.count_flagged_neighbors(row, col)

                # Calculate remaining mines needed
                remaining_mines = value - flagged_count

                # IMPORTANT: Create constraint even if no covered neighbors!
                # Constraints with no unknowns still provide validation:
                # - They verify that flagged_count == tile_value
                # - They help detect invalid board states
                # - They may influence adjacent constraints in CSP solving

                # Create constraint
                constraint = Constraint(
                    center=(row, col),
                    number=value,
                    covered_neighbors=covered_neighbors,
                    flagged_count=flagged_count
                )

                constraints.append(constraint)
                constraints_created += 1

                # Debug output for this constraint
                self.logger.debug(
                    f"Constraint #{constraints_created}: Tile ({row+1},{col+1}) value={value}, "
                    f"flagged={flagged_count}, covered_unknowns={len(covered_neighbors)}, "
                    f"remaining_mines={remaining_mines}"
                )
                if covered_neighbors:
                    neighbor_str = ", ".join(f"({r+1},{c+1})" for r, c in covered_neighbors)
                    self.logger.debug(f"  Affects tiles: {neighbor_str}")
                    self.logger.debug(f"  Constraint: Exactly {remaining_mines} mines in these {len(covered_neighbors)} tiles")
                else:
                    self.logger.debug(f"  No unknown neighbors (validation-only constraint)")
                    if flagged_count != value:
                        self.logger.warning(
                            f"  INVALID STATE: Tile expects {value} mines but has {flagged_count} flags!"
                        )

        self.logger.debug(f"\n=== CONSTRAINT SUMMARY ===")
        self.logger.debug(f"Numbered tiles found: {numbered_tiles_found}")
        self.logger.debug(f"Constraints created: {constraints_created}")
        self.logger.debug(f"Constraints with unknowns: {sum(1 for c in constraints if c.covered_neighbors)}")
        self.logger.debug(f"Validation-only constraints: {sum(1 for c in constraints if not c.covered_neighbors)}")

        return constraints

    def solve_constraints(self, constraints: List[Constraint]) -> Dict[Tuple[int, int], float]:
        """
        Solve constraints and calculate probabilities.

        Args:
            constraints: List of constraints

        Returns:
            Dictionary mapping positions to probabilities
        """
        # Collect all covered tiles involved in constraints
        all_covered = set()
        for constraint in constraints:
            all_covered.update(constraint.covered_neighbors)

        # Initialize probability counters
        mine_counts = {pos: 0 for pos in all_covered}
        total_configs = 0

        # Partition into independent regions (optimization)
        regions = self.partition_regions(constraints)

        self.logger.info(f"Partitioned into {len(regions)} independent regions")

        # For now, simple enumeration approach
        # TODO: Implement more sophisticated CSP solver
        for region in regions:
            region_probs = self._solve_region(region)

            for pos, prob in region_probs.items():
                mine_counts[pos] = prob

        return mine_counts

    def _solve_region(self, constraints: List[Constraint]) -> Dict[Tuple[int, int], float]:
        """
        Solve a single constraint region.

        Uses hybrid approach:
        - Small regions (≤threshold): Brute-force enumeration (fast)
        - Large regions (>threshold): OR-Tools CP-SAT (accurate)
        - Fallback: 0.5 approximation if OR-Tools unavailable

        Args:
            constraints: Constraints in this region

        Returns:
            Dictionary of probabilities
        """
        # Collect tiles in this region
        tiles = set()
        for constraint in constraints:
            tiles.update(constraint.covered_neighbors)

        tiles = list(tiles)
        n_tiles = len(tiles)

        if n_tiles == 0:
            return {}

        # For small regions, use fast brute-force enumeration
        if n_tiles <= self.ortools_threshold:
            self.logger.debug(f"Using brute-force for small region ({n_tiles} tiles)")
            return self._enumerate_solutions(constraints, tiles)

        # For large regions, try OR-Tools
        if self.use_ortools and self.ortools_solver:
            self.logger.info(
                f"Using OR-Tools CP-SAT for large region ({n_tiles} tiles, "
                f"{len(constraints)} constraints)"
            )
            try:
                return self.ortools_solver.solve_region(constraints, tiles)
            except Exception as e:
                self.logger.error(f"OR-Tools failed, using approximation: {e}")
                return {tile: 0.5 for tile in tiles}
        else:
            # Fallback: use approximation
            self.logger.warning(
                f"Region too large ({n_tiles} tiles) and OR-Tools unavailable, "
                "using 0.5 approximation"
            )
            return {tile: 0.5 for tile in tiles}

    def _enumerate_solutions(
        self,
        constraints: List[Constraint],
        tiles: List[Tuple[int, int]]
    ) -> Dict[Tuple[int, int], float]:
        """
        Enumerate all valid mine configurations.

        Args:
            constraints: Constraints to satisfy
            tiles: Tiles to consider

        Returns:
            Probability for each tile
        """
        n_tiles = len(tiles)
        mine_counts = {tile: 0 for tile in tiles}
        valid_configs = 0

        self.logger.debug(f"\n=== ENUMERATING CONFIGURATIONS ===")
        self.logger.debug(f"Testing {2**n_tiles} possible configurations for {n_tiles} tiles")
        self.logger.debug(f"Tiles: {[f'({r+1},{c+1})' for r, c in tiles]}")
        self.logger.debug(f"Enforcing {len(constraints)} constraints")

        # Try all possible configurations (2^n)
        tested_configs = 0
        for config in range(2 ** n_tiles):
            tested_configs += 1
            # Create mine placement
            mines = set()
            for i in range(n_tiles):
                if (config >> i) & 1:
                    mines.add(tiles[i])

            # Check if configuration satisfies all constraints
            if self._is_valid_configuration(constraints, mines):
                valid_configs += 1
                for mine_pos in mines:
                    mine_counts[mine_pos] += 1

                # Log first few valid configurations for debugging
                if valid_configs <= 3:
                    mine_str = ", ".join(f"({r+1},{c+1})" for r, c in sorted(mines))
                    self.logger.debug(f"  Valid config #{valid_configs}: Mines at [{mine_str}]")

        self.logger.debug(f"\n=== ENUMERATION RESULTS ===")
        self.logger.debug(f"Configurations tested: {tested_configs}")
        self.logger.debug(f"Valid configurations found: {valid_configs}")

        # Calculate probabilities
        if valid_configs == 0:
            self.logger.warning("No valid configuration found! Using uniform 0.5 probability")
            # No valid configuration found, return uniform
            return {tile: 0.5 for tile in tiles}

        probabilities = {
            tile: count / valid_configs
            for tile, count in mine_counts.items()
        }

        # Log probabilities
        self.logger.debug("Calculated probabilities:")
        for tile, prob in sorted(probabilities.items()):
            row, col = tile
            percentage = prob * 100
            self.logger.debug(f"  Tile ({row+1},{col+1}): {percentage:.1f}% mine ({mine_counts[tile]}/{valid_configs} configs)")

        return probabilities

    def _is_valid_configuration(
        self,
        constraints: List[Constraint],
        mines: Set[Tuple[int, int]],
        debug: bool = False
    ) -> bool:
        """
        Check if mine configuration satisfies all constraints.

        Args:
            constraints: Constraints to check
            mines: Set of mine positions
            debug: Enable detailed constraint checking logs

        Returns:
            True if configuration is valid
        """
        for i, constraint in enumerate(constraints):
            # Count mines in covered neighbors
            mine_count = sum(
                1 for pos in constraint.covered_neighbors
                if pos in mines
            )

            # Add already flagged mines
            total_mines = mine_count + constraint.flagged_count

            # Check if constraint is satisfied
            if total_mines != constraint.number:
                if debug:
                    row, col = constraint.center
                    mines_in_neighbors = [f"({r+1},{c+1})" for r, c in constraint.covered_neighbors if (r, c) in mines]
                    self.logger.debug(
                        f"    Constraint #{i+1} VIOLATED: Tile ({row+1},{col+1}) expects {constraint.number} mines, "
                        f"found {total_mines} ({mine_count} in unknowns + {constraint.flagged_count} flagged)"
                    )
                    if mines_in_neighbors:
                        self.logger.debug(f"      Mines in unknown neighbors: {', '.join(mines_in_neighbors)}")
                return False

        return True

    def get_trivial_moves(self, board: BoardState) -> List[Tuple[int, int, str]]:
        """
        Find obvious safe or mine tiles.

        Args:
            board: Current board state

        Returns:
            List of (row, col, "safe"/"mine") tuples
        """
        moves = []

        for row in range(board.rows):
            for col in range(board.cols):
                state, value = board.get_tile(row, col)

                # Only consider uncovered numbered tiles
                if state != TileState.UNCOVERED:
                    continue

                if value <= 0 or value > 8:
                    continue

                covered_neighbors = board.get_covered_neighbors(row, col)
                flagged_count = board.count_flagged_neighbors(row, col)

                remaining_mines = value - flagged_count

                # All remaining covered neighbors are mines
                if remaining_mines == len(covered_neighbors):
                    for n_row, n_col in covered_neighbors:
                        moves.append((n_row, n_col, "mine"))

                # All mines are already flagged, remaining are safe
                elif remaining_mines == 0:
                    for n_row, n_col in covered_neighbors:
                        moves.append((n_row, n_col, "safe"))

        return moves

    def partition_regions(self, constraints: List[Constraint]) -> List[List[Constraint]]:
        """
        Partition constraints into independent regions.

        Args:
            constraints: All constraints

        Returns:
            List of constraint groups
        """
        if not constraints:
            return []

        # Build adjacency graph
        graph = {i: set() for i in range(len(constraints))}

        for i, c1 in enumerate(constraints):
            tiles1 = set(c1.covered_neighbors)
            for j, c2 in enumerate(constraints):
                if i >= j:
                    continue
                tiles2 = set(c2.covered_neighbors)

                # Check if constraints share tiles
                if tiles1 & tiles2:
                    graph[i].add(j)
                    graph[j].add(i)

        # Find connected components
        visited = set()
        regions = []

        for i in range(len(constraints)):
            if i in visited:
                continue

            # BFS to find component
            component = []
            queue = [i]
            visited.add(i)

            while queue:
                node = queue.pop(0)
                component.append(constraints[node])

                for neighbor in graph[node]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        queue.append(neighbor)

            regions.append(component)

        return regions
