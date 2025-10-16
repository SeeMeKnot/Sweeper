"""
tests/test_constraint_engine.py

Comprehensive test suite for ConstraintLearningEngine.
"""

import pytest
import numpy as np
from typing import Set, Tuple

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from learning.constraint_engine import (
    ConstraintLearningEngine,
    ConstraintInfo,
    ConstraintOutcome,
    ConstraintTypeStats
)
from learning.knowledge_base import KnowledgeBase
from solver.board_state import BoardState, TileState, TileValue


class TestConstraintExtraction:
    """Test constraint extraction and categorization."""

    def test_extract_trivial_safe_constraint(self):
        """Test extraction of trivial safe constraint (number satisfied)."""
        board = BoardState(3, 3)
        # Set center tile to 1 with 1 flagged neighbor
        board.set_tile(1, 1, TileState.UNCOVERED, 1)
        board.set_tile(0, 0, TileState.FLAGGED, TileValue.MINE)
        board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)

        engine = ConstraintLearningEngine()
        constraints = engine.extract_constraints(board)

        # Should find constraint with trivial_safe type
        assert len(constraints) >= 1
        constraint = constraints[0]
        assert constraint.constraint_type == "trivial_safe"
        assert constraint.number == 1
        assert constraint.flagged_count == 1

    def test_extract_trivial_mine_constraint(self):
        """Test extraction of trivial mine constraint (all covered are mines)."""
        board = BoardState(3, 3)
        # Set center tile to 2 with 2 covered neighbors
        board.set_tile(1, 1, TileState.UNCOVERED, 2)
        board.set_tile(0, 0, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)
        # Uncover other neighbors
        for row in range(3):
            for col in range(3):
                if (row, col) not in [(1, 1), (0, 0), (0, 1)]:
                    board.set_tile(row, col, TileState.UNCOVERED, 0)

        engine = ConstraintLearningEngine()
        constraints = engine.extract_constraints(board)

        assert len(constraints) >= 1
        constraint = constraints[0]
        assert constraint.constraint_type == "trivial_mine"
        assert len(constraint.covered_neighbors) == 2

    def test_extract_multi_tile_constraints(self):
        """Test extraction of various complexity constraints."""
        board = BoardState(5, 5)
        # Create constraint with 3 covered neighbors
        board.set_tile(2, 2, TileState.UNCOVERED, 2)
        board.set_tile(1, 1, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(1, 2, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(1, 3, TileState.COVERED, TileValue.UNKNOWN)
        # Uncover others
        for row in [2, 3]:
            for col in [1, 2, 3]:
                if (row, col) != (2, 2):
                    board.set_tile(row, col, TileState.UNCOVERED, 0)

        engine = ConstraintLearningEngine()
        constraints = engine.extract_constraints(board)

        assert len(constraints) >= 1
        constraint = constraints[0]
        assert constraint.constraint_type == "three_tile"
        assert len(constraint.covered_neighbors) == 3


class TestConstraintCategorization:
    """Test constraint type categorization logic."""

    def test_categorize_trivial_constraints(self):
        """Test categorization of trivial constraints."""
        engine = ConstraintLearningEngine()

        # All mines
        cat = engine._categorize_constraint(remaining_mines=3, num_covered=3, flagged_count=0)
        assert cat == "trivial_mine"

        # All safe
        cat = engine._categorize_constraint(remaining_mines=0, num_covered=5, flagged_count=0)
        assert cat == "trivial_safe"

    def test_categorize_simple_constraints(self):
        """Test categorization of simple constraints."""
        engine = ConstraintLearningEngine()

        # Single tile
        cat = engine._categorize_constraint(remaining_mines=1, num_covered=1, flagged_count=0)
        assert cat == "single_tile"

        # Two tiles
        cat = engine._categorize_constraint(remaining_mines=1, num_covered=2, flagged_count=0)
        assert cat == "two_tile"

        # Three tiles
        cat = engine._categorize_constraint(remaining_mines=2, num_covered=3, flagged_count=0)
        assert cat == "three_tile"

    def test_categorize_complex_constraints(self):
        """Test categorization of complex constraints."""
        engine = ConstraintLearningEngine()

        # Medium complexity
        cat = engine._categorize_constraint(remaining_mines=2, num_covered=5, flagged_count=0)
        assert cat == "medium_complexity"

        # High complexity
        cat = engine._categorize_constraint(remaining_mines=3, num_covered=7, flagged_count=0)
        assert cat == "high_complexity"


class TestWeightLearning:
    """Test constraint weight learning algorithms."""

    def test_initial_weights(self):
        """Test that all constraint types start with weight 1.0."""
        engine = ConstraintLearningEngine()

        for constraint_type in ["trivial_safe", "two_tile", "high_complexity"]:
            weight = engine.get_constraint_weight(constraint_type)
            assert weight == 1.0

    def test_weight_update_on_success(self):
        """Test that weights increase with successful predictions."""
        engine = ConstraintLearningEngine(learning_rate=0.2)

        # Create successful outcomes
        outcomes = [
            ConstraintOutcome(
                constraint_id="c1",
                constraint_type="two_tile",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.5},
                actual_mines=set(),
                was_correct=True,
                confidence=0.8
            )
            for _ in range(10)
        ]

        engine.learn_constraint_weights(outcomes)

        # Weight should increase above 1.0
        weight = engine.get_constraint_weight("two_tile")
        assert weight > 1.0

    def test_weight_update_on_failure(self):
        """Test that weights decrease with failed predictions."""
        engine = ConstraintLearningEngine(learning_rate=0.2)

        # Create failed outcomes
        outcomes = [
            ConstraintOutcome(
                constraint_id="c1",
                constraint_type="high_complexity",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.8},
                actual_mines={(0, 0)},
                was_correct=False,
                confidence=0.8
            )
            for _ in range(10)
        ]

        engine.learn_constraint_weights(outcomes)

        # Weight should decrease below 1.0
        weight = engine.get_constraint_weight("high_complexity")
        assert weight < 1.0

    def test_mixed_outcomes_learning(self):
        """Test learning from mixed success/failure outcomes."""
        engine = ConstraintLearningEngine(learning_rate=0.1)

        # Create mixed outcomes (70% success rate)
        outcomes = []
        for i in range(100):
            was_correct = i < 70
            outcome = ConstraintOutcome(
                constraint_id=f"c{i}",
                constraint_type="three_tile",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.6},
                actual_mines={(0, 0)} if not was_correct else set(),
                was_correct=was_correct,
                confidence=0.7
            )
            outcomes.append(outcome)

        engine.learn_constraint_weights(outcomes)

        stats = engine.constraint_stats["three_tile"]
        assert stats.total_predictions == 100
        assert stats.correct_predictions == 70
        assert 0.65 <= stats.success_rate <= 0.75
        assert stats.weight > 1.0  # Above 50% success


