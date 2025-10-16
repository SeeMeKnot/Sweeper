"""
Logging utilities for Minesweeper Analyzer.
"""

import logging
import sys
from pathlib import Path


def setup_logger(
    name: str = None,
    level: int = logging.INFO,
    log_file: str = None
) -> logging.Logger:
    """
    Setup and configure logger.

    Args:
        name: Logger name (None = root logger)
        level: Logging level
        log_file: Optional log file path

    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Remove existing handlers
    logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def log_board_state(board_state) -> str:
    """
    Format board state for logging.

    Args:
        board_state: BoardState object

    Returns:
        Formatted string
    """
    return board_state.to_string()
