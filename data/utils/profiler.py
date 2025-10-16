"""
Performance profiling utilities for Minesweeper Analyzer.

Provides decorators and context managers for measuring execution time,
memory usage, and other performance metrics.
"""

import time
import logging
from functools import wraps
from typing import Callable, Any, Dict, Optional
from contextlib import contextmanager
import psutil
import os


logger = logging.getLogger(__name__)


# ============================================================================
# GLOBAL PROFILING STATE
# ============================================================================

# Store profiling results
_profiling_results: Dict[str, Dict[str, Any]] = {}
_profiling_enabled = True


def enable_profiling():
    """Enable profiling globally."""
    global _profiling_enabled
    _profiling_enabled = True
    logger.info("Profiling enabled")


def disable_profiling():
    """Disable profiling globally."""
    global _profiling_enabled
    _profiling_enabled = False
    logger.info("Profiling disabled")


def is_profiling_enabled() -> bool:
    """Check if profiling is enabled."""
    return _profiling_enabled


def get_profiling_results() -> Dict[str, Dict[str, Any]]:
    """
    Get all profiling results.

    Returns:
        Dictionary mapping function names to profiling statistics
    """
    return _profiling_results.copy()


def clear_profiling_results():
    """Clear all profiling results."""
    global _profiling_results
    _profiling_results = {}
    logger.info("Profiling results cleared")


def print_profiling_summary():
    """Print a summary of all profiling results."""
    if not _profiling_results:
        logger.info("No profiling data available")
        return

    logger.info("\n" + "=" * 80)
    logger.info("PERFORMANCE PROFILING SUMMARY")
    logger.info("=" * 80)

    # Sort by total time
    sorted_results = sorted(
        _profiling_results.items(),
        key=lambda x: x[1].get('total_time', 0),
        reverse=True
    )

    for func_name, stats in sorted_results:
        calls = stats.get('calls', 0)
        total_time = stats.get('total_time', 0)
        avg_time = total_time / calls if calls > 0 else 0
        min_time = stats.get('min_time', 0)
        max_time = stats.get('max_time', 0)

        logger.info(f"\n{func_name}:")
        logger.info(f"  Calls:      {calls}")
        logger.info(f"  Total:      {total_time:.3f}s")
        logger.info(f"  Average:    {avg_time:.3f}s")
        logger.info(f"  Min:        {min_time:.3f}s")
        logger.info(f"  Max:        {max_time:.3f}s")

        if 'memory_delta' in stats:
            logger.info(f"  Memory Δ:   {stats['memory_delta']:.2f} MB")

    logger.info("=" * 80 + "\n")


# ============================================================================
# TIME PROFILING
# ============================================================================

def profile(func: Optional[Callable] = None, *, name: Optional[str] = None):
    """
    Decorator to profile function execution time.

    Can be used with or without arguments:
        @profile
        def my_func(): ...

        @profile(name="custom_name")
        def my_func(): ...

    Args:
        func: Function to profile
        name: Custom name for profiling results (defaults to function name)

    Returns:
        Decorated function
    """
    def decorator(f: Callable) -> Callable:
        profile_name = name or f.__name__

        @wraps(f)
        def wrapper(*args, **kwargs):
            if not _profiling_enabled:
                return f(*args, **kwargs)

            start_time = time.perf_counter()

            try:
                result = f(*args, **kwargs)
                return result
            finally:
                elapsed = time.perf_counter() - start_time

                # Update statistics
                if profile_name not in _profiling_results:
                    _profiling_results[profile_name] = {
                        'calls': 0,
                        'total_time': 0.0,
                        'min_time': float('inf'),
                        'max_time': 0.0
                    }

                stats = _profiling_results[profile_name]
                stats['calls'] += 1
                stats['total_time'] += elapsed
                stats['min_time'] = min(stats['min_time'], elapsed)
                stats['max_time'] = max(stats['max_time'], elapsed)

                # Log if function is slow
                if elapsed > 1.0:
                    logger.warning(
                        f"{profile_name} took {elapsed:.3f}s (slow!)"
                    )
                else:
                    logger.debug(f"{profile_name} took {elapsed:.3f}s")

        return wrapper

    # Handle both @profile and @profile()
    if func is None:
        return decorator
    else:
        return decorator(func)


@contextmanager
def profile_context(name: str, log_result: bool = True):
    """
    Context manager for profiling a code block.

    Usage:
        with profile_context("my_operation"):
            # Code to profile
            ...

    Args:
        name: Name for this profiling context
        log_result: Whether to log the result

    Yields:
        None
    """
    if not _profiling_enabled:
        yield
        return

    start_time = time.perf_counter()

    try:
        yield
    finally:
        elapsed = time.perf_counter() - start_time

        # Update statistics
        if name not in _profiling_results:
            _profiling_results[name] = {
                'calls': 0,
                'total_time': 0.0,
                'min_time': float('inf'),
                'max_time': 0.0
            }

        stats = _profiling_results[name]
        stats['calls'] += 1
        stats['total_time'] += elapsed
        stats['min_time'] = min(stats['min_time'], elapsed)
        stats['max_time'] = max(stats['max_time'], elapsed)

        if log_result:
            if elapsed > 1.0:
                logger.warning(f"{name} took {elapsed:.3f}s (slow!)")
            else:
                logger.debug(f"{name} took {elapsed:.3f}s")


# ============================================================================
# MEMORY PROFILING
# ============================================================================