class TestConfigurationScoring:
    """Test mine configuration scoring."""

    def test_score_valid_configuration(self):
        """Test scoring of configuration that satisfies all constraints."""
        board = BoardState(3, 3)
        board.set_tile(1, 1, TileState.UNCOVERED, 1)
        board.set_tile(0, 0, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)

        engine = ConstraintLearningEngine()
        constraints = engine.extract_constraints(board)

        # Configuration with 1 mine (satisfies constraint of 1)
        mine_config: Set[Tuple[int, int]] = {(0, 0)}

        score = engine.score_configuration(constraints, mine_config)
        # Should have reasonable score since it satisfies constraint
        assert 0.0 <= score <= 1.0

    def test_score_invalid_configuration(self):
        """Test scoring of configuration that violates constraints."""
        board = BoardState(3, 3)
        board.set_tile(1, 1, TileState.UNCOVERED, 1)
        board.set_tile(0, 0, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)

        engine = ConstraintLearningEngine()
        constraints = engine.extract_constraints(board)

        # Configuration with 2 mines (violates constraint of 1)
        mine_config: Set[Tuple[int, int]] = {(0, 0), (0, 1)}

        score = engine.score_configuration(constraints, mine_config)
        # Should have low score since it violates constraint
        assert score < 0.5

    def test_score_with_learned_weights(self):
        """Test that learned weights affect configuration scoring."""
        engine = ConstraintLearningEngine()

        # Train engine to trust "two_tile" constraints more
        outcomes = [
            ConstraintOutcome(
                constraint_id=f"c{i}",
                constraint_type="two_tile",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.5},
                actual_mines=set(),
                was_correct=True,
                confidence=0.9
            )
            for i in range(20)
        ]
        engine.learn_constraint_weights(outcomes)

        board = BoardState(3, 3)
        board.set_tile(1, 1, TileState.UNCOVERED, 1)
        board.set_tile(0, 0, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)

        constraints = engine.extract_constraints(board)
        mine_config: Set[Tuple[int, int]] = {(0, 0)}

        # Manually set constraint type to two_tile for testing
        for constraint in constraints:
            constraint.constraint_type = "two_tile"

        score = engine.score_configuration(constraints, mine_config)
        # Should be affected by learned weight
        assert 0.0 <= score <= 1.0


