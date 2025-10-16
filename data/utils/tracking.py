"""
Centralized tracking wrapper for subagent operations.

Provides integration with Claude Code's subagent dashboard for real-time activity tracking.
Falls back gracefully if the tracker is not available.
"""

import sys
from pathlib import Path
from functools import wraps
from typing import Optional, Callable, Any
import logging

# Initialize logger
logger = logging.getLogger(__name__)

# Try to import tracker from parent directory
TRACKING_ENABLED = False
_tracker_functions = {}

try:
    # Navigate to parent directory to access .claude
    # From: C:\...\1m\Sweeper\data\utils\tracking.py
    # Need: C:\...\1m\.claude\dashboard\subagent_tracker.py
    parent_dir = Path(__file__).parent.parent.parent.parent  # Go up to '1m' level
    sys.path.insert(0, str(parent_dir))

    # Also add the .claude directory directly
    claude_dir = parent_dir / '.claude'
    sys.path.insert(0, str(claude_dir))

    # Try direct import from dashboard
    from dashboard.subagent_tracker import start, update, complete, fail

    _tracker_functions['start'] = start
    _tracker_functions['update'] = update
    _tracker_functions['complete'] = complete
    _tracker_functions['fail'] = fail

    TRACKING_ENABLED = True
    logger.info("Subagent tracking enabled")

except ImportError as e:
    logger.debug(f"Subagent tracker not available: {e}")
    TRACKING_ENABLED = False

    # Define no-op implementations
    def start(*args, **kwargs) -> str:
        """No-op start function."""
        return "no-op"

    def update(*args, **kwargs) -> None:
        """No-op update function."""
        pass

    def complete(*args, **kwargs) -> None:
        """No-op complete function."""
        pass

    def fail(*args, **kwargs) -> None:
        """No-op fail function."""
        pass

    _tracker_functions['start'] = start
    _tracker_functions['update'] = update
    _tracker_functions['complete'] = complete
    _tracker_functions['fail'] = fail


def track_start(agent_type: str, description: str) -> str:
    """
    Start tracking an operation.

    Args:
        agent_type: Type of agent performing the operation
        description: Description of what's being done

    Returns:
        Task ID for tracking updates
    """
    return _tracker_functions['start'](agent_type, description)


def track_update(task_id: str, description: str) -> None:
    """
    Update a tracked operation's status.

    Args:
        task_id: Task ID from track_start
        description: Updated status description
    """
    _tracker_functions['update'](task_id, description)


def track_complete(task_id: str, message: Optional[str] = None) -> None:
    """
    Mark a tracked operation as complete.

    Args:
        task_id: Task ID from track_start
        message: Optional completion message
    """
    _tracker_functions['complete'](task_id, message)


def track_fail(task_id: str, error: str) -> None:
    """
    Mark a tracked operation as failed.

    Args:
        task_id: Task ID from track_start
        error: Error message describing the failure
    """
    _tracker_functions['fail'](task_id, error)


def track_operation(agent_type: str, operation_name: str) -> Callable:
    """
    Decorator to automatically track operations.

    Usage:
        @track_operation("vision-system", "Grid detection")
        def detect_grid(self, image):
            # ... detection code ...
            return grid_info

    Args:
        agent_type: Type of agent (e.g., 'vision-system', 'tile-classifier')
        operation_name: Name of the operation being performed

    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            if not TRACKING_ENABLED:
                return func(*args, **kwargs)

            task_id = track_start(agent_type, f"{operation_name} starting...")
            try:
                result = func(*args, **kwargs)
                track_complete(task_id, f"{operation_name} complete")
                return result
            except Exception as e:
                track_fail(task_id, str(e))
                raise
        return wrapper
    return decorator


class TrackedOperation:
    """
    Context manager for tracking operations with automatic cleanup.

    Usage:
        with TrackedOperation("vision-system", "Detecting grid") as tracker:
            # Do work...
            grid = detect_grid(image)

            # Update progress
            tracker.update(f"Detected {grid.rows}x{grid.cols} grid")

            # Complete automatically on exit
    """

    def __init__(self, agent_type: str, description: str):
        """
        Initialize tracked operation.

        Args:
            agent_type: Type of agent performing the operation
            description: Description of what's being done
        """
        self.agent_type = agent_type
        self.description = description
        self.task_id: Optional[str] = None
        self.completed = False

    def __enter__(self) -> 'TrackedOperation':
        """Start tracking."""
        self.task_id = track_start(self.agent_type, self.description)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        """Complete or fail tracking based on exception."""
        if exc_type is not None:
            # Exception occurred
            track_fail(self.task_id, str(exc_val))
            return False  # Re-raise exception
        elif not self.completed:
            # Normal completion
            track_complete(self.task_id, f"{self.description} complete")
        return True

    def update(self, description: str) -> None:
        """
        Update operation progress.

        Args:
            description: Updated status description
        """
        if self.task_id:
            track_update(self.task_id, description)

    def complete(self, message: Optional[str] = None) -> None:
        """
        Manually mark operation as complete.

        Args:
            message: Optional completion message
        """
        if self.task_id:
            track_complete(self.task_id, message)
            self.completed = True


def is_tracking_enabled() -> bool:
    """
    Check if tracking is currently enabled.

    Returns:
        True if tracking is enabled, False otherwise
    """
    return TRACKING_ENABLED


# Export main functions
__all__ = [
    'track_start',
    'track_update',
    'track_complete',
    'track_fail',
    'track_operation',
    'TrackedOperation',
    'is_tracking_enabled',
    'TRACKING_ENABLED'
]
