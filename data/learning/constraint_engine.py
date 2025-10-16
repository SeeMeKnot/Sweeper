"""
learning/constraint_engine.py

Constraint Learning Engine for Minesweeper.

Learns weights for different constraint types, tracks reliability scores,
identifies predictive constraints, and scores mine configurations based on
learned patterns.
"""

import numpy as np
import logging
from typing import List, Dict, Set, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
from datetime import datetime

from solver.board_state import BoardState, TileState


@dataclass
class ConstraintInfo:
    """Detailed information about a single constraint."""
    constraint_id: str
    center: Tuple[int, int]
    number: int
    covered_neighbors: List[Tuple[int, int]]
    flagged_count: int
    constraint_type: str  # e.g., "trivial_safe", "trivial_mine", "single_tile", "multi_tile"
    complexity: int  # Number of unknown tiles involved

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "constraint_id": self.constraint_id,
            "center": self.center,
            "number": self.number,
            "covered_neighbors": self.covered_neighbors,
            "flagged_count": self.flagged_count,
            "constraint_type": self.constraint_type,
            "complexity": self.complexity
        }


@dataclass
class ConstraintOutcome:
    """Outcome of a constraint-based prediction."""
    constraint_id: str
    constraint_type: str
    predicted_positions: List[Tuple[int, int]]
    predicted_probabilities: Dict[Tuple[int, int], float]
    actual_mines: Set[Tuple[int, int]]
    was_correct: bool
    confidence: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ConstraintTypeStats:
    """Statistics for a constraint type."""
    constraint_type: str
    total_predictions: int = 0
    correct_predictions: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    success_rate: float = 0.0
    reliability_score: float = 1.0
    weight: float = 1.0
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())

    def update_success_rate(self) -> None:
        """Recalculate success rate from counts."""
        if self.total_predictions > 0:
            self.success_rate = self.correct_predictions / self.total_predictions
        else:
            self.success_rate = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "constraint_type": self.constraint_type,
            "total_predictions": self.total_predictions,
            "correct_predictions": self.correct_predictions,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "success_rate": self.success_rate,
            "reliability_score": self.reliability_score,
            "weight": self.weight,
            "last_updated": self.last_updated
        }


