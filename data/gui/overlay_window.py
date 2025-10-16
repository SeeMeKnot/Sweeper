"""
Transparent overlay window for displaying probability heatmap.

Provides a click-through, semi-transparent overlay positioned over the game board.
"""

import tkinter as tk
import numpy as np
import logging
from typing import Optional, Tuple
import time


class OverlayWindow:
    """Transparent, click-through overlay for probability display."""

    def __init__(self):
        """Initialize overlay window."""
        self.logger = logging.getLogger(__name__)
        self.window: Optional[tk.Toplevel] = None
        self.canvas: Optional[tk.Canvas] = None
        self.grid_info = None
        self.screen_region = None

    def create_overlay(self, grid_info, screen_region: Tuple[int, int, int, int]):
        """
        Create the overlay window.

        Args:
            grid_info: GridInfo object with board structure
            screen_region: (x1, y1, x2, y2) of captured region
        """
        self.grid_info = grid_info
        self.screen_region = screen_region

        x1, y1, x2, y2 = screen_region
        width = x2 - x1
        height = y2 - y1

        # Create toplevel window
        self.window = tk.Toplevel()
        self.window.title("Overlay")

        # Remove window decorations
        self.window.overrideredirect(True)

        # Set topmost and use a unique color for transparency
        self.window.attributes('-topmost', True)
        # Use a unique color that won't appear in the overlay (magenta)
        self.window.attributes('-transparentcolor', '#FF00FF')

        # Position window
        self.window.geometry(f"{width}x{height}+{x1}+{y1}")

        # Create canvas with the transparent color as background
        self.canvas = tk.Canvas(
            self.window,
            width=width,
            height=height,
            highlightthickness=0,
            bg='#FF00FF'  # Magenta - will be made transparent
        )
        self.canvas.pack()

        # Force window to update and become fully realized
        # This is critical - the window must be fully created before API calls
        self.window.update_idletasks()
        self.window.update()

        # Give Windows a moment to fully realize the window
        time.sleep(0.05)

        # Make click-through (Windows) - must be called after window is fully created
        self._make_click_through()

        self.logger.info(f"Overlay created at ({x1}, {y1}) with size {width}x{height}")

    def update_probabilities(self, probabilities: np.ndarray):
        """
        Update overlay with new probability heatmap.

        Args:
            probabilities: 2D array of mine probabilities (0.0 to 1.0)
        """
        if self.canvas is None or self.grid_info is None:
            self.logger.warning("Overlay not initialized")
            return

        # Clear canvas
        self.canvas.delete("all")

        # Draw heatmap
        self.draw_heatmap(probabilities)

    def draw_number_grid(self, board_state):
        """
        Draw colored grid based on recognized tile numbers.

        Args:
            board_state: BoardState object with classified tiles
        """
        if self.canvas is None or self.grid_info is None:
            self.logger.warning("Overlay not initialized")
            return

        # Clear canvas
        self.canvas.delete("all")

        rows, cols = board_state.rows, board_state.cols

        for row in range(rows):
            for col in range(cols):
                # Get tile state and value
                tile_state, tile_value = board_state.get_tile(row, col)

                # Get tile position
                x, y = self.grid_info.tile_positions[row, col]
                tile_w, tile_h = self.grid_info.tile_size

                # Convert to overlay coordinates
                x1, y1, _, _ = self.screen_region
                x_rel = x - x1 - tile_w // 2
                y_rel = y - y1 - tile_h // 2

                # Determine color and label based on tile state/value
                color, text_label, text_color = self._tile_to_color(tile_state.value, tile_value)

                # Draw outline only (no fill to keep transparent)
                self.canvas.create_rectangle(
                    x_rel, y_rel,
                    x_rel + tile_w, y_rel + tile_h,
                    fill='',  # No fill - transparent
                    outline=color,
                    width=2
                )

                # Draw label
                if text_label:
                    text_x = x_rel + tile_w // 2
                    text_y = y_rel + tile_h // 2

                    # Draw text with shadow for better visibility
                    self.canvas.create_text(
                        text_x + 1, text_y + 1,
                        text=text_label,
                        fill='black',
                        font=('Arial', 12, 'bold')
                    )
                    self.canvas.create_text(
                        text_x, text_y,
                        text=text_label,
                        fill=text_color,
                        font=('Arial', 12, 'bold')
                    )

    def draw_heatmap(self, probabilities: np.ndarray):
        """
        Draw colored rectangles based on probabilities.

        Args:
            probabilities: 2D array of mine probabilities
        """
        rows, cols = probabilities.shape

        # Find safest tile
        safest_pos = None
        safest_prob = 1.0
        for row in range(rows):
            for col in range(cols):
                prob = probabilities[row, col]
                if 0 <= prob < safest_prob:
                    safest_prob = prob
                    safest_pos = (row, col)

        for row in range(rows):
            for col in range(cols):
                prob = probabilities[row, col]

                # Skip if probability is unknown
                if prob < 0:
                    continue

                # Get tile position
                x, y = self.grid_info.tile_positions[row, col]
                tile_w, tile_h = self.grid_info.tile_size

                # Convert to overlay coordinates
                x1, y1, _, _ = self.screen_region
                x_rel = x - x1 - tile_w // 2
                y_rel = y - y1 - tile_h // 2

                # Calculate color (green = safe, red = danger)
                color = self._probability_to_color(prob)

                # Check if this is the safest tile
                is_safest = (row, col) == safest_pos
                outline_width = 3 if is_safest else 2

                # Draw rectangle with colored outline (no fill to keep transparent)
                self.canvas.create_rectangle(
                    x_rel, y_rel,
                    x_rel + tile_w, y_rel + tile_h,
                    fill='',  # No fill - transparent
                    outline=color,
                    width=outline_width
                )

                # Draw probability text
                prob_text = f"{int(prob * 100)}%"
                text_x = x_rel + tile_w // 2
                text_y = y_rel + tile_h // 2

                # Draw text with shadow for better visibility
                self.canvas.create_text(
                    text_x + 1, text_y + 1,
                    text=prob_text,
                    fill='black',
                    font=('Arial', 10, 'bold')
                )
                self.canvas.create_text(
                    text_x, text_y,
                    text=prob_text,
                    fill='white',
                    font=('Arial', 10, 'bold')
                )

                # Add star to safest tile
                if is_safest:
                    star_y = y_rel + tile_h + 5
                    self.canvas.create_text(
                        text_x, star_y,
                        text='★ CLICK HERE',
                        fill='#00FF00',
                        font=('Arial', 8, 'bold')
                    )

    def _tile_to_color(self, tile_state: str, tile_value: int):
        """
        Convert tile state and value to color, label, and text color.

        Args:
            tile_state: State of the tile (covered, uncovered, flagged, mine, exploded)
            tile_value: Value of the tile (0-8 for uncovered, -1 otherwise)

        Returns:
            Tuple of (fill_color, text_label, text_color)
        """
        # Map tile states and values to colors
        if tile_state == 'covered':
            return ('#404040', '', 'white')  # Dark gray for covered
        elif tile_state == 'flagged':
            return ('#FF0000', 'F', 'white')  # Red for flag
        elif tile_state == 'mine':
            return ('#000000', 'M', 'orange')  # Black for mine
        elif tile_state == 'exploded':
            return ('#FF4500', 'X', 'white')  # Orange-red for exploded mine
        elif tile_state == 'uncovered':
            # Color code based on number
            if tile_value == 0:
                return ('#808080', '', 'white')  # Gray for empty
            elif tile_value == 1:
                return ('#0080FF', '1', 'white')  # Blue for 1
            elif tile_value == 2:
                return ('#00FF00', '2', 'black')  # Green for 2
            elif tile_value == 3:
                return ('#FF0080', '3', 'white')  # Pink/Magenta for 3
            elif tile_value == 4:
                return ('#8000FF', '4', 'white')  # Purple for 4
            elif tile_value == 5:
                return ('#FF6600', '5', 'white')  # Orange for 5
            elif tile_value == 6:
                return ('#00FFFF', '6', 'black')  # Cyan for 6
            elif tile_value == 7:
                return ('#FFFF00', '7', 'black')  # Yellow for 7
            elif tile_value == 8:
                return ('#FF00FF', '8', 'white')  # Magenta for 8
            else:
                return ('#303030', '?', 'white')  # Dark gray for unknown
        else:
            return ('#303030', '?', 'white')  # Default unknown

    def _probability_to_color(self, prob: float) -> str:
        """
        Convert probability to color.

        Args:
            prob: Probability value (0.0 to 1.0)

        Returns:
            Hex color string
        """
        # Green (safe) to Red (danger)
        if prob < 0.2:
            return '#00FF00'  # Green
        elif prob < 0.4:
            return '#80FF00'  # Yellow-green
        elif prob < 0.6:
            return '#FFFF00'  # Yellow
        elif prob < 0.8:
            return '#FF8000'  # Orange
        else:
            return '#FF0000'  # Red

    def _make_click_through(self):
        """
        Make window click-through using Windows API.

        This function sets the WS_EX_TRANSPARENT extended window style,
        which allows mouse clicks to pass through the window to whatever
        is beneath it. The WS_EX_LAYERED style is also required for
        transparency and alpha blending to work properly.
        """
        try:
            import ctypes

            self.logger.info("Setting up click-through overlay...")

            # Get window handle
            hwnd = self.window.winfo_id()
            if not hwnd:
                self.logger.error("Could not get window handle")
                return

            # Define Windows constants
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            LWA_ALPHA = 0x00000002

            # Get Windows API
            user32 = ctypes.windll.user32

            # Get current style
            current_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            self.logger.info(f"Current style: 0x{current_style:08X}")

            # Set new style with LAYERED and TRANSPARENT flags
            new_style = current_style | WS_EX_LAYERED | WS_EX_TRANSPARENT

            # Apply the new style
            result = user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)

            if result or ctypes.get_last_error() == 0:
                self.logger.info("Window styles applied successfully")
            else:
                self.logger.warning(f"SetWindowLongW may have failed, error: {ctypes.get_last_error()}")

            # Verify the styles were applied
            verify_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            has_transparent = bool(verify_style & WS_EX_TRANSPARENT)
            has_layered = bool(verify_style & WS_EX_LAYERED)

            self.logger.info(f"Verified - LAYERED: {has_layered}, TRANSPARENT: {has_transparent}")

            # Set transparency using Windows API (30% opacity = 77/255)
            alpha_value = int(0.3 * 255)
            lwa_result = user32.SetLayeredWindowAttributes(hwnd, 0, alpha_value, LWA_ALPHA)

            if lwa_result:
                self.logger.info(f"Transparency set to 30% opacity")
            else:
                self.logger.warning("Failed to set transparency attributes")

            # Refresh the window to apply changes
            user32.UpdateWindow(hwnd)
            self.window.update_idletasks()

            if has_transparent and has_layered:
                self.logger.info("Click-through overlay enabled successfully!")
            else:
                self.logger.warning("Click-through may not be working - some flags not set")

        except ImportError as e:
            self.logger.error(f"Could not import ctypes for click-through: {e}")
        except Exception as e:
            self.logger.error(f"Error setting up click-through: {e}")
            import traceback
            self.logger.error(traceback.format_exc())

    def clear_overlay(self):
        """Clear all overlay graphics."""
        if self.canvas:
            self.canvas.delete("all")

    def destroy(self):
        """Destroy overlay window."""
        if self.window:
            self.window.destroy()
            self.window = None
            self.canvas = None
