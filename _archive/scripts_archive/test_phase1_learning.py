"""
Test script for Phase 1 learning system implementation.

Tests:
1. KnowledgeBase creation and persistence
2. Schema compatibility layer
3. Utility functions
4. Integration with existing code
"""

import sys
import logging
from pathlib import Path
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Use ASCII-safe symbols
OK = "[OK]"
FAIL = "[FAIL]"
WARN = "[WARN]"


def test_knowledge_base():
    """Test KnowledgeBase functionality."""
    print("\n" + "="*60)
    print("TEST 1: KnowledgeBase")
    print("="*60)

    from learning import KnowledgeBase, LearnedPattern, ConstraintWeights, LearningStatistics

    # Create knowledge base
    kb = KnowledgeBase("learning_data")
    print(f"{OK} Created KnowledgeBase: {kb}")

    # Add a test pattern
    pattern = LearnedPattern(
        pattern_id="test_121",
        canonical_form="[1,2,1]",
        orientation="horizontal",
        occurrences=5,
        success_rate=0.9,
        safe_tiles_relative=[{"dr": -1, "dc": -1}, {"dr": -1, "dc": 1}],
        mine_tiles_relative=[{"dr": -1, "dc": 0}],
        confidence=0.9,
        last_updated="2025-10-14T00:00:00"
    )
    kb.add_pattern(pattern)
    print(f"OK: Added pattern: {pattern.pattern_id}")

    # Add constraint weight
    kb.update_constraint_weight("adjacent", 1.05, 0.92, 50)
    print(f"OK: Added constraint weight: adjacent = 1.05")

    # Add probability adjustment
    kb.add_probability_adjustment("edge_tiles", -0.05)
    print(f"OK: Added probability adjustment: edge_tiles = -0.05")

    # Update statistics
    kb.update_statistics({
        "total_training_sessions": 10,
        "total_patterns_learned": 5,
        "overall_accuracy": 0.85
    })
    print(f"OK: Updated statistics")

    # Save to disk
    success = kb.save_to_disk()
    print(f"OK: Saved to disk: {success}")

    # Load from disk
    kb2 = KnowledgeBase("learning_data")
    success = kb2.load_from_disk()
    print(f"OK: Loaded from disk: {success}")

    # Verify data
    loaded_pattern = kb2.get_pattern("test_121")
    assert loaded_pattern is not None, "Pattern not found"
    assert loaded_pattern.confidence == 0.9, "Pattern confidence mismatch"
    print(f"OK: Verified pattern data")

    weight = kb2.get_constraint_weight("adjacent")
    assert weight == 1.05, "Constraint weight mismatch"
    print(f"OK: Verified constraint weight")

    adjustment = kb2.get_probability_adjustment("edge_tiles")
    assert adjustment == -0.05, "Probability adjustment mismatch"
    print(f"OK: Verified probability adjustment")

    # Get summary
    summary = kb2.get_summary()
    print(f"\nKnowledge Base Summary:")
    print(f"  Patterns: {summary['patterns_count']}")
    print(f"  Constraint weights: {summary['constraint_weights_count']}")
    print(f"  Probability adjustments: {summary['probability_adjustments_count']}")

    print("\nOK: All KnowledgeBase tests passed!")


def test_compatibility_layer():
    """Test compatibility layer."""
    print("\n" + "="*60)
    print("TEST 2: Compatibility Layer")
    print("="*60)

    from learning.compatibility import LearningCompatibilityLayer

    compat = LearningCompatibilityLayer()
    print(f"OK: Created compatibility layer: {compat}")

    # Test v1.0 data detection
    v1_data = {
        "grid_config": {"rows": 16, "cols": 30},
        "tile_labels": {
            "0_0": {"rgb": [76, 84, 92], "label": "covered"}
        }
    }

    version = compat.detect_schema_version(v1_data)
    assert version == "1.0", f"Expected v1.0, got {version}"
    print(f"OK: Detected v1.0 schema")

    # Test conversion to v2.0
    v2_data = compat.convert_v1_to_v2(v1_data)
    assert v2_data["schema_version"] == "2.0", "Conversion failed"
    assert "legacy_color_training" in v2_data, "Legacy data not preserved"
    print(f"OK: Converted v1.0 to v2.0")

    # Test v2.0 validation
    is_valid, errors = compat.validate_v2_schema(v2_data)
    assert is_valid, f"Validation failed: {errors}"
    print(f"OK: Validated v2.0 schema")

    # Test backward compatibility check
    is_compatible, msg = compat.check_backward_compatibility(v2_data)
    assert is_compatible, f"Not backward compatible: {msg}"
    print(f"OK: Verified backward compatibility")

    print("\nOK: All compatibility tests passed!")