class ConstraintLearningEngine:
    """
    Learns constraint effectiveness and scores mine configurations.

    Key Features:
    - Constraint type categorization (trivial, simple, complex)
    - Weight learning based on historical success
    - Reliability tracking for each constraint type
    - Configuration scoring using learned weights
    - Interaction pattern detection between constraints
    - False positive/negative rate tracking

    Integration:
    - Works with KnowledgeBase for persistent storage
    - Integrates with ProbabilitySolver for enhanced predictions
    - Uses BoardState for constraint extraction
    """

    def __init__(self, knowledge_base=None, learning_rate: float = 0.1):
        """
        Initialize constraint learning engine.

        Args:
            knowledge_base: Optional KnowledgeBase for persistent storage
            learning_rate: Learning rate for weight updates (0.0 - 1.0)
        """
        self.logger = logging.getLogger(__name__)
        self.knowledge_base = knowledge_base
        self.learning_rate = learning_rate

        # Constraint statistics (in-memory, synced with KB)
        self.constraint_stats: Dict[str, ConstraintTypeStats] = {}

        # Historical outcomes for learning
        self.outcomes_history: List[ConstraintOutcome] = []
        self.max_history_size: int = 1000

        # Constraint interaction patterns
        self.interaction_patterns: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))

        # Configuration cache for performance
        self._config_cache: Dict[str, float] = {}
        self._cache_max_size: int = 10000

        self.logger.info("ConstraintLearningEngine initialized")

        # Load existing weights from knowledge base
        if self.knowledge_base:
            self._load_from_knowledge_base()

    def extract_constraints(self, board: BoardState) -> List[ConstraintInfo]:
        """
        Extract all constraints from board state with detailed categorization.

        Args:
            board: Current board state

        Returns:
            List of ConstraintInfo objects
        """
        constraints = []
        constraint_id_counter = 0

        for row in range(board.rows):
            for col in range(board.cols):
                state, value = board.get_tile(row, col)

                # Only consider uncovered numbered tiles
                if state != TileState.UNCOVERED or value <= 0 or value > 8:
                    continue

                covered_neighbors = board.get_covered_neighbors(row, col)
                if not covered_neighbors:
                    continue

                flagged_count = board.count_flagged_neighbors(row, col)
                remaining_mines = value - flagged_count
                num_covered = len(covered_neighbors)

                # Categorize constraint type
                constraint_type = self._categorize_constraint(
                    remaining_mines, num_covered, flagged_count
                )

                # Calculate complexity
                complexity = self._calculate_complexity(
                    num_covered, remaining_mines, row, col, board
                )

                constraint = ConstraintInfo(
                    constraint_id=f"c_{constraint_id_counter}",
                    center=(row, col),
                    number=value,
                    covered_neighbors=covered_neighbors,
                    flagged_count=flagged_count,
                    constraint_type=constraint_type,
                    complexity=complexity
                )

                constraints.append(constraint)
                constraint_id_counter += 1

        self.logger.debug(f"Extracted {len(constraints)} constraints from board")
        return constraints

    def _categorize_constraint(
        self,
        remaining_mines: int,
        num_covered: int,
        flagged_count: int
    ) -> str:
        """
        Categorize constraint by type.

        Args:
            remaining_mines: Mines remaining after flags
            num_covered: Number of covered neighbors
            flagged_count: Number of already flagged neighbors

        Returns:
            Constraint type string
        """
        # Trivial cases (100% certain)
        if remaining_mines == num_covered:
            return "trivial_mine"  # All covered tiles are mines
        elif remaining_mines == 0:
            return "trivial_safe"  # All covered tiles are safe

        # Single-variable constraints
        elif num_covered == 1:
            return "single_tile"

        # Simple constraints
        elif num_covered == 2:
            return "two_tile"
        elif num_covered == 3:
            return "three_tile"

        # Complex constraints
        elif num_covered <= 5:
            return "medium_complexity"
        else:
            return "high_complexity"

    def _calculate_complexity(
        self,
        num_covered: int,
        remaining_mines: int,
        row: int,
        col: int,
        board: BoardState
    ) -> int:
        """
        Calculate constraint complexity score.

        Higher complexity = harder to solve, more uncertainty.

        Args:
            num_covered: Number of covered neighbors
            remaining_mines: Mines remaining
            row: Row of center tile
            col: Column of center tile
            board: Board state

        Returns:
            Complexity score (0-100)
        """
        # Base complexity from number of tiles
        complexity = num_covered * 10

        # Adjust for mine density
        if num_covered > 0:
            mine_density = remaining_mines / num_covered
            complexity += int(mine_density * 20)

        # Edge/corner constraints are typically simpler
        neighbors = board.get_neighbors(row, col)
        if len(neighbors) < 8:  # Edge or corner
            complexity -= 10

        return min(max(complexity, 0), 100)

    def learn_constraint_weights(
        self,
        outcomes: List[ConstraintOutcome]
    ) -> None:
        """
        Learn constraint weights from historical outcomes.

        Uses exponential moving average to update weights based on
        prediction success rates.

        Args:
            outcomes: List of constraint prediction outcomes
        """
        self.logger.info(f"Learning from {len(outcomes)} constraint outcomes")

        for outcome in outcomes:
            constraint_type = outcome.constraint_type

            # Initialize stats if not exists
            if constraint_type not in self.constraint_stats:
                self.constraint_stats[constraint_type] = ConstraintTypeStats(
                    constraint_type=constraint_type
                )

            stats = self.constraint_stats[constraint_type]

            # Update counts
            stats.total_predictions += 1
            if outcome.was_correct:
                stats.correct_predictions += 1
            else:
                # Check for false positive/negative
                if outcome.predicted_probabilities:
                    for pos, prob in outcome.predicted_probabilities.items():
                        is_mine = pos in outcome.actual_mines
                        predicted_mine = prob > 0.5

                        if predicted_mine and not is_mine:
                            stats.false_positives += 1
                        elif not predicted_mine and is_mine:
                            stats.false_negatives += 1

            # Update success rate
            stats.update_success_rate()

            # Update weight using exponential moving average
            # Weight increases for successful constraints, decreases for failures
            target_weight = 1.0 + (stats.success_rate - 0.5)  # Range: 0.5 to 1.5
            stats.weight = (
                (1 - self.learning_rate) * stats.weight +
                self.learning_rate * target_weight
            )

            # Calculate reliability score (confidence in this constraint type)
            stats.reliability_score = self._calculate_reliability(stats)

            stats.last_updated = datetime.now().isoformat()

            # Store in outcomes history
            self.outcomes_history.append(outcome)
            if len(self.outcomes_history) > self.max_history_size:
                self.outcomes_history = self.outcomes_history[-self.max_history_size:]

        self.logger.info("Constraint weight learning complete")

        # Sync with knowledge base
        if self.knowledge_base:
            self._save_to_knowledge_base()

    def _calculate_reliability(self, stats: ConstraintTypeStats) -> float:
        """
        Calculate reliability score for constraint type.

        Considers both success rate and sample size.
        Higher sample size = more reliable estimate.

        Args:
            stats: Constraint type statistics

        Returns:
            Reliability score (0.0 - 1.0)
        """
        if stats.total_predictions == 0:
            return 0.5

        # Base reliability from success rate
        reliability = stats.success_rate

        # Apply confidence interval adjustment based on sample size
        # Wilson score interval for binomial proportion
        n = stats.total_predictions
        if n < 10:
            # Low sample size, reduce confidence
            reliability *= (n / 10)

        # Penalize high false positive/negative rates
        if stats.total_predictions > 0:
            error_rate = (stats.false_positives + stats.false_negatives) / stats.total_predictions
            reliability *= (1.0 - error_rate * 0.5)

        return max(0.0, min(1.0, reliability))

    def score_configuration(
        self,
        constraints: List[ConstraintInfo],
        mine_configuration: Set[Tuple[int, int]]
    ) -> float:
        """
        Score a mine configuration based on learned constraint weights.

        Higher score = more likely configuration based on historical data.

        Args:
            constraints: List of active constraints
            mine_configuration: Set of positions that are mines in this config

        Returns:
            Configuration score (0.0 - 1.0)
        """
        # Check cache
        cache_key = self._get_config_cache_key(constraints, mine_configuration)
        if cache_key in self._config_cache:
            return self._config_cache[cache_key]

        if not constraints:
            return 0.5

        total_weight = 0.0
        satisfied_weight = 0.0

        for constraint in constraints:
            constraint_type = constraint.constraint_type

            # Get learned weight for this constraint type
            weight = self.get_constraint_weight(constraint_type)

            # Get reliability score
            reliability = self.get_constraint_reliability(constraint_type)

            # Combined weight
            combined_weight = weight * reliability
            total_weight += combined_weight

            # Check if configuration satisfies this constraint
            if self._satisfies_constraint(constraint, mine_configuration):
                satisfied_weight += combined_weight

        # Calculate score
        if total_weight > 0:
            score = satisfied_weight / total_weight
        else:
            score = 0.5

        # Cache result
        if len(self._config_cache) < self._cache_max_size:
            self._config_cache[cache_key] = score

        return score

    def _satisfies_constraint(
        self,
        constraint: ConstraintInfo,
        mine_configuration: Set[Tuple[int, int]]
    ) -> bool:
        """
        Check if mine configuration satisfies constraint.

        Args:
            constraint: Constraint to check
            mine_configuration: Set of mine positions

        Returns:
            True if constraint is satisfied
        """
        # Count mines in covered neighbors
        mine_count = sum(
            1 for pos in constraint.covered_neighbors
            if pos in mine_configuration
        )

        # Add already flagged mines
        total_mines = mine_count + constraint.flagged_count

        # Check if constraint is satisfied
        return total_mines == constraint.number

    def _get_config_cache_key(
        self,
        constraints: List[ConstraintInfo],
        mine_configuration: Set[Tuple[int, int]]
    ) -> str:
        """Generate cache key for configuration."""
        constraint_sig = tuple(sorted(c.constraint_id for c in constraints))
        mine_sig = tuple(sorted(mine_configuration))
        return f"{hash(constraint_sig)}_{hash(mine_sig)}"

    def get_constraint_weight(self, constraint_type: str) -> float:
        """
        Get learned weight for constraint type.

        Args:
            constraint_type: Type of constraint

        Returns:
            Weight value (typically 0.5 - 1.5, default 1.0)
        """
        if constraint_type in self.constraint_stats:
            return self.constraint_stats[constraint_type].weight
        return 1.0

    def get_constraint_reliability(self, constraint_type: str) -> float:
        """
        Get reliability score for constraint type.

        Args:
            constraint_type: Type of constraint

        Returns:
            Reliability score (0.0 - 1.0, default 1.0)
        """
        if constraint_type in self.constraint_stats:
            return self.constraint_stats[constraint_type].reliability_score
        return 1.0

    def identify_key_constraints(
        self,
        constraints: List[ConstraintInfo]
    ) -> List[ConstraintInfo]:
        """
        Identify most important constraints based on learned weights.

        Prioritizes:
        1. High-weight constraint types
        2. High-reliability constraints
        3. Low-complexity constraints

        Args:
            constraints: List of constraints

        Returns:
            Sorted list of constraints (most important first)
        """
        scored_constraints = []

        for constraint in constraints:
            weight = self.get_constraint_weight(constraint.constraint_type)
            reliability = self.get_constraint_reliability(constraint.constraint_type)

            # Calculate importance score
            importance = weight * reliability

            # Adjust for complexity (simpler = more important for solving)
            complexity_factor = 1.0 / (1.0 + constraint.complexity / 100.0)
            importance *= complexity_factor

            scored_constraints.append((importance, constraint))

        # Sort by importance (descending)
        scored_constraints.sort(key=lambda x: x[0], reverse=True)

        return [constraint for _, constraint in scored_constraints]

    def detect_redundant_constraints(
        self,
        constraints: List[ConstraintInfo]
    ) -> List[Tuple[str, str, str]]:
        """
        Detect redundant or conflicting constraints.

        Args:
            constraints: List of constraints

        Returns:
            List of (constraint_id1, constraint_id2, relationship) tuples
        """
        redundancies = []

        for i, c1 in enumerate(constraints):
            for c2 in constraints[i+1:]:
                # Check if constraints share tiles
                tiles1 = set(c1.covered_neighbors)
                tiles2 = set(c2.covered_neighbors)

                overlap = tiles1 & tiles2

                if not overlap:
                    continue

                # Determine relationship
                if tiles1 == tiles2:
                    relationship = "duplicate"
                elif tiles1.issubset(tiles2):
                    relationship = "subset"
                elif tiles2.issubset(tiles1):
                    relationship = "superset"
                else:
                    relationship = "overlapping"

                redundancies.append((c1.constraint_id, c2.constraint_id, relationship))

        return redundancies

    def analyze_constraint_interactions(
        self,
        constraints: List[ConstraintInfo],
        outcomes: List[ConstraintOutcome]
    ) -> Dict[str, Dict[str, float]]:
        """
        Analyze how constraint types interact with each other.

        Learns which constraint combinations are most/least reliable.

        Args:
            constraints: Current constraints
            outcomes: Historical outcomes

        Returns:
            Dictionary mapping constraint type pairs to interaction scores
        """
        interactions = defaultdict(lambda: defaultdict(lambda: {"success": 0, "total": 0}))

        # Analyze historical outcomes
        for outcome in outcomes:
            # Find other constraints present at same time
            for constraint in constraints:
                if constraint.constraint_id != outcome.constraint_id:
                    key = tuple(sorted([outcome.constraint_type, constraint.constraint_type]))
                    interactions[key]["total"] += 1
                    if outcome.was_correct:
                        interactions[key]["success"] += 1

        # Calculate interaction scores
        interaction_scores = {}
        for key, counts in interactions.items():
            if counts["total"] > 0:
                score = counts["success"] / counts["total"]
                interaction_scores[key] = score

        # Update internal interaction patterns
        self.interaction_patterns.update(interaction_scores)

        return dict(interaction_scores)

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics about constraint learning.

        Returns:
            Dictionary with statistics
        """
        total_predictions = sum(s.total_predictions for s in self.constraint_stats.values())
        total_correct = sum(s.correct_predictions for s in self.constraint_stats.values())

        overall_accuracy = (total_correct / total_predictions) if total_predictions > 0 else 0.0

        # Find best/worst constraint types
        best_type = None
        worst_type = None
        best_rate = 0.0
        worst_rate = 1.0

        for stats in self.constraint_stats.values():
            if stats.total_predictions >= 5:  # Minimum sample size
                if stats.success_rate > best_rate:
                    best_rate = stats.success_rate
                    best_type = stats.constraint_type
                if stats.success_rate < worst_rate:
                    worst_rate = stats.success_rate
                    worst_type = stats.constraint_type

        return {
            "total_constraint_types": len(self.constraint_stats),
            "total_predictions": total_predictions,
            "total_correct": total_correct,
            "overall_accuracy": overall_accuracy,
            "best_constraint_type": {
                "type": best_type,
                "success_rate": best_rate
            },
            "worst_constraint_type": {
                "type": worst_type,
                "success_rate": worst_rate
            },
            "outcomes_history_size": len(self.outcomes_history),
            "interaction_patterns_count": len(self.interaction_patterns),
            "cache_size": len(self._config_cache)
        }

    def _load_from_knowledge_base(self) -> None:
        """Load constraint weights from knowledge base."""
        if not self.knowledge_base:
            return

        try:
            # Access constraint_weights dictionary directly
            weights = self.knowledge_base.constraint_weights

            for constraint_type, weight_obj in weights.items():
                stats = ConstraintTypeStats(
                    constraint_type=constraint_type,
                    total_predictions=weight_obj.sample_count,
                    correct_predictions=int(weight_obj.sample_count * weight_obj.success_rate),
                    success_rate=weight_obj.success_rate,
                    weight=weight_obj.weight,
                    reliability_score=weight_obj.success_rate,  # Approximate
                    last_updated=weight_obj.last_updated
                )
                self.constraint_stats[constraint_type] = stats

            self.logger.info(f"Loaded {len(weights)} constraint weights from knowledge base")

        except Exception as e:
            self.logger.error(f"Failed to load from knowledge base: {e}", exc_info=True)

    def _save_to_knowledge_base(self) -> None:
        """Save constraint weights to knowledge base."""
        if not self.knowledge_base:
            return

        try:
            for constraint_type, stats in self.constraint_stats.items():
                self.knowledge_base.update_constraint_weight(
                    constraint_type=constraint_type,
                    weight=stats.weight,
                    success_rate=stats.success_rate,
                    sample_count=stats.total_predictions
                )

            self.logger.debug("Saved constraint weights to knowledge base")

        except Exception as e:
            self.logger.error(f"Failed to save to knowledge base: {e}", exc_info=True)

    def clear_cache(self) -> None:
        """Clear configuration scoring cache."""
        self._config_cache.clear()
        self.logger.debug("Cleared configuration cache")

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"ConstraintLearningEngine("
            f"types={len(self.constraint_stats)}, "
            f"outcomes={len(self.outcomes_history)})"
        )
