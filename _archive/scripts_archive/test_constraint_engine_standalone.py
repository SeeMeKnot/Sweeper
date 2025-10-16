"""
Standalone test for ConstraintLearningEngine (no pytest required).
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from learning.constraint_engine import (
    ConstraintLearningEngine,
    ConstraintInfo,
    ConstraintOutcome
)
from learning.knowledge_base import KnowledgeBase
from solver.board_state import BoardState, TileState, TileValue


def test_constraint_extraction():
    """Test basic constraint extraction."""
    print("\n1. Testing constraint extraction...")

    board = BoardState(3, 3)
    board.set_tile(1, 1, TileState.UNCOVERED, 1)
    board.set_tile(0, 0, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)

    engine = ConstraintLearningEngine()
    constraints = engine.extract_constraints(board)

    assert len(constraints) >= 1, "Should extract at least one constraint"
    assert constraints[0].number == 1, "Constraint number should be 1"
    print("   [PASS] Constraint extraction works")


def test_constraint_categorization():
    """Test constraint type categorization."""
    print("\n2. Testing constraint categorization...")

    engine = ConstraintLearningEngine()

    # Test trivial cases
    cat1 = engine._categorize_constraint(remaining_mines=3, num_covered=3, flagged_count=0)
    assert cat1 == "trivial_mine", f"Expected trivial_mine, got {cat1}"

    cat2 = engine._categorize_constraint(remaining_mines=0, num_covered=5, flagged_count=0)
    assert cat2 == "trivial_safe", f"Expected trivial_safe, got {cat2}"

    # Test simple cases
    cat3 = engine._categorize_constraint(remaining_mines=1, num_covered=2, flagged_count=0)
    assert cat3 == "two_tile", f"Expected two_tile, got {cat3}"

    print("   [PASS] Constraint categorization works")


def test_weight_learning():
    """Test weight learning from outcomes."""
    print("\n3. Testing weight learning...")

    engine = ConstraintLearningEngine(learning_rate=0.2)

    # Create successful outcomes
    outcomes = [
        ConstraintOutcome(
            constraint_id=f"c{i}",
            constraint_type="two_tile",
            predicted_positions=[(0, 0)],
            predicted_probabilities={(0, 0): 0.5},
            actual_mines=set(),
            was_correct=True,
            confidence=0.8
        )
        for i in range(20)
    ]

    engine.learn_constraint_weights(outcomes)
    weight = engine.get_constraint_weight("two_tile")

    assert weight > 1.0, f"Weight should increase above 1.0, got {weight}"
    print(f"   [PASS] Weight learning works (weight={weight:.3f})")


def test_configuration_scoring():
    """Test mine configuration scoring."""
    print("\n4. Testing configuration scoring...")

    board = BoardState(3, 3)
    board.set_tile(1, 1, TileState.UNCOVERED, 1)
    board.set_tile(0, 0, TileState.COVERED, TileValue.UNKNOWN)
    board.set_tile(0, 1, TileState.COVERED, TileValue.UNKNOWN)

    engine = ConstraintLearningEngine()
    constraints = engine.extract_constraints(board)

    # Configuration with 1 mine (satisfies constraint)
    mine_config = {(0, 0)}
    score = engine.score_configuration(constraints, mine_config)

    assert 0.0 <= score <= 1.0, f"Score should be 0-1, got {score}"
    print(f"   [PASS] Configuration scoring works (score={score:.3f})")


def test_reliability_tracking():
    """Test constraint reliability calculation."""
    print("\n5. Testing reliability tracking...")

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

    assert reliability > 0.8, f"Reliability should be high, got {reliability}"
    print(f"   [PASS] Reliability tracking works (reliability={reliability:.3f})")


def test_key_constraint_identification():
    """Test identification of key constraints."""
    print("\n6. Testing key constraint identification...")

    engine = ConstraintLearningEngine()

    # Create constraints with different types
    constraints = [
        ConstraintInfo(
            constraint_id="c1",
            center=(0, 0),
            number=1,
            covered_neighbors=[(0, 1)],
            flagged_count=0,
            constraint_type="single_tile",
            complexity=10
        ),
        ConstraintInfo(
            constraint_id="c2",
            center=(1, 1),
            number=2,
            covered_neighbors=[(1, 2), (2, 2)],
            flagged_count=0,
            constraint_type="two_tile",
            complexity=20
        )
    ]

    key_constraints = engine.identify_key_constraints(constraints)

    assert len(key_constraints) == 2, "Should return all constraints"
    assert key_constraints[0].complexity <= key_constraints[1].complexity, \
        "Should prioritize lower complexity"
    print("   [PASS] Key constraint identification works")


def test_knowledge_base_integration():
    """Test integration with KnowledgeBase."""
    print("\n7. Testing KnowledgeBase integration...")

    import tempfile
    import shutil

    temp_dir = tempfile.mkdtemp()

    try:
        kb = KnowledgeBase(temp_dir)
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
        kb.save_to_disk()

        # Load in new engine
        kb2 = KnowledgeBase(temp_dir)
        kb2.load_from_disk()
        engine2 = ConstraintLearningEngine(knowledge_base=kb2)

        weight = engine2.get_constraint_weight("test_type")
        assert weight > 1.0, f"Should have loaded weight > 1.0, got {weight}"

        print(f"   [PASS] KnowledgeBase integration works (weight={weight:.3f})")

    finally:
        shutil.rmtree(temp_dir)


def test_statistics():
    """Test statistics gathering."""
    print("\n8. Testing statistics...")

    engine = ConstraintLearningEngine()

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

    assert stats["total_predictions"] == 10, "Should have 10 predictions"
    assert stats["total_correct"] == 7, "Should have 7 correct"
    assert 0.65 <= stats["overall_accuracy"] <= 0.75, "Accuracy should be ~70%"

    print(f"   [PASS] Statistics work (accuracy={stats['overall_accuracy']:.1%})")


def run_all_tests():
    """Run all tests."""
    print("=" * 70)
    print("CONSTRAINT LEARNING ENGINE - STANDALONE TESTS")
    print("=" * 70)

    tests = [
        test_constraint_extraction,
        test_constraint_categorization,
        test_weight_learning,
        test_configuration_scoring,
        test_reliability_tracking,
        test_key_constraint_identification,
        test_knowledge_base_integration,
        test_statistics
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"   [FAIL] FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"   [FAIL] ERROR: {e}")
            failed += 1

    print("\n" + "=" * 70)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
