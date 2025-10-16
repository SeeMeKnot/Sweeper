"""
Minesweeper Analyzer - Main Entry Point

This is the prototype version of the Minesweeper Analyzer application.
It captures, analyzes, and solves Minesweeper boards using computer vision
and probability algorithms.
"""

import tkinter as tk
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from gui.app_window import AppWindow
from utils.logger import setup_logger


def main():
    """Main entry point for the application."""
    logger = setup_logger()
    logger.info("Starting Minesweeper Analyzer v0.1.0")

    try:
        # Create main window
        root = tk.Tk()
        app = AppWindow(root)

        # Start event loop
        root.mainloop()

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)

    logger.info("Application closed")


if __name__ == "__main__":
    main()
