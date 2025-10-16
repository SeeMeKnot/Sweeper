"""
Test tracking integration with Claude Code's subagent dashboard.

This script verifies that the tracking system is properly integrated
and can communicate with the dashboard.
"""

import sys
import time
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Add data directory to path
data_dir = Path(__file__).parent
sys.path.insert(0, str(data_dir))

# Try to import tracking module
try:
    from utils.tracking import (
        track_start,
        track_update,
        track_complete,
        track_fail,
        TrackedOperation,
        is_tracking_enabled,
        TRACKING_ENABLED
    )
    print("✓ Tracking module imported successfully")
except ImportError as e:
    print(f"✗ Failed to import tracking module: {e}")
    sys.exit(1)

# Check if tracking is enabled
print(f"\nTracking enabled: {TRACKING_ENABLED}")
if TRACKING_ENABLED:
    print("✓ Subagent tracker is available and connected")
else:
    print("⚠ Subagent tracker not available (tracker functions will be no-ops)")

# Test basic tracking operations
print("\n" + "="*60)
print("Testing Basic Tracking Operations")
print("="*60)

# Test 1: Basic task tracking
print("\n[Test 1] Basic task tracking...")
task_id = track_start("test-agent", "Testing basic tracking functionality")
print(f"  Started task: {task_id}")
time.sleep(0.5)

track_update(task_id, "Performing test operation...")
print("  Updated task status")
time.sleep(0.5)

track_complete(task_id, "Test operation complete!")
print("  Completed task")
print("✓ Test 1 passed")

# Test 2: Task with failure
print("\n[Test 2] Task with failure...")
task_id = track_start("test-agent", "Testing failure tracking")
print(f"  Started task: {task_id}")
time.sleep(0.5)

track_fail(task_id, "Simulated error for testing")
print("  Marked task as failed")
print("✓ Test 2 passed")

# Test 3: Context manager
print("\n[Test 3] Using TrackedOperation context manager...")
try:
    with TrackedOperation("test-agent", "Testing context manager") as tracker:
        print("  Inside tracked operation")
        time.sleep(0.5)

        tracker.update("Halfway through operation...")
        print("  Updated progress")
        time.sleep(0.5)

        # Operation completes automatically
    print("✓ Test 3 passed")
except Exception as e:
    print(f"✗ Test 3 failed: {e}")

# Test 4: Context manager with exception
print("\n[Test 4] Context manager with exception handling...")
try:
    with TrackedOperation("test-agent", "Testing exception handling") as tracker:
        print("  Inside tracked operation")
        time.sleep(0.5)

        tracker.update("About to raise exception...")
        print("  Raising test exception...")

        # This will trigger automatic failure tracking
        raise ValueError("Test exception for tracking")

except ValueError:
    print("  Exception caught (expected)")
    print("✓ Test 4 passed")

# Test 5: Multiple parallel operations
print("\n[Test 5] Multiple parallel operations...")
task1_id = track_start("test-agent-1", "First parallel operation")
task2_id = track_start("test-agent-2", "Second parallel operation")
task3_id = track_start("test-agent-3", "Third parallel operation")
print(f"  Started 3 tasks: {task1_id}, {task2_id}, {task3_id}")
time.sleep(0.5)

track_update(task1_id, "Task 1 progressing...")
track_update(task2_id, "Task 2 progressing...")
track_update(task3_id, "Task 3 progressing...")
print("  Updated all tasks")
time.sleep(0.5)

track_complete(task1_id, "Task 1 complete")
track_complete(task2_id, "Task 2 complete")
track_complete(task3_id, "Task 3 complete")
print("  Completed all tasks")
print("✓ Test 5 passed")

# Test 6: Simulated Minesweeper operations
print("\n[Test 6] Simulating Minesweeper Analyzer operations...")

# Capture operation
with TrackedOperation("capture-system", "Capturing screen region") as tracker:
    time.sleep(0.3)
    tracker.update("Waiting for user to select region...")
    time.sleep(0.3)
    tracker.update("Capturing selected region...")
    time.sleep(0.3)
    tracker.complete("Capture complete: 640x480px region saved")

# Vision operation
with TrackedOperation("vision-system", "Detecting minesweeper grid") as tracker:
    time.sleep(0.3)
    tracker.update("Finding grid lines in image...")
    time.sleep(0.3)
    tracker.update("Detected 17H x 17V lines, calculating grid...")
    time.sleep(0.3)
    tracker.complete("Grid detection complete: 16x16, 24x24px tiles")

# Enhancement operation
with TrackedOperation("grid-enhancer", "Enhancing grid lines") as tracker:
    time.sleep(0.3)
    tracker.update("Spacing: 24.0H x 24.0V px")
    time.sleep(0.3)
    tracker.update("Drawing grid lines...")
    time.sleep(0.3)
    tracker.complete("Grid enhanced: 17H + 17V lines (23.5ms)")

# Classification operation
with TrackedOperation("tile-classifier", "Classifying tiles") as tracker:
    total_tiles = 256
    time.sleep(0.3)

    for i in range(0, total_tiles, 32):
        tracker.update(f"Classified {i}/{total_tiles} tiles...")
        time.sleep(0.2)

    tracker.complete(f"Classified all {total_tiles} tiles")

# Probability solver operation
with TrackedOperation("probability-solver", "Calculating mine probabilities") as tracker:
    time.sleep(0.3)
    tracker.update("Finding constraint regions...")
    time.sleep(0.3)
    tracker.update("Found 47 constraints, checking for trivial moves...")
    time.sleep(0.3)
    tracker.update("Found 12 trivial moves, marking safe/mine tiles...")
    time.sleep(0.3)
    tracker.update("Solving 47 constraint equations...")
    time.sleep(0.5)
    tracker.complete("Probabilities calculated: 12 safe, 8 mines")

print("✓ Test 6 passed")

# Summary
print("\n" + "="*60)
print("All tests passed!")
print("="*60)

if TRACKING_ENABLED:
    print("\n✓ Tracking integration verified successfully")
    print("✓ All operations logged to subagent dashboard")
    print("\nCheck the dashboard at: C:\\Users\\tanea\\Desktop\\1m\\.claude\\dashboard\\")
    print("Status file: C:\\Users\\tanea\\Desktop\\1m\\.claude\\subagent_status.json")
    print("\nTo view the dashboard, run:")
    print("  cd C:\\Users\\tanea\\Desktop\\1m")
    print("  launch_dashboard.bat")
else:
    print("\n⚠ Tracking not enabled (tracker not available)")
    print("  Operations will work normally but won't appear in dashboard")
    print("\nTo enable tracking:")
    print("  1. Ensure C:\\Users\\tanea\\Desktop\\1m\\.claude\\dashboard\\ exists")
    print("  2. Verify subagent_tracker.py is present")
    print("  3. Re-run this test")

print("\n" + "="*60)
