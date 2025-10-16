"""
Test script for overlay click-through functionality.

This script creates a simple test scenario with:
1. A background window with clickable buttons
2. An overlay window on top with click-through enabled
3. Visual feedback to verify clicks are passing through
"""

import tkinter as tk
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.overlay_window import OverlayWindow
import numpy as np

# Configure logging to see all debug messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class MockGridInfo:
    """Mock GridInfo for testing."""

    def __init__(self):
        # Create a simple 3x3 grid
        self.rows = 3
        self.cols = 3
        self.tile_size = (40, 40)  # 40x40 pixel tiles

        # Create tile positions (center points)
        self.tile_positions = np.zeros((3, 3, 2), dtype=int)
        for row in range(3):
            for col in range(3):
                # Center points, relative to overlay region
                self.tile_positions[row, col] = [
                    col * 50 + 50,  # 50 pixel spacing
                    row * 50 + 50
                ]


class ClickThroughTest:
    """Test harness for overlay click-through functionality."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Click-Through Test")
        self.root.geometry("400x400+100+100")

        # Counter for clicks
        self.click_count = 0

        # Create UI
        self.create_ui()

        # Overlay window
        self.overlay = None

        logger.info("=" * 70)
        logger.info("CLICK-THROUGH TEST INITIALIZED")
        logger.info("=" * 70)

    def create_ui(self):
        """Create the test UI."""
        # Title
        title = tk.Label(
            self.root,
            text="Overlay Click-Through Test",
            font=('Arial', 16, 'bold'),
            bg='#e0e0e0',
            pady=10
        )
        title.pack(fill='x')

        # Instructions
        instructions = tk.Label(
            self.root,
            text=(
                "Instructions:\n"
                "1. Click 'Create Overlay' to show the transparent overlay\n"
                "2. Try clicking the buttons below through the overlay\n"
                "3. If click-through works, the click counter will increment\n"
                "4. The overlay should be visible but not block clicks"
            ),
            justify='left',
            bg='white',
            pady=10,
            padx=10
        )
        instructions.pack(fill='both', padx=10, pady=5)

        # Button frame
        button_frame = tk.Frame(self.root, bg='lightblue', pady=20)
        button_frame.pack(fill='both', expand=True, padx=10, pady=10)

        # Test button
        test_btn = tk.Button(
            button_frame,
            text="Click Me!",
            command=self.on_test_click,
            font=('Arial', 14, 'bold'),
            bg='#4CAF50',
            fg='white',
            pady=10,
            padx=20
        )
        test_btn.pack(pady=10)

        # Click counter
        self.counter_label = tk.Label(
            button_frame,
            text=f"Clicks: {self.click_count}",
            font=('Arial', 12),
            bg='lightblue'
        )
        self.counter_label.pack(pady=5)

        # Status label
        self.status_label = tk.Label(
            button_frame,
            text="Status: No overlay",
            font=('Arial', 10),
            bg='lightblue',
            fg='blue'
        )
        self.status_label.pack(pady=5)

        # Control buttons
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)

        create_btn = tk.Button(
            control_frame,
            text="Create Overlay",
            command=self.create_overlay,
            bg='#2196F3',
            fg='white',
            padx=10
        )
        create_btn.pack(side='left', padx=5)

        destroy_btn = tk.Button(
            control_frame,
            text="Destroy Overlay",
            command=self.destroy_overlay,
            bg='#f44336',
            fg='white',
            padx=10
        )
        destroy_btn.pack(side='left', padx=5)

        quit_btn = tk.Button(
            control_frame,
            text="Quit",
            command=self.root.quit,
            bg='#9E9E9E',
            fg='white',
            padx=10
        )
        quit_btn.pack(side='left', padx=5)

    def on_test_click(self):
        """Handle test button click."""
        self.click_count += 1
        self.counter_label.config(text=f"Clicks: {self.click_count}")

        if self.overlay and self.overlay.window:
            self.status_label.config(
                text="Status: CLICK-THROUGH WORKING!",
                fg='green'
            )
            logger.info(f"Click registered through overlay! Total clicks: {self.click_count}")
        else:
            self.status_label.config(
                text="Status: No overlay active",
                fg='blue'
            )
            logger.info(f"Click registered (no overlay). Total clicks: {self.click_count}")

    def create_overlay(self):
        """Create the overlay window."""
        logger.info("\n" + "=" * 70)
        logger.info("CREATING OVERLAY WINDOW")
        logger.info("=" * 70)

        if self.overlay and self.overlay.window:
            logger.warning("Overlay already exists, destroying old one first")
            self.destroy_overlay()

        # Get root window position
        self.root.update_idletasks()
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        width = self.root.winfo_width()
        height = self.root.winfo_height()

        # Create screen region that covers the root window
        screen_region = (x, y, x + width, y + height)

        logger.info(f"Root window position: ({x}, {y})")
        logger.info(f"Root window size: {width}x{height}")
        logger.info(f"Overlay region: {screen_region}")

        # Create mock grid info
        grid_info = MockGridInfo()

        # Create overlay
        self.overlay = OverlayWindow()
        self.overlay.create_overlay(grid_info, screen_region)

        # Create sample probabilities
        probabilities = np.array([
            [0.1, 0.3, 0.5],
            [0.2, 0.0, 0.7],
            [0.4, 0.6, 0.9]
        ])

        self.overlay.update_probabilities(probabilities)

        self.status_label.config(
            text="Status: Overlay created - Try clicking!",
            fg='orange'
        )

        logger.info("Overlay window created successfully")
        logger.info("Try clicking the 'Click Me!' button through the overlay")
        logger.info("=" * 70 + "\n")

    def destroy_overlay(self):
        """Destroy the overlay window."""
        if self.overlay:
            logger.info("Destroying overlay window")
            self.overlay.destroy()
            self.overlay = None
            self.status_label.config(
                text="Status: Overlay destroyed",
                fg='red'
            )
        else:
            logger.warning("No overlay to destroy")

    def run(self):
        """Run the test."""
        logger.info("\n" + "=" * 70)
        logger.info("STARTING CLICK-THROUGH TEST")
        logger.info("=" * 70)
        logger.info("Window created. Click 'Create Overlay' to begin test.")
        logger.info("=" * 70 + "\n")

        self.root.mainloop()

        logger.info("\n" + "=" * 70)
        logger.info("TEST COMPLETE")
        logger.info(f"Total clicks registered: {self.click_count}")
        logger.info("=" * 70 + "\n")


def main():
    """Main entry point."""
    try:
        test = ClickThroughTest()
        test.run()
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
