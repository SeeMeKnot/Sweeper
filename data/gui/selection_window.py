"""
Region selection window for screen capture.

Provides a fullscreen transparent window where users can draw a rectangle.
"""

import tkinter as tk
from typing import Optional, Tuple
import logging


class SelectionWindow:
    """Fullscreen window for selecting screen regions."""

    def __init__(self, root: tk.Tk):
        """
        Initialize selection window.

        Args:
            root: Parent tkinter window
        """
        self.root = root
        self.logger = logging.getLogger(__name__)

        self.window: Optional[tk.Toplevel] = None
        self.canvas: Optional[tk.Canvas] = None

        self.start_x: Optional[int] = None
        self.start_y: Optional[int] = None
        self.rect_id: Optional[int] = None
        self.selected_region: Optional[Tuple[int, int, int, int]] = None

    def select_region(self) -> Optional[Tuple[int, int, int, int]]:
        """
        Show fullscreen selection window and wait for user to draw rectangle.

        Returns:
            Tuple of (x1, y1, x2, y2) or None if cancelled
        """
        # Create fullscreen window
        self.window = tk.Toplevel(self.root)
        self.window.attributes('-fullscreen', True)
        self.window.attributes('-alpha', 0.3)  # Semi-transparent
        self.window.attributes('-topmost', True)

        # Create canvas
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_screenheight()

        self.canvas = tk.Canvas(
            self.window,
            width=screen_width,
            height=screen_height,
            bg='black',
            highlightthickness=0,
            cursor='crosshair'
        )
        self.canvas.pack()

        # Instructions
        self.canvas.create_text(
            screen_width // 2,
            50,
            text="Draw a rectangle around the Minesweeper board\n"
                 "Press ESC to cancel",
            fill='white',
            font=('Arial', 16),
            tags='instructions'
        )

        # Bind events
        self.canvas.bind('<Button-1>', self._on_press)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_release)
        self.window.bind('<Escape>', self._on_cancel)

        # Reset state
        self.selected_region = None

        # Wait for selection
        self.window.wait_window()

        return self.selected_region

    def _on_press(self, event):
        """Handle mouse button press."""
        self.start_x = event.x
        self.start_y = event.y

        # Create rectangle
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y,
            self.start_x, self.start_y,
            outline='green',
            width=2
        )

    def _on_drag(self, event):
        """Handle mouse drag."""
        if self.rect_id is None:
            return

        # Update rectangle
        self.canvas.coords(
            self.rect_id,
            self.start_x, self.start_y,
            event.x, event.y
        )

    def _on_release(self, event):
        """Handle mouse button release."""
        if self.start_x is None or self.start_y is None:
            return

        # Calculate final region
        x1 = min(self.start_x, event.x)
        y1 = min(self.start_y, event.y)
        x2 = max(self.start_x, event.x)
        y2 = max(self.start_y, event.y)

        # Validate region size
        if (x2 - x1) < 50 or (y2 - y1) < 50:
            self.logger.warning("Selected region too small")
            self._on_cancel(None)
            return

        self.selected_region = (x1, y1, x2, y2)

        # Close window
        self.window.destroy()

    def _on_cancel(self, event):
        """Handle ESC key press."""
        self.selected_region = None
        self.window.destroy()