def get_process_memory_mb() -> float:
    """
    Get current process memory usage in MB.

    Returns:
        Memory usage in megabytes
    """
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024


@contextmanager
def profile_memory(name: str, log_result: bool = True):
    """
    Context manager for profiling memory usage.

    Usage:
        with profile_memory("my_operation"):
            # Code to profile
            ...

    Args:
        name: Name for this profiling context
        log_result: Whether to log the result

    Yields:
        None
    """
    if not _profiling_enabled:
        yield
        return

    memory_before = get_process_memory_mb()

    try:
        yield
    finally:
        memory_after = get_process_memory_mb()
        memory_delta = memory_after - memory_before

        # Update statistics
        if name not in _profiling_results:
            _profiling_results[name] = {
                'calls': 0,
                'memory_delta': 0.0
            }

        stats = _profiling_results[name]
        stats['calls'] = stats.get('calls', 0) + 1
        stats['memory_delta'] = stats.get('memory_delta', 0.0) + memory_delta

        if log_result:
            if memory_delta > 10:
                logger.warning(
                    f"{name} used {memory_delta:.2f} MB (high memory usage!)"
                )
            else:
                logger.debug(f"{name} used {memory_delta:.2f} MB")


def profile_with_memory(func: Optional[Callable] = None, *, name: Optional[str] = None):
    """
    Decorator to profile both time and memory usage.

    Args:
        func: Function to profile
        name: Custom name for profiling results

    Returns:
        Decorated function
    """
    def decorator(f: Callable) -> Callable:
        profile_name = name or f.__name__

        @wraps(f)
        def wrapper(*args, **kwargs):
            if not _profiling_enabled:
                return f(*args, **kwargs)

            start_time = time.perf_counter()
            memory_before = get_process_memory_mb()

            try:
                result = f(*args, **kwargs)
                return result
            finally:
                elapsed = time.perf_counter() - start_time
                memory_after = get_process_memory_mb()
                memory_delta = memory_after - memory_before

                # Update statistics
                if profile_name not in _profiling_results:
                    _profiling_results[profile_name] = {
                        'calls': 0,
                        'total_time': 0.0,
                        'min_time': float('inf'),
                        'max_time': 0.0,
                        'memory_delta': 0.0
                    }

                stats = _profiling_results[profile_name]
                stats['calls'] += 1
                stats['total_time'] += elapsed
                stats['min_time'] = min(stats['min_time'], elapsed)
                stats['max_time'] = max(stats['max_time'], elapsed)
                stats['memory_delta'] += memory_delta

                logger.debug(
                    f"{profile_name}: {elapsed:.3f}s, {memory_delta:.2f} MB"
                )

        return wrapper

    if func is None:
        return decorator
    else:
        return decorator(func)


# ============================================================================
# BATCH PROFILING
# ============================================================================

class BatchProfiler:
    """
    Profiler for batch operations.

    Tracks total time, item count, and throughput.
    """

    def __init__(self, name: str):
        """
        Initialize batch profiler.

        Args:
            name: Name for this batch operation
        """
        self.name = name
        self.start_time = None
        self.item_count = 0

    def __enter__(self):
        """Start profiling."""
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """End profiling and log results."""
        if self.start_time is None:
            return

        elapsed = time.perf_counter() - self.start_time
        throughput = self.item_count / elapsed if elapsed > 0 else 0

        logger.info(
            f"{self.name}: {self.item_count} items in {elapsed:.3f}s "
            f"({throughput:.1f} items/sec)"
        )

    def increment(self, count: int = 1):
        """
        Increment the item counter.

        Args:
            count: Number of items to add
        """
        self.item_count += count


# ============================================================================
# PERFORMANCE ASSERTIONS
# ============================================================================

class PerformanceAssertion:
    """
    Assert that an operation completes within a time budget.

    Raises:
        AssertionError if operation exceeds time budget
    """

    def __init__(self, name: str, max_seconds: float, warn_only: bool = False):
        """
        Initialize performance assertion.

        Args:
            name: Name of the operation
            max_seconds: Maximum allowed time in seconds
            warn_only: If True, only warn instead of raising exception
        """
        self.name = name
        self.max_seconds = max_seconds
        self.warn_only = warn_only
        self.start_time = None

    def __enter__(self):
        """Start timing."""
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Check if operation completed within budget."""
        if self.start_time is None:
            return

        elapsed = time.perf_counter() - self.start_time

        if elapsed > self.max_seconds:
            message = (
                f"{self.name} exceeded time budget: "
                f"{elapsed:.3f}s > {self.max_seconds:.3f}s"
            )

            if self.warn_only:
                logger.warning(message)
            else:
                raise AssertionError(message)


# ============================================================================
# SIMPLE TIMER
# ============================================================================

class Timer:
    """
    Simple timer for measuring elapsed time.

    Usage:
        timer = Timer()
        # ... do work ...
        print(f"Elapsed: {timer.elapsed():.3f}s")
    """

    def __init__(self):
        """Initialize timer."""
        self.start_time = time.perf_counter()

    def elapsed(self) -> float:
        """
        Get elapsed time in seconds.

        Returns:
            Elapsed time in seconds
        """
        return time.perf_counter() - self.start_time

    def reset(self):
        """Reset the timer."""
        self.start_time = time.perf_counter()

    def __str__(self) -> str:
        """String representation showing elapsed time."""
        return f"{self.elapsed():.3f}s"
