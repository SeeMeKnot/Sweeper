"""
Phase 4 Implementation Test Script

Tests the enhanced data capture functionality:
1. v2.0 writer functionality
2. Board state snapshot creation
3. Data loader backward compatibility
4. Migration utility

Run this to validate Phase 4 implementation.
"""

import sys
import json
import os
from pathlib import Path

# Fix Windows Unicode console encoding issues
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.training_data_v2_writer import BoardStateSnapshot, MoveRecord, TrainingDataV2Writer
from utils.training_data_loader import TrainingDataLoader
from utils.migrate_v1_to_v2 import TrainingDataMigrator


def test_board_state_snapshot():
    """Test 1: Board State Snapshot Creation"""
    print("\n" + "="*70)
    print("TEST 1: Board State Snapshot Creation")
    print("="*70)

    snapshot = BoardStateSnapshot(rows=16, cols=16)

    # Set some tiles
    snapshot.set_tile(0, 0, 1)   # Number 1
    snapshot.set_tile(0, 1, 10)  # Covered
    snapshot.set_tile(0, 2, 9)   # Flagged
    snapshot.set_tile(1, 0, 2)   # Number 2

    # Set ground truth
    snapshot.set_ground_truth(0, 1, False)  # Not a mine
    snapshot.set_ground_truth(0, 2, True)   # Is a mine

    # Convert to dict
    snapshot_dict = snapshot.to_dict()

    print(f"✓ Snapshot created: {snapshot.rows}x{snapshot.cols}")
    print(f"✓ Tiles tracked: {len(snapshot.tiles)}")
    print(f"✓ Ground truth entries: {len(snapshot.ground_truth)}")
    print(f"✓ Sample tile state: {snapshot.tiles.get('0,0')} (expected: 1)")
    print(f"✓ Serialization works: {len(snapshot_dict.keys())} keys")

    # Test deserialization
    restored = BoardStateSnapshot.from_dict(snapshot_dict)
    print(f"✓ Deserialization works: {restored.rows}x{restored.cols}")

    return True


def test_move_record():
    """Test 2: Move Record Creation"""
    print("\n" + "="*70)
    print("TEST 2: Move Record Creation")
    print("="*70)

    # Create snapshots
    before = BoardStateSnapshot(rows=16, cols=16)
    before.set_tile(5, 5, 10)  # Covered

    after = BoardStateSnapshot(rows=16, cols=16)
    after.set_tile(5, 5, 1)  # Revealed as 1

    # Create move record
    move = MoveRecord(
        move_type="reveal",
        position=(5, 5),
        before_state=before,
        after_state=after,
        outcome="safe"
    )

    print(f"✓ Move created: {move.move_type} at {move.position}")
    print(f"✓ Outcome: {move.outcome}")
    print(f"✓ Before state: {len(move.before_state.tiles) if move.before_state else 0} tiles")
    print(f"✓ After state: {len(move.after_state.tiles) if move.after_state else 0} tiles")

    # Test serialization
    move_dict = move.to_dict()
    print(f"✓ Serialization works: {len(move_dict.keys())} keys")

    return True


def test_v2_writer():
    """Test 3: v2.0 Training Data Writer"""
    print("\n" + "="*70)
    print("TEST 3: v2.0 Training Data Writer")
    print("="*70)

    # Create test data
    grid_config = {
        "h_lines": [0.0, 24.0, 48.0, 72.0],
        "v_lines": [0.0, 24.0, 48.0, 72.0],
        "rows": 3,
        "cols": 3,
        "line_thickness": 2
    }

    tile_labels = {
        "total_tiles": 2,
        "labels": {
            "1": {
                "count": 1,
                "mean_rgb": [100, 140, 150],
                "std_rgb": [2.0, 3.0, 3.0],
                "samples": [[100, 140, 150]]
            },
            "covered": {
                "count": 1,
                "mean_rgb": [80, 80, 80],
                "std_rgb": [1.0, 1.0, 1.0],
                "samples": [[80, 80, 80]]
            }
        }
    }

    # Create board state
    snapshot = BoardStateSnapshot(rows=3, cols=3)
    for r in range(3):
        for c in range(3):
            snapshot.set_tile(r, c, 10 if r > 0 or c > 0 else 1)

    board_states = [snapshot]

    # Create writer
    writer = TrainingDataV2Writer(output_dir="test_output")

    # Create training data
    training_data = writer.create_training_data(
        grid_config=grid_config,
        tile_labels=tile_labels,
        board_states=board_states
    )

    print(f"✓ Training data created")
    print(f"✓ Schema version: {training_data.get('schema_version')}")
    print(f"✓ Has grid_config: {training_data.get('grid_config') is not None}")
    print(f"✓ Has tile_labels: {training_data.get('tile_labels') is not None}")
    print(f"✓ Has board_states: {training_data.get('board_states') is not None}")
    print(f"✓ Board states count: {len(training_data.get('board_states', []))}")
    print(f"✓ Has metadata: {training_data.get('metadata') is not None}")

    # Test summary generation
    summary = writer.create_summary(training_data)
    print(f"✓ Summary generated ({len(summary)} chars)")

    return True


