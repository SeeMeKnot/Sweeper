"""
Constraint Satisfaction Problem (CSP) solver.

General-purpose CSP solver for minesweeper constraints.
"""

import logging
from typing import List, Dict, Set, Tuple, Any


class ConstraintSolver:
    """Solves constraint satisfaction problems."""

    def __init__(self):
        """Initialize constraint solver."""
        self.logger = logging.getLogger(__name__)

    def solve(
        self,
        variables: List[Any],
        domains: Dict[Any, List[Any]],
        constraints: List[callable]
    ) -> List[Dict[Any, Any]]:
        """
        Solve CSP and return all valid solutions.

        Args:
            variables: List of variables
            domains: Dictionary mapping variables to their possible values
            constraints: List of constraint functions

        Returns:
            List of valid assignments
        """
        solutions = []
        assignment = {}

        self._backtrack(
            variables,
            domains,
            constraints,
            assignment,
            solutions,
            max_solutions=10000
        )

        return solutions

    def _backtrack(
        self,
        variables: List[Any],
        domains: Dict[Any, List[Any]],
        constraints: List[callable],
        assignment: Dict[Any, Any],
        solutions: List[Dict[Any, Any]],
        max_solutions: int = 10000
    ):
        """
        Backtracking search for CSP solutions.

        Args:
            variables: Remaining variables to assign
            domains: Variable domains
            constraints: Constraint functions
            assignment: Current partial assignment
            solutions: List to accumulate solutions
            max_solutions: Maximum number of solutions to find
        """
        # Stop if we have enough solutions
        if len(solutions) >= max_solutions:
            return

        # Check if assignment is complete
        if len(assignment) == len(variables):
            # Check all constraints
            if all(constraint(assignment) for constraint in constraints):
                solutions.append(assignment.copy())
            return

        # Select next variable (simple ordering for now)
        var = None
        for v in variables:
            if v not in assignment:
                var = v
                break

        if var is None:
            return

        # Try each value in domain
        for value in domains[var]:
            assignment[var] = value

            # Check if assignment is consistent
            if self._is_consistent(assignment, constraints):
                self._backtrack(
                    variables,
                    domains,
                    constraints,
                    assignment,
                    solutions,
                    max_solutions
                )

            del assignment[var]

    def _is_consistent(
        self,
        assignment: Dict[Any, Any],
        constraints: List[callable]
    ) -> bool:
        """
        Check if partial assignment is consistent with constraints.

        Args:
            assignment: Current partial assignment
            constraints: Constraint functions

        Returns:
            True if consistent
        """
        # Only check constraints that involve only assigned variables
        for constraint in constraints:
            # Try to evaluate constraint
            try:
                if not constraint(assignment):
                    return False
            except KeyError:
                # Constraint involves unassigned variable, skip
                continue

        return True

    def enumerate_solutions(
        self,
        n_vars: int,
        constraint_func: callable,
        max_solutions: int = 10000
    ) -> List[Set[int]]:
        """
        Enumerate all valid binary solutions.

        Args:
            n_vars: Number of variables
            constraint_func: Function that checks if configuration is valid
            max_solutions: Maximum solutions to find

        Returns:
            List of valid configurations (sets of indices that are True)
        """
        solutions = []

        # Try all 2^n configurations
        for config in range(2 ** n_vars):
            if len(solutions) >= max_solutions:
                break

            # Convert to set of True indices
            true_vars = set()
            for i in range(n_vars):
                if (config >> i) & 1:
                    true_vars.add(i)

            # Check constraint
            if constraint_func(true_vars):
                solutions.append(true_vars)

        return solutions