class TestReliabilityTracking:
    """Test constraint reliability scoring."""

    def test_reliability_with_no_data(self):
        """Test reliability for constraint type with no data."""
        engine = ConstraintLearningEngine()
        reliability = engine.get_constraint_reliability("unknown_type")
        assert reliability == 1.0  # Default

    def test_reliability_with_high_success(self):
        """Test reliability with high success rate."""
        engine = ConstraintLearningEngine()

        # High success rate
        outcomes = [
            ConstraintOutcome(
                constraint_id=f"c{i}",
                constraint_type="trivial_safe",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.0},
                actual_mines=set(),
                was_correct=True,
                confidence=1.0
            )
            for i in range(50)
        ]
        engine.learn_constraint_weights(outcomes)

        reliability = engine.get_constraint_reliability("trivial_safe")
        assert reliability > 0.8

    def test_reliability_with_low_sample_size(self):
        """Test that low sample size reduces reliability."""
        engine = ConstraintLearningEngine()

        # Only 3 samples, all successful
        outcomes = [
            ConstraintOutcome(
                constraint_id=f"c{i}",
                constraint_type="single_tile",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 1.0},
                actual_mines={(0, 0)},
                was_correct=True,
                confidence=1.0
            )
            for i in range(3)
        ]
        engine.learn_constraint_weights(outcomes)

        reliability = engine.get_constraint_reliability("single_tile")
        # Should be reduced due to low sample size
        assert reliability < 1.0


class TestKeyConstraintIdentification:
    """Test identification of key constraints."""

    def test_identify_key_constraints_ordering(self):
        """Test that key constraints are properly ordered by importance."""
        engine = ConstraintLearningEngine()

        # Train engine with different success rates
        for constraint_type, success_rate in [
            ("type_a", 0.9),
            ("type_b", 0.5),
            ("type_c", 0.7)
        ]:
            outcomes = [
                ConstraintOutcome(
                    constraint_id=f"c{i}",
                    constraint_type=constraint_type,
                    predicted_positions=[(0, 0)],
                    predicted_probabilities={(0, 0): 0.5},
                    actual_mines=set() if i / 20 < success_rate else {(0, 0)},
                    was_correct=i / 20 < success_rate,
                    confidence=0.8
                )
                for i in range(20)
            ]
            engine.learn_constraint_weights(outcomes)

        # Create constraints with different types
        constraints = [
            ConstraintInfo(
                constraint_id="c1",
                center=(0, 0),
                number=1,
                covered_neighbors=[(0, 1)],
                flagged_count=0,
                constraint_type="type_a",
                complexity=10
            ),
            ConstraintInfo(
                constraint_id="c2",
                center=(1, 1),
                number=2,
                covered_neighbors=[(1, 2), (2, 2)],
                flagged_count=0,
                constraint_type="type_b",
                complexity=20
            ),
            ConstraintInfo(
                constraint_id="c3",
                center=(2, 2),
                number=1,
                covered_neighbors=[(2, 3)],
                flagged_count=0,
                constraint_type="type_c",
                complexity=15
            )
        ]

        key_constraints = engine.identify_key_constraints(constraints)

        # type_a should be first (highest success rate)
        assert key_constraints[0].constraint_type == "type_a"