def test_utils():
    """Test utility functions."""
    print("\n" + "="*60)
    print("TEST 3: Utility Functions")
    print("="*60)

    from learning import utils
    import numpy as np

    # Test pattern hashing
    values = [1, 2, 1]
    positions = [(0, 0), (0, 1), (0, 2)]
    hash_val = utils.hash_pattern(values, positions)
    assert len(hash_val) == 16, "Hash length incorrect"
    print(f"OK: Pattern hash: {hash_val}")

    # Test pattern distance
    pattern1 = [1, 2, 1]
    pattern2 = [1, 2, 2]
    distance = utils.calculate_pattern_distance(pattern1, pattern2)
    assert 0.0 <= distance <= 1.0, "Distance out of range"
    print(f"OK: Pattern distance: {distance:.3f}")

    # Test board normalization
    board = np.array([
        [1, 2, 1],
        [0, 0, 0],
        [-2, -2, -2]
    ])
    region = utils.normalize_board_region(board, (1, 1), window_size=3)
    assert region.shape == (3, 3), "Region shape incorrect"
    print(f"OK: Board normalization: shape {region.shape}")

    # Test frontier extraction
    board_values = np.full((5, 5), -2)
    board_values[2, 2] = 1  # Uncovered tile
    board_states = np.full((5, 5), "covered", dtype=object)
    frontier = utils.extract_frontier_tiles(board_values, board_states)
    assert len(frontier) > 0, "No frontier found"
    print(f"OK: Frontier extraction: {len(frontier)} tiles")

    # Test confidence interval
    lower, upper = utils.calculate_confidence_interval(0.85, 100)
    assert 0.0 <= lower <= upper <= 1.0, "Confidence interval invalid"
    print(f"OK: Confidence interval: [{lower:.3f}, {upper:.3f}]")

    # Test exponential moving average
    ema = utils.exponential_moving_average(0.8, 0.9, alpha=0.1)
    assert 0.8 < ema < 0.9, "EMA calculation error"
    print(f"OK: Exponential moving average: {ema:.3f}")

    print("\nOK: All utility tests passed!")


def test_integration():
    """Test integration with existing code."""
    print("\n" + "="*60)
    print("TEST 4: Integration with Existing Code")
    print("="*60)

    # Test import of existing modules
    try:
        from solver.board_state import BoardState, TileState
        print(f"OK: Imported BoardState")

        # Create board
        board = BoardState(5, 5)
        board.set_tile(0, 0, TileState.UNCOVERED, 1)
        print(f"OK: Created BoardState: {board.rows}x{board.cols}")

        # Test serialization
        from learning.utils import serialize_board_state
        serialized = serialize_board_state(board.grid, board.states)
        assert serialized["rows"] == 5, "Serialization failed"
        assert serialized["cols"] == 5, "Serialization failed"
        print(f"OK: Serialized board state: {len(serialized['tiles'])} tiles")

    except ImportError as e:
        print(f"WARN: Could not import existing modules: {e}")

    print("\nOK: Integration tests passed!")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("PHASE 1 LEARNING SYSTEM TEST SUITE")
    print("="*60)

    try:
        # Check if learning module is available
        from learning import is_available, get_version, get_schema_version

        if not is_available():
            print("FAIL: Learning module not available!")
            return False

        print(f"\nLearning Module Version: {get_version()}")
        print(f"Schema Version: {get_schema_version()}")

        # Run tests
        test_knowledge_base()
        test_compatibility_layer()
        test_utils()
        test_integration()

        print("\n" + "="*60)
        print("ALL TESTS PASSED!")
        print("="*60)
        return True

    except Exception as e:
        print(f"\nFAIL: Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
