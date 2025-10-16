"""
Automated test for overlay click-through API functionality.

This script tests the Windows API calls without requiring user interaction.
"""

import tkinter as tk
import logging
import sys
from pathlib import Path
import ctypes
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.overlay_window import OverlayWindow
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class MockGridInfo:
    """Mock GridInfo for testing."""

    def __init__(self):
        self.rows = 3
        self.cols = 3
        self.tile_size = (40, 40)
        self.tile_positions = np.zeros((3, 3, 2), dtype=int)
        for row in range(3):
            for col in range(3):
                self.tile_positions[row, col] = [col * 50 + 50, row * 50 + 50]


def test_click_through_api():
    """Test the click-through functionality programmatically."""

    logger.info("=" * 70)
    logger.info("AUTOMATED CLICK-THROUGH API TEST")
    logger.info("=" * 70)

    # Create root window (required for Toplevel)
    root = tk.Tk()
    root.title("Test Root")
    root.geometry("400x400+100+100")
    root.withdraw()  # Hide the root window

    # Update to ensure window is created
    root.update_idletasks()
    root.update()

    try:
        # Create overlay
        logger.info("\nCreating overlay window...")
        overlay = OverlayWindow()

        # Create mock grid info
        grid_info = MockGridInfo()

        # Define screen region
        screen_region = (100, 100, 400, 400)

        # Create overlay window
        overlay.create_overlay(grid_info, screen_region)

        # Give it a moment to fully create
        time.sleep(0.2)

        # Now let's manually verify the window style
        logger.info("\n" + "=" * 70)
        logger.info("MANUAL VERIFICATION OF WINDOW STYLE")
        logger.info("=" * 70)

        hwnd = overlay.window.winfo_id()
        logger.info(f"Window handle: {hwnd} (0x{hwnd:X})")

        # Windows constants
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TRANSPARENT = 0x00000020

        # Get window style
        user32 = ctypes.windll.user32
        current_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)

        logger.info(f"Current extended style: 0x{current_style:08X}")

        # Check flags
        has_layered = bool(current_style & WS_EX_LAYERED)
        has_transparent = bool(current_style & WS_EX_TRANSPARENT)

        logger.info(f"WS_EX_LAYERED (0x{WS_EX_LAYERED:08X}): {has_layered}")
        logger.info(f"WS_EX_TRANSPARENT (0x{WS_EX_TRANSPARENT:08X}): {has_transparent}")

        # Get all extended style flags
        logger.info("\nAll extended style flags set:")
        extended_styles = {
            "WS_EX_DLGMODALFRAME": 0x00000001,
            "WS_EX_NOPARENTNOTIFY": 0x00000004,
            "WS_EX_TOPMOST": 0x00000008,
            "WS_EX_ACCEPTFILES": 0x00000010,
            "WS_EX_TRANSPARENT": 0x00000020,
            "WS_EX_MDICHILD": 0x00000040,
            "WS_EX_TOOLWINDOW": 0x00000080,
            "WS_EX_WINDOWEDGE": 0x00000100,
            "WS_EX_CLIENTEDGE": 0x00000200,
            "WS_EX_CONTEXTHELP": 0x00000400,
            "WS_EX_RIGHT": 0x00001000,
            "WS_EX_RTLREADING": 0x00002000,
            "WS_EX_LEFTSCROLLBAR": 0x00004000,
            "WS_EX_CONTROLPARENT": 0x00010000,
            "WS_EX_STATICEDGE": 0x00020000,
            "WS_EX_APPWINDOW": 0x00040000,
            "WS_EX_LAYERED": 0x00080000,
            "WS_EX_NOINHERITLAYOUT": 0x00100000,
            "WS_EX_LAYOUTRTL": 0x00400000,
            "WS_EX_COMPOSITED": 0x02000000,
            "WS_EX_NOACTIVATE": 0x08000000,
        }

        for name, value in extended_styles.items():
            if current_style & value:
                logger.info(f"  - {name} (0x{value:08X})")

        # Test result
        logger.info("\n" + "=" * 70)
        logger.info("TEST RESULT")
        logger.info("=" * 70)

        if has_layered and has_transparent:
            logger.info("SUCCESS: Both WS_EX_LAYERED and WS_EX_TRANSPARENT are set!")
            logger.info("Click-through functionality should be working.")
            result = True
        else:
            logger.error("FAILURE: Required flags are not set!")
            if not has_layered:
                logger.error("  - WS_EX_LAYERED is MISSING")
            if not has_transparent:
                logger.error("  - WS_EX_TRANSPARENT is MISSING")
            result = False

        # Keep window visible for a moment
        logger.info("\nKeeping overlay visible for 2 seconds...")
        overlay.window.update()
        time.sleep(2)

        # Cleanup
        logger.info("\nCleaning up...")
        overlay.destroy()
        root.destroy()

        logger.info("=" * 70)
        return result

    except Exception as e:
        logger.error(f"Test failed with exception: {e}")
        import traceback
        logger.error(traceback.format_exc())
        root.destroy()
        return False


def main():
    """Main entry point."""
    try:
        success = test_click_through_api()

        logger.info("\n" + "=" * 70)
        logger.info("FINAL RESULT")
        logger.info("=" * 70)

        if success:
            logger.info("Test PASSED: Click-through is properly configured!")
            return 0
        else:
            logger.error("Test FAILED: Click-through is not working properly!")
            return 1

    except Exception as e:
        logger.error(f"Test crashed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