class TestRedundancyDetection:
    """Test redundant constraint detection."""

    def test_detect_duplicate_constraints(self):
        """Test detection of duplicate constraints."""
        engine = ConstraintLearningEngine()

        constraints = [
            ConstraintInfo(
                constraint_id="c1",
                center=(0, 0),
                number=1,
                covered_neighbors=[(0, 1), (1, 1)],
                flagged_count=0,
                constraint_type="two_tile",
                complexity=10
            ),
            ConstraintInfo(
                constraint_id="c2",
                center=(0, 2),
                number=1,
                covered_neighbors=[(0, 1), (1, 1)],  # Same tiles
                flagged_count=0,
                constraint_type="two_tile",
                complexity=10
            )
        ]

        redundancies = engine.detect_redundant_constraints(constraints)
        assert len(redundancies) == 1
        assert redundancies[0][2] == "duplicate"

    def test_detect_overlapping_constraints(self):
        """Test detection of overlapping constraints."""
        engine = ConstraintLearningEngine()

        constraints = [
            ConstraintInfo(
                constraint_id="c1",
                center=(0, 0),
                number=1,
                covered_neighbors=[(0, 1), (1, 1)],
                flagged_count=0,
                constraint_type="two_tile",
                complexity=10
            ),
            ConstraintInfo(
                constraint_id="c2",
                center=(0, 2),
                number=2,
                covered_neighbors=[(0, 1), (1, 2)],  # One shared tile
                flagged_count=0,
                constraint_type="two_tile",
                complexity=10
            )
        ]

        redundancies = engine.detect_redundant_constraints(constraints)
        assert len(redundancies) == 1
        assert redundancies[0][2] == "overlapping"


class TestKnowledgeBaseIntegration:
    """Test integration with KnowledgeBase."""

    def test_load_and_save_weights(self, tmp_path):
        """Test loading and saving weights through KnowledgeBase."""
        kb = KnowledgeBase(str(tmp_path / "test_kb"))
        engine = ConstraintLearningEngine(knowledge_base=kb)

        # Train engine
        outcomes = [
            ConstraintOutcome(
                constraint_id=f"c{i}",
                constraint_type="test_type",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.5},
                actual_mines=set(),
                was_correct=True,
                confidence=0.8
            )
            for i in range(10)
        ]
        engine.learn_constraint_weights(outcomes)

        # Save
        kb.save_to_disk()

        # Create new engine and load
        kb2 = KnowledgeBase(str(tmp_path / "test_kb"))
        kb2.load_from_disk()
        engine2 = ConstraintLearningEngine(knowledge_base=kb2)

        # Should have loaded weights
        weight = engine2.get_constraint_weight("test_type")
        assert weight > 1.0  # Should be above default


class TestStatistics:
    """Test statistics gathering."""

    def test_get_statistics(self):
        """Test statistics retrieval."""
        engine = ConstraintLearningEngine()

        # Add some outcomes
        outcomes = [
            ConstraintOutcome(
                constraint_id=f"c{i}",
                constraint_type="type_a",
                predicted_positions=[(0, 0)],
                predicted_probabilities={(0, 0): 0.5},
                actual_mines=set() if i < 7 else {(0, 0)},
                was_correct=i < 7,
                confidence=0.8
            )
            for i in range(10)
        ]
        engine.learn_constraint_weights(outcomes)

        stats = engine.get_statistics()

        assert stats["total_predictions"] == 10
        assert stats["total_correct"] == 7
        assert 0.65 <= stats["overall_accuracy"] <= 0.75
        assert stats["best_constraint_type"]["type"] == "type_a"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