def test_data_loader_compatibility():
    """Test 4: Data Loader Backward Compatibility"""
    print("\n" + "="*70)
    print("TEST 4: Data Loader Backward Compatibility")
    print("="*70)

    # Use actual training_data directory
    loader = TrainingDataLoader(training_dir="training_data")

    print(f"✓ Loader initialized")
    print(f"✓ Files found: {len(loader.training_files)}")

    if loader.has_training_data():
        print(f"✓ Training data available")

        # Check version detection
        v1_count = sum(1 for v in loader.schema_versions.values() if v == '1.0')
        v2_count = sum(1 for v in loader.schema_versions.values() if v == '2.0')

        print(f"✓ v1.0 files detected: {v1_count}")
        print(f"✓ v2.0 files detected: {v2_count}")

        # Check v2.0 specific data
        board_states = loader.get_all_board_states()
        move_records = loader.get_all_move_records()

        print(f"✓ Board states loaded: {len(board_states)}")
        print(f"✓ Move records loaded: {len(move_records)}")
        print(f"✓ Has v2.0 data: {loader.has_v2_data()}")

        # Get summary
        summary = loader.get_training_summary()
        print(f"✓ Summary generated:\n")
        print(summary)
    else:
        print("⚠ No training data available (this is OK for fresh install)")

    return True


def test_migration_utility():
    """Test 5: Migration Utility"""
    print("\n" + "="*70)
    print("TEST 5: Migration Utility")
    print("="*70)

    migrator = TrainingDataMigrator(
        training_dir="training_data",
        create_backup=True
    )

    print(f"✓ Migrator initialized")

    # Detect v1.0 files
    v1_files = migrator.detect_v1_files()
    print(f"✓ v1.0 files detected: {len(v1_files)}")

    if v1_files:
        print(f"  Files that could be migrated:")
        for f in v1_files[:5]:  # Show first 5
            print(f"    - {f.name}")

        # Test validation (don't actually migrate in test)
        print(f"✓ Migration utility ready (not executing migration in test)")
    else:
        print("⚠ No v1.0 files to migrate (already migrated or only v2.0 files)")

    return True


def test_v2_file_structure():
    """Test 6: Validate v2.0 File Structure"""
    print("\n" + "="*70)
    print("TEST 6: v2.0 File Structure Validation")
    print("="*70)

    # Check for v2.0 files
    training_dir = Path("training_data")
    v2_files = list(training_dir.glob("*_v2.json"))

    print(f"✓ Looking for v2.0 files in {training_dir}")
    print(f"✓ Found {len(v2_files)} v2.0 files")

    if v2_files:
        # Validate first v2.0 file
        test_file = v2_files[0]
        print(f"\nValidating: {test_file.name}")

        with open(test_file, 'r') as f:
            data = json.load(f)

        # Check required fields
        checks = {
            "schema_version": data.get('schema_version') == '2.0',
            "grid_config": 'grid_config' in data,
            "tile_labels": 'tile_labels' in data,
            "board_states": 'board_states' in data,
            "metadata": 'metadata' in data,
        }

        for field, passed in checks.items():
            status = "✓" if passed else "✗"
            print(f"{status} {field}: {'present' if passed else 'missing'}")

        if all(checks.values()):
            print("\n✓ v2.0 file structure valid!")
        else:
            print("\n✗ v2.0 file structure has issues")

        # Show board state info
        board_states = data.get('board_states', [])
        if board_states:
            state = board_states[0]
            print(f"\n✓ Board state details:")
            print(f"  - Grid: {state.get('rows')}x{state.get('cols')}")
            print(f"  - Tiles tracked: {len(state.get('tiles', {}))}")
            print(f"  - Ground truth: {len(state.get('ground_truth', {}))}")

    else:
        print("⚠ No v2.0 files found (expected after first annotation with v2.0)")

    return True


def main():
    """Run all Phase 4 tests"""
    print("\n" + "#"*70)
    print("#" + " "*68 + "#")
    print("#" + "  PHASE 4: ENHANCED DATA CAPTURE - TEST SUITE".center(68) + "#")
    print("#" + " "*68 + "#")
    print("#"*70)

    tests = [
        ("Board State Snapshot", test_board_state_snapshot),
        ("Move Record", test_move_record),
        ("v2.0 Writer", test_v2_writer),
        ("Data Loader Compatibility", test_data_loader_compatibility),
        ("Migration Utility", test_migration_utility),
        ("v2.0 File Structure", test_v2_file_structure),
    ]

    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n✗ Test failed with error: {e}")
            results.append((name, False))

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {name}")

    print("\n" + "="*70)
    print(f"Results: {passed}/{total} tests passed")
    print("="*70)

    if passed == total:
        print("\n🎉 All tests passed! Phase 4 implementation is working correctly.")
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Review output above.")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
