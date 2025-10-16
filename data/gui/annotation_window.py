"""
Grid annotation window for manual adjustment of detected grid lines.

Provides an interactive interface for users to manually adjust grid lines
on captured minesweeper screenshots, followed by tile labeling.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import numpy as np
import cv2
from typing import Optional, List, Tuple, Dict, Any
import logging
from datetime import datetime
from pathlib import Path
import json
import sys

# Import v2.0 and v3.0 writers
sys.path.append(str(Path(__file__).parent.parent))
from utils.training_data_v2_writer import BoardStateSnapshot, MoveRecord, TrainingDataV2Writer
from utils.training_data_v3_writer import TrainingDataV3Writer


class AnnotationWindow:
    """Interactive window for manually adjusting grid lines and labeling tiles."""

    def __init__(self, parent: tk.Tk, image: Image.Image, h_lines: np.ndarray,
                 v_lines: np.ndarray, screenshot_path: Optional[str] = None):
        """
        Initialize annotation window.

        Args:
            parent: Parent tkinter window
            image: PIL Image to annotate
            h_lines: Auto-detected horizontal line positions
            v_lines: Auto-detected vertical line positions
            screenshot_path: Optional path to original screenshot
        """
        self.parent = parent
        self.original_image = image
        self.screenshot_path = screenshot_path
        self.logger = logging.getLogger(__name__)

        # Store auto-detected lines
        self.auto_h_lines = h_lines.copy()
        self.auto_v_lines = v_lines.copy()

        # User-drawn lines (initially copy of auto-detected)
        self.user_h_lines = h_lines.copy().tolist()
        self.user_v_lines = v_lines.copy().tolist()

        # UI state
        self.line_thickness = 2  # Default thickness
        self.current_mode = "select"  # select, add_h, add_v
        self.selected_line = None  # (type, index) tuple
        self.hover_line = None  # (type, index) tuple
        self.drag_start_pos = None
        self.dragging = False  # Track if currently dragging
        self.zoom_level = 1.0
        self.pan_offset = [0, 0]

        # Tile labeling state
        self.grid_confirmed = False
        self.tile_labels = {}  # (row, col) -> label
        self.color_data = {}  # label -> [list of RGB tuples]
        self.current_label = tk.StringVar(value="none")
        self.label_buttons = []

        # Phase 4: Board state capture (v2.0)
        self.board_state_snapshot = None  # Current board state
        self.enable_board_state_capture = True  # Feature flag
        self.auto_capture_on_label = True  # Automatically update snapshot when labeling

        # History for undo/redo
        self.history = []
        self.history_index = -1
        self.max_history = 10

        # Canvas items tracking - store canvas IDs with line data
        self.canvas_items = {
            'auto_h': [],
            'auto_v': [],
            'user_h': [],  # List of canvas IDs
            'user_v': [],   # List of canvas IDs
            'tile_labels': []  # List of tile label canvas IDs
        }

        # Always use 1:1 scale (no scaling)
        self.scale_factor = 1.0
        self.image_offset_x = 0
        self.image_offset_y = 0

        # Create window
        self.window = tk.Toplevel(parent)
        self.window.title("Grid Annotation - Manual Adjustment + Tile Labeling")
        self.window.geometry("1400x900")

        # Setup UI
        self._create_widgets()
        self._load_image()
        self._save_history()

        # Bind keyboard shortcuts
        self._bind_shortcuts()

        # Track result
        self.result = None  # Will be set when user clicks action button

    def _create_widgets(self):
        """Create and layout all GUI widgets."""
        # Main container
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left panel - Canvas
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Canvas with scrollbars
        canvas_frame = ttk.Frame(left_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg='gray20', cursor='crosshair')
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Scrollbars
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        self.canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)

        # Right panel - Controls with scrollbar
        right_container = ttk.Frame(main_frame, width=300)
        right_container.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right_container.pack_propagate(False)

        # Create canvas for scrolling
        right_canvas = tk.Canvas(right_container, width=280, highlightthickness=0)
        right_scrollbar = ttk.Scrollbar(right_container, orient=tk.VERTICAL, command=right_canvas.yview)
        right_canvas.configure(yscrollcommand=right_scrollbar.set)

        right_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Frame inside canvas to hold all controls
        right_frame = ttk.Frame(right_canvas)
        right_canvas_window = right_canvas.create_window((0, 0), window=right_frame, anchor=tk.NW)

        # Update scroll region when frame changes size
        def _configure_scroll_region(event=None):
            right_canvas.configure(scrollregion=right_canvas.bbox("all"))

        right_frame.bind('<Configure>', _configure_scroll_region)

        # Bind mousewheel to scroll only when over right panel
        def _on_right_panel_mousewheel(event):
            try:
                if right_canvas.winfo_exists():
                    right_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except tk.TclError:
                pass  # Widget destroyed, ignore

        def _bind_right_mousewheel(event):
            right_canvas.bind_all('<MouseWheel>', _on_right_panel_mousewheel)

        def _unbind_right_mousewheel(event):
            right_canvas.unbind_all('<MouseWheel>')

        right_canvas.bind('<Enter>', _bind_right_mousewheel)
        right_canvas.bind('<Leave>', _unbind_right_mousewheel)
        right_frame.bind('<Enter>', _bind_right_mousewheel)
        right_frame.bind('<Leave>', _unbind_right_mousewheel)

        # Workflow status section
        workflow_label = ttk.Label(right_frame, text="Workflow Status", font=('Arial', 10, 'bold'))
        workflow_label.pack(pady=(5, 5))

        self.step_indicator = ttk.Label(
            right_frame,
            text="STEP 1: Adjust Grid Lines",
            font=('Arial', 9, 'bold'),
            foreground='blue',
            background='lightblue',
            relief=tk.RAISED,
            padding=5
        )
        self.step_indicator.pack(fill=tk.X, padx=10, pady=(0, 10))

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)

        # Tools section
        tools_label = ttk.Label(right_frame, text="Drawing Tools", font=('Arial', 10, 'bold'))
        tools_label.pack(pady=(5, 10))

        # Mode buttons
        self.mode_var = tk.StringVar(value="select")

        modes = [
            ("Select/Move (S)", "select"),
            ("Add Horizontal (H)", "add_h"),
            ("Add Vertical (V)", "add_v")
        ]

        self.mode_buttons = []
        for text, mode in modes:
            rb = ttk.Radiobutton(
                right_frame, text=text, value=mode,
                variable=self.mode_var, command=lambda m=mode: self._set_mode(m)
            )
            rb.pack(anchor=tk.W, padx=10)
            self.mode_buttons.append(rb)

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Line thickness slider
        thickness_label = ttk.Label(right_frame, text="Line Thickness:")
        thickness_label.pack(anchor=tk.W, padx=10)

        self.thickness_var = tk.IntVar(value=2)
        thickness_slider = ttk.Scale(
            right_frame, from_=1, to=10, variable=self.thickness_var,
            orient=tk.HORIZONTAL, command=self._on_thickness_change
        )
        thickness_slider.pack(fill=tk.X, padx=10, pady=(0, 5))

        self.thickness_value_label = ttk.Label(right_frame, text="2 px")
        self.thickness_value_label.pack(anchor=tk.W, padx=10)

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Grid info
        info_label = ttk.Label(right_frame, text="Grid Information", font=('Arial', 10, 'bold'))
        info_label.pack(pady=(5, 10))

        self.info_text = tk.Text(right_frame, height=6, width=30, wrap=tk.WORD, state=tk.DISABLED)
        self.info_text.pack(padx=10, pady=(0, 10))

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Edit buttons
        edit_label = ttk.Label(right_frame, text="Edit Actions", font=('Arial', 10, 'bold'))
        edit_label.pack(pady=(5, 10))

        btn_frame1 = ttk.Frame(right_frame)
        btn_frame1.pack(fill=tk.X, padx=10, pady=2)

        self.undo_btn = ttk.Button(btn_frame1, text="Undo (Ctrl+Z)", command=self._undo)
        self.undo_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

        self.redo_btn = ttk.Button(btn_frame1, text="Redo (Ctrl+Y)", command=self._redo)
        self.redo_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

        self.delete_btn = ttk.Button(right_frame, text="Delete Line (Delete)", command=self._delete_selected)
        self.delete_btn.pack(fill=tk.X, padx=10, pady=2)

        self.clear_btn = ttk.Button(right_frame, text="Clear All Lines", command=self._clear_all)
        self.clear_btn.pack(fill=tk.X, padx=10, pady=2)

        self.reset_btn = ttk.Button(right_frame, text="Reset to Auto", command=self._reset_to_auto)
        self.reset_btn.pack(fill=tk.X, padx=10, pady=2)

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Confirm Grid button (new)
        self.confirm_grid_btn = ttk.Button(
            right_frame,
            text="Confirm Grid (Step 2)",
            command=self._confirm_grid_for_labeling,
            style='Accent.TButton'
        )
        self.confirm_grid_btn.pack(fill=tk.X, padx=10, pady=5)

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Phase 4: Board state capture controls
        capture_label = ttk.Label(right_frame, text="Board State (v2.0)", font=('Arial', 10, 'bold'))
        capture_label.pack(pady=(5, 5))

        self.capture_info_label = ttk.Label(
            right_frame,
            text="Auto-capture: Enabled",
            font=('Arial', 8),
            foreground='green'
        )
        self.capture_info_label.pack(pady=(0, 5))

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Tile labeling section (initially hidden/disabled)
        self.label_section_header = ttk.Label(
            right_frame, text="Tile Labels (Step 2)",
            font=('Arial', 10, 'bold'), foreground='gray'
        )
        self.label_section_header.pack(pady=(5, 10))

        # Label buttons (initially disabled)
        labels = [
            ("Empty (0)", "0", "#808080"),
            ("Number 1", "1", "#0080FF"),
            ("Number 2", "2", "#00FF00"),
            ("Number 3", "3", "#FF0080"),
            ("Number 4", "4", "#8000FF"),
            ("Number 5", "5", "#FF8000"),
            ("Number 6", "6", "#00FFFF"),
            ("Number 7", "7", "#404040"),
            ("Number 8", "8", "#C0C0C0"),
            ("Covered", "covered", "#606060"),
            ("Flag", "flag", "#FF0000"),
        ]

        for text, value, color in labels:
            btn = tk.Radiobutton(
                right_frame, text=text, value=value,
                variable=self.current_label,
                bg=color, fg='white' if value not in ['0', 'covered'] else 'black',
                selectcolor=color, activebackground=color,
                font=('Arial', 8, 'bold'), relief=tk.RAISED,
                indicatoron=0, width=26, height=1,
                state=tk.DISABLED
            )
            btn.pack(padx=10, pady=1, fill=tk.X)
            self.label_buttons.append(btn)

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Action buttons - simplified
        apply_btn = ttk.Button(
            right_frame, text="Apply",
            command=self._apply_and_save_all, style='Accent.TButton'
        )
        apply_btn.pack(fill=tk.X, padx=10, pady=2)

        cancel_btn = ttk.Button(right_frame, text="Cancel", command=self._cancel)
        cancel_btn.pack(fill=tk.X, padx=10, pady=2)

        # Status bar at bottom
        status_frame = ttk.Frame(self.window)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)

        self.status_label = ttk.Label(status_frame, text="STEP 1: Adjust grid lines, then click 'Confirm Grid'", relief=tk.SUNKEN)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, pady=2)

        self.coords_label = ttk.Label(status_frame, text="", relief=tk.SUNKEN, width=20)
        self.coords_label.pack(side=tk.RIGHT, padx=2, pady=2)

        # Update UI state
        self._update_ui_state()

    def _load_image(self):
        """Load and display image on canvas at 1:1 scale, centered."""
        # Get canvas size (wait for window to render first)
        self.window.update_idletasks()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        # Use minimum reasonable size if canvas not yet sized
        if canvas_width < 100:
            canvas_width = 1000
        if canvas_height < 100:
            canvas_height = 800

        # Image dimensions at 1:1 scale (no scaling)
        img_width, img_height = self.original_image.size
        self.scale_factor = 1.0

        # Use original image directly
        self.display_image = self.original_image.copy()
        self.photo_image = ImageTk.PhotoImage(self.display_image)

        # Calculate offset to center the image on canvas
        self.image_offset_x = max(0, (canvas_width - img_width) // 2)
        self.image_offset_y = max(0, (canvas_height - img_height) // 2)

        # Display on canvas - centered
        self.canvas_image_id = self.canvas.create_image(
            self.image_offset_x,
            self.image_offset_y,
            anchor=tk.NW,
            image=self.photo_image
        )

        # Set scrollregion to include entire image with centering offset
        scroll_width = max(img_width + 2 * self.image_offset_x, canvas_width)
        scroll_height = max(img_height + 2 * self.image_offset_y, canvas_height)
        self.canvas.configure(scrollregion=(0, 0, scroll_width, scroll_height))

        # Bind mouse events
        self.canvas.bind('<Button-1>', self._on_canvas_click)
        self.canvas.bind('<B1-Motion>', self._on_canvas_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_canvas_release)
        self.canvas.bind('<Motion>', self._on_canvas_motion)
        self.canvas.bind('<Button-3>', self._on_right_click)

        # Bind mouse wheel for zoom (Ctrl + MouseWheel)
        self.canvas.bind('<Control-MouseWheel>', self._on_mouse_wheel)

        # Draw initial grid lines
        self._redraw_lines()

    def _redraw_lines(self):
        """Redraw all grid lines on canvas."""
        # Delete all line-related canvas items using tags
        self.canvas.delete("auto_line")
        self.canvas.delete("user_line")
        self.canvas.delete("highlight")
        self.canvas.delete("tile_label")

        # Clear tracking lists
        self.canvas_items = {
            'auto_h': [],
            'auto_v': [],
            'user_h': [],
            'user_v': [],
            'tile_labels': []
        }

        img_width = self.display_image.width
        img_height = self.display_image.height

        # Draw auto-detected lines (yellow dashed, behind user lines)
        # Scale line positions according to zoom level
        # Horizontal
        for y in self.auto_h_lines:
            y_scaled = int(y * self.scale_factor)
            item_id = self.canvas.create_line(
                self.image_offset_x, y_scaled + self.image_offset_y,
                img_width + self.image_offset_x, y_scaled + self.image_offset_y,
                fill='#FFFF00', width=1, dash=(5, 5),
                tags=('auto_line', 'auto_h')
            )
            self.canvas_items['auto_h'].append(item_id)

        # Vertical
        for x in self.auto_v_lines:
            x_scaled = int(x * self.scale_factor)
            item_id = self.canvas.create_line(
                x_scaled + self.image_offset_x, self.image_offset_y,
                x_scaled + self.image_offset_x, img_height + self.image_offset_y,
                fill='#FFFF00', width=1, dash=(5, 5),
                tags=('auto_line', 'auto_v')
            )
            self.canvas_items['auto_v'].append(item_id)

        # Draw user lines (green solid, on top)
        thickness = self.line_thickness

        # Horizontal
        for i, y in enumerate(self.user_h_lines):
            y_scaled = int(y * self.scale_factor)
            color = '#00FF00'  # Green
            if self.selected_line == ('h', i):
                color = '#FF0000'  # Red when selected
            elif self.hover_line == ('h', i) and not self.dragging:
                color = '#0080FF'  # Blue when hovering (but not while dragging)

            item_id = self.canvas.create_line(
                self.image_offset_x, y_scaled + self.image_offset_y,
                img_width + self.image_offset_x, y_scaled + self.image_offset_y,
                fill=color, width=thickness,
                tags=('user_line', 'user_h', f'user_h_{i}')
            )
            self.canvas_items['user_h'].append(item_id)

        # Vertical
        for i, x in enumerate(self.user_v_lines):
            x_scaled = int(x * self.scale_factor)
            color = '#00FF00'  # Green
            if self.selected_line == ('v', i):
                color = '#FF0000'  # Red when selected
            elif self.hover_line == ('v', i) and not self.dragging:
                color = '#0080FF'  # Blue when hovering (but not while dragging)

            item_id = self.canvas.create_line(
                x_scaled + self.image_offset_x, self.image_offset_y,
                x_scaled + self.image_offset_x, img_height + self.image_offset_y,
                fill=color, width=thickness,
                tags=('user_line', 'user_v', f'user_v_{i}')
            )
            self.canvas_items['user_v'].append(item_id)

        # Draw tile labels if grid is locked
        if self.grid_confirmed:
            self._draw_tile_labels()

        # Ensure proper layering: auto lines at back, user lines on top, labels on top
        self.canvas.tag_lower("auto_line")
        self.canvas.tag_raise("user_line")
        self.canvas.tag_raise("tile_label")

        # Force canvas update to prevent ghosting
        self.canvas.update_idletasks()

        # Update grid info
        self._update_grid_info()

    def _draw_tile_labels(self):
        """Draw tile labels on canvas with visual feedback."""
        color_map = {
            '0': '#808080', '1': '#0080FF', '2': '#00FF00', '3': '#FF0080',
            '4': '#8000FF', '5': '#FF8000', '6': '#00FFFF', '7': '#404040',
            '8': '#C0C0C0', 'covered': '#606060', 'flag': '#FF0000'
        }

        for (row, col), label in self.tile_labels.items():
            # Calculate tile center (scale coordinates)
            if row < len(self.user_h_lines) - 1 and col < len(self.user_v_lines) - 1:
                y1 = self.user_h_lines[row] * self.scale_factor
                y2 = self.user_h_lines[row + 1] * self.scale_factor
                x1 = self.user_v_lines[col] * self.scale_factor
                x2 = self.user_v_lines[col + 1] * self.scale_factor

                cx = (x1 + x2) / 2 + self.image_offset_x
                cy = (y1 + y2) / 2 + self.image_offset_y

                # Draw label
                color = color_map.get(label, 'white')

                # Scale circle size with zoom
                circle_size = int(15 * max(0.5, min(1.5, self.scale_factor)))

                # Draw background circle for better visibility
                item_id = self.canvas.create_oval(
                    cx - circle_size, cy - circle_size, cx + circle_size, cy + circle_size,
                    fill='black', outline=color, width=2,
                    tags='tile_label'
                )
                self.canvas_items['tile_labels'].append(item_id)

                # Draw text (scale font with zoom)
                font_size = int(14 * max(0.5, min(1.5, self.scale_factor)))
                display_text = label if len(label) <= 2 else label[0]
                item_id = self.canvas.create_text(
                    cx, cy,
                    text=display_text,
                    fill=color,
                    font=('Arial', font_size, 'bold'),
                    tags='tile_label'
                )
                self.canvas_items['tile_labels'].append(item_id)

    def _update_single_line(self, line_type: str, line_index: int):
        """
        Update a single line's position efficiently without full redraw.

        Args:
            line_type: 'h' for horizontal, 'v' for vertical
            line_index: Index of the line to update
        """
        img_width = self.display_image.width
        img_height = self.display_image.height
        thickness = self.line_thickness

        # Get the canvas item ID
        if line_type == 'h' and 0 <= line_index < len(self.canvas_items['user_h']):
            item_id = self.canvas_items['user_h'][line_index]
            y = self.user_h_lines[line_index]
            y_scaled = int(y * self.scale_factor)

            # Update line coordinates
            self.canvas.coords(
                item_id,
                self.image_offset_x, y_scaled + self.image_offset_y,
                img_width + self.image_offset_x, y_scaled + self.image_offset_y
            )

            # Update color
            color = '#FF0000' if self.selected_line == ('h', line_index) else '#00FF00'
            self.canvas.itemconfig(item_id, fill=color, width=thickness)

        elif line_type == 'v' and 0 <= line_index < len(self.canvas_items['user_v']):
            item_id = self.canvas_items['user_v'][line_index]
            x = self.user_v_lines[line_index]
            x_scaled = int(x * self.scale_factor)

            # Update line coordinates
            self.canvas.coords(
                item_id,
                x_scaled + self.image_offset_x, self.image_offset_y,
                x_scaled + self.image_offset_x, img_height + self.image_offset_y
            )

            # Update color
            color = '#FF0000' if self.selected_line == ('v', line_index) else '#00FF00'
            self.canvas.itemconfig(item_id, fill=color, width=thickness)

        # Update canvas immediately to prevent ghosting
        self.canvas.update_idletasks()

    def _update_grid_info(self):
        """Update grid information display."""
        h_count = len(self.user_h_lines)
        v_count = len(self.user_v_lines)
        rows = h_count - 1 if h_count > 0 else 0
        cols = v_count - 1 if v_count > 0 else 0

        # Calculate average tile size
        tile_w = 0
        tile_h = 0
        if v_count > 1:
            tile_w = int(np.mean(np.diff(sorted(self.user_v_lines))))
        if h_count > 1:
            tile_h = int(np.mean(np.diff(sorted(self.user_h_lines))))

        info = f"Grid Size: {rows}x{cols}\n"
        info += f"Horizontal Lines: {h_count}\n"
        info += f"Vertical Lines: {v_count}\n"
        info += f"Tile Size: {tile_w}x{tile_h} px\n"
        info += f"Zoom: {self.scale_factor*100:.0f}%"

        if self.grid_confirmed:
            info += f"\n\nLabeled Tiles: {len(self.tile_labels)}"
            # Show label counts
            label_counts = {}
            for label in self.tile_labels.values():
                label_counts[label] = label_counts.get(label, 0) + 1
            if label_counts:
                info += "\nBy type: " + ", ".join([f"{k}:{v}" for k, v in sorted(label_counts.items())])

        self.info_text.configure(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)
        self.info_text.configure(state=tk.DISABLED)

    def _set_mode(self, mode: str):
        """Set current drawing mode."""
        if self.grid_confirmed:
            # In tile labeling mode, ignore mode changes
            return

        self.current_mode = mode
        self.selected_line = None
        self.hover_line = None
        self.dragging = False

        # Clear any temporary highlights
        self.canvas.delete("highlight")

        # Redraw to update colors
        self._redraw_lines()

        mode_names = {
            'select': 'Select/Move mode - Click and drag lines to move them',
            'add_h': 'Add Horizontal - Click to add horizontal gridline',
            'add_v': 'Add Vertical - Click to add vertical gridline'
        }

        self.status_label.config(text=mode_names.get(mode, 'Ready'))

    def _on_canvas_click(self, event):
        """Handle canvas click event."""
        # Get canvas coordinates (accounting for offset and scale)
        x = (self.canvas.canvasx(event.x) - self.image_offset_x) / self.scale_factor
        y = (self.canvas.canvasy(event.y) - self.image_offset_y) / self.scale_factor

        # If grid is confirmed, handle tile labeling
        if self.grid_confirmed:
            self._label_tile_at_position(x, y)
            return

        # Otherwise, handle grid line editing
        if self.current_mode == 'select':
            # Check if clicking on a line
            clicked_line = self._find_line_at_position(x, y)
            if clicked_line:
                self.selected_line = clicked_line
                self.drag_start_pos = (x, y)
                self.dragging = True
                self._redraw_lines()
            else:
                self.selected_line = None
                self.dragging = False
                self._redraw_lines()

        elif self.current_mode == 'add_h':
            # Add horizontal line at y position
            self.user_h_lines.append(int(y))
            self.user_h_lines.sort()
            self._save_history()
            self._redraw_lines()
            self.status_label.config(text=f"Added horizontal line at y={int(y)}")

        elif self.current_mode == 'add_v':
            # Add vertical line at x position
            self.user_v_lines.append(int(x))
            self.user_v_lines.sort()
            self._save_history()
            self._redraw_lines()
            self.status_label.config(text=f"Added vertical line at x={int(x)}")

    def _on_canvas_drag(self, event):
        """Handle canvas drag event - optimized to reduce ghosting."""
        if self.grid_confirmed:
            return

        if self.current_mode == 'select' and self.selected_line and self.drag_start_pos and self.dragging:
            x = (self.canvas.canvasx(event.x) - self.image_offset_x) / self.scale_factor
            y = (self.canvas.canvasy(event.y) - self.image_offset_y) / self.scale_factor

            line_type, line_index = self.selected_line

            if line_type == 'h':
                # Update horizontal line position
                if 0 <= line_index < len(self.user_h_lines):
                    self.user_h_lines[line_index] = int(y)
                    # Use efficient single-line update instead of full redraw
                    self._update_single_line('h', line_index)

            elif line_type == 'v':
                # Update vertical line position
                if 0 <= line_index < len(self.user_v_lines):
                    self.user_v_lines[line_index] = int(x)
                    # Use efficient single-line update instead of full redraw
                    self._update_single_line('v', line_index)

    def _on_canvas_release(self, event):
        """Handle canvas button release event."""
        if self.current_mode == 'select' and self.drag_start_pos:
            # Sort lines after dragging
            self.user_h_lines.sort()
            self.user_v_lines.sort()
            self._save_history()

            # Full redraw after release to ensure clean state
            self.dragging = False
            self.drag_start_pos = None
            self._redraw_lines()

    def _on_canvas_motion(self, event):
        """Handle canvas motion event (hover)."""
        x = (self.canvas.canvasx(event.x) - self.image_offset_x) / self.scale_factor
        y = (self.canvas.canvasy(event.y) - self.image_offset_y) / self.scale_factor

        # Update coordinates display
        self.coords_label.config(text=f"X: {int(x)}, Y: {int(y)}")

        # Update hover state only if not dragging and not in labeling mode
        if not self.grid_confirmed and self.current_mode == 'select' and not self.dragging:
            hover_line = self._find_line_at_position(x, y)
            if hover_line != self.hover_line:
                self.hover_line = hover_line
                # Only redraw if hover changed
                self._redraw_lines()

    def _on_right_click(self, event):
        """Handle right click event (delete line)."""
        if self.grid_confirmed:
            return

        if self.current_mode == 'select':
            x = (self.canvas.canvasx(event.x) - self.image_offset_x) / self.scale_factor
            y = (self.canvas.canvasy(event.y) - self.image_offset_y) / self.scale_factor

            clicked_line = self._find_line_at_position(x, y)
            if clicked_line:
                self.selected_line = clicked_line
                self._delete_selected()

    def _on_mouse_wheel(self, event):
        """Handle mouse wheel zoom (Ctrl + MouseWheel)."""
        # Get current mouse position (canvas coordinates)
        mouse_x = self.canvas.canvasx(event.x)
        mouse_y = self.canvas.canvasy(event.y)

        # Zoom in/out based on wheel direction
        zoom_factor = 1.1 if event.delta > 0 else 0.9
        new_scale = self.scale_factor * zoom_factor

        # Limit zoom range (0.25x to 5.0x)
        if new_scale < 0.25 or new_scale > 5.0:
            return

        # Calculate zoom point relative to image
        zoom_x = (mouse_x - self.image_offset_x) / self.scale_factor
        zoom_y = (mouse_y - self.image_offset_y) / self.scale_factor

        # Update scale factor
        self.scale_factor = new_scale

        # Apply zoom
        self._apply_zoom()

        # Adjust scroll position to keep zoom point under mouse
        new_mouse_x = zoom_x * self.scale_factor + self.image_offset_x
        new_mouse_y = zoom_y * self.scale_factor + self.image_offset_y

        # Update scroll position
        x_frac = new_mouse_x / (self.display_image.width + 2 * self.image_offset_x)
        y_frac = new_mouse_y / (self.display_image.height + 2 * self.image_offset_y)

        self.canvas.xview_moveto(x_frac - (event.x / self.canvas.winfo_width()))
        self.canvas.yview_moveto(y_frac - (event.y / self.canvas.winfo_height()))

        self.status_label.config(text=f"Zoom: {self.scale_factor*100:.0f}%")

    def _apply_zoom(self):
        """Apply current zoom level to image and redraw everything."""
        # Get original image dimensions
        img_width, img_height = self.original_image.size

        # Scale image
        new_width = int(img_width * self.scale_factor)
        new_height = int(img_height * self.scale_factor)

        if new_width > 0 and new_height > 0:
            self.display_image = self.original_image.resize(
                (new_width, new_height),
                Image.LANCZOS
            )
            self.photo_image = ImageTk.PhotoImage(self.display_image)

            # Update canvas image
            self.canvas.itemconfig(self.canvas_image_id, image=self.photo_image)

            # Recalculate offsets for centering
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            self.image_offset_x = max(0, (canvas_width - new_width) // 2)
            self.image_offset_y = max(0, (canvas_height - new_height) // 2)

            # Update canvas image position
            self.canvas.coords(self.canvas_image_id, self.image_offset_x, self.image_offset_y)

            # Update scroll region
            scroll_width = max(new_width + 2 * self.image_offset_x, canvas_width)
            scroll_height = max(new_height + 2 * self.image_offset_y, canvas_height)
            self.canvas.configure(scrollregion=(0, 0, scroll_width, scroll_height))

            # Redraw lines at new scale
            self._redraw_lines()

    def _find_line_at_position(self, x: float, y: float, tolerance: float = 5) -> Optional[Tuple[str, int]]:
        """
        Find line near given position.

        Args:
            x: X coordinate (image coordinates)
            y: Y coordinate (image coordinates)
            tolerance: Distance tolerance in pixels (in original image space)

        Returns:
            Tuple of (line_type, line_index) or None
        """
        # Scale tolerance to account for zoom level (more forgiving when zoomed out)
        adjusted_tolerance = tolerance / min(self.scale_factor, 1.0)

        # Check horizontal lines
        for i, line_y in enumerate(self.user_h_lines):
            if abs(y - line_y) <= adjusted_tolerance:
                return ('h', i)

        # Check vertical lines
        for i, line_x in enumerate(self.user_v_lines):
            if abs(x - line_x) <= adjusted_tolerance:
                return ('v', i)

        return None

    def _on_thickness_change(self, value):
        """Handle line thickness slider change."""
        self.line_thickness = int(float(value))
        self.thickness_value_label.config(text=f"{self.line_thickness} px")
        self._redraw_lines()

    def _delete_selected(self):
        """Delete currently selected line."""
        if not self.selected_line:
            self.status_label.config(text="No line selected")
            return

        line_type, line_index = self.selected_line

        if line_type == 'h' and 0 <= line_index < len(self.user_h_lines):
            del self.user_h_lines[line_index]
            self.status_label.config(text=f"Deleted horizontal line")
        elif line_type == 'v' and 0 <= line_index < len(self.user_v_lines):
            del self.user_v_lines[line_index]
            self.status_label.config(text=f"Deleted vertical line")

        self.selected_line = None
        self._save_history()
        self._redraw_lines()

    def _clear_all(self):
        """Clear all user-drawn lines."""
        if self.grid_confirmed:
            messagebox.showinfo("Grid Locked", "Grid is locked. Cannot clear lines in labeling mode.")
            return

        if messagebox.askyesno("Clear All", "Remove all user-drawn lines?"):
            self.user_h_lines = []
            self.user_v_lines = []
            self._save_history()
            self._redraw_lines()
            self.status_label.config(text="All lines cleared")

    def _reset_to_auto(self):
        """Reset to auto-detected lines."""
        if self.grid_confirmed:
            messagebox.showinfo("Grid Locked", "Grid is locked. Cannot reset lines in labeling mode.")
            return

        if messagebox.askyesno("Reset", "Reset to auto-detected lines?"):
            self.user_h_lines = self.auto_h_lines.copy().tolist()
            self.user_v_lines = self.auto_v_lines.copy().tolist()
            self._save_history()
            self._redraw_lines()
            self.status_label.config(text="Reset to auto-detected lines")

    def _confirm_grid_for_labeling(self):
        """Confirm grid and enable tile labeling."""
        if len(self.user_h_lines) < 2 or len(self.user_v_lines) < 2:
            messagebox.showwarning(
                "Invalid Grid",
                "Grid must have at least 2 horizontal and 2 vertical lines."
            )
            return

        if messagebox.askyesno(
            "Confirm Grid",
            "Lock the grid and proceed to tile labeling?\n\n"
            "You will not be able to adjust grid lines after this."
        ):
            self.grid_confirmed = True

            # Phase 4: Initialize board state snapshot
            if self.enable_board_state_capture:
                self._initialize_board_state_snapshot()

            # Update workflow step indicator
            self.step_indicator.config(
                text="STEP 2: Label Tiles",
                foreground='green',
                background='lightgreen'
            )

            # Update UI
            self.label_section_header.config(text="Tile Labels - Click tiles to label", foreground='green')
            for btn in self.label_buttons:
                btn.config(state=tk.NORMAL)

            # Disable grid editing controls
            for btn in self.mode_buttons:
                btn.config(state=tk.DISABLED)
            self.delete_btn.config(state=tk.DISABLED)
            self.clear_btn.config(state=tk.DISABLED)
            self.reset_btn.config(state=tk.DISABLED)
            self.confirm_grid_btn.config(state=tk.DISABLED)
            self.undo_btn.config(state=tk.DISABLED)
            self.redo_btn.config(state=tk.DISABLED)

            rows = len(self.user_h_lines) - 1
            cols = len(self.user_v_lines) - 1

            self.status_label.config(
                text=f"Grid locked ({rows}x{cols}). STEP 2: Select a label and click tiles!"
            )

            self._redraw_lines()

    def _label_tile_at_position(self, x: float, y: float):
        """Label tile at the given position."""
        label = self.current_label.get()
        if label == "none":
            messagebox.showinfo("No Label Selected", "Please select a label first from the right panel.")
            return

        # Find which tile was clicked
        row_idx, col_idx = self._find_tile_at_position(x, y)

        if row_idx is None or col_idx is None:
            return

        # Label the tile
        self.tile_labels[(row_idx, col_idx)] = label

        # Extract RGB + shape features from tile (v3.0)
        self._extract_tile_features(row_idx, col_idx, label)

        # Phase 4: Update board state snapshot automatically
        if self.auto_capture_on_label and self.board_state_snapshot:
            self._update_board_state_from_labels()

        # Update status
        self.status_label.config(text=f"Labeled tile ({row_idx}, {col_idx}) as '{label}' - Total: {len(self.tile_labels)}")

        # Redraw to show the label
        self._redraw_lines()

        # Update UI state (enable save button if we have labels)
        self._update_ui_state()

    def _find_tile_at_position(self, x: float, y: float) -> Tuple[Optional[int], Optional[int]]:
        """
        Find which tile contains the given position.

        Args:
            x: X coordinate (image coordinates)
            y: Y coordinate (image coordinates)

        Returns:
            Tuple of (row_index, col_index) or (None, None) if not in a tile
        """
        # Calculate average tile dimensions for detecting "virtual" last row/column
        avg_tile_height = (self.user_h_lines[-1] - self.user_h_lines[0]) / (len(self.user_h_lines) - 1) if len(self.user_h_lines) > 1 else 0
        avg_tile_width = (self.user_v_lines[-1] - self.user_v_lines[0]) / (len(self.user_v_lines) - 1) if len(self.user_v_lines) > 1 else 0

        # Find row
        row_idx = None
        for i in range(len(self.user_h_lines) - 1):
            if self.user_h_lines[i] <= y < self.user_h_lines[i + 1]:
                row_idx = i
                break

        # Check if click is beyond the last horizontal line (in the "missing" bottom row)
        if row_idx is None and len(self.user_h_lines) > 0:
            if self.user_h_lines[-1] <= y < self.user_h_lines[-1] + avg_tile_height:
                row_idx = len(self.user_h_lines) - 1

        # Find column
        col_idx = None
        for j in range(len(self.user_v_lines) - 1):
            if self.user_v_lines[j] <= x < self.user_v_lines[j + 1]:
                col_idx = j
                break

        # Check if click is beyond the last vertical line (in the "missing" right column)
        if col_idx is None and len(self.user_v_lines) > 0:
            if self.user_v_lines[-1] <= x < self.user_v_lines[-1] + avg_tile_width:
                col_idx = len(self.user_v_lines) - 1

        return row_idx, col_idx

    def _clean_shape_features(self, features: Dict) -> Dict:
        """
        Clean shape features dictionary by removing non-JSON-serializable objects.

        Args:
            features: Raw shape features dict from OpenCV

        Returns:
            Clean dict with only JSON-serializable values
        """
        clean = {}
        for key, value in features.items():
            # Only keep basic numeric types
            if isinstance(value, (int, float, bool)):
                clean[key] = value
            elif isinstance(value, np.integer):
                clean[key] = int(value)
            elif isinstance(value, np.floating):
                clean[key] = float(value)
            # Skip slice, contour, and other complex objects
        return clean

    def _extract_tile_features(self, row: int, col: int, label: str):
        """
        Extract BOTH RGB and shape features from tile for training data v3.0.

        Args:
            row: Row index
            col: Column index
            label: Label for this tile
        """
        # Convert PIL image to numpy array
        img_array = np.array(self.original_image)

        # Calculate average tile dimensions for virtual last row/column
        avg_tile_height = (self.user_h_lines[-1] - self.user_h_lines[0]) / (len(self.user_h_lines) - 1) if len(self.user_h_lines) > 1 else 0
        avg_tile_width = (self.user_v_lines[-1] - self.user_v_lines[0]) / (len(self.user_v_lines) - 1) if len(self.user_v_lines) > 1 else 0

        # Get tile bounds (in original image coordinates since scale_factor=1.0)
        x1 = int(self.user_v_lines[col])
        if col + 1 < len(self.user_v_lines):
            x2 = int(self.user_v_lines[col + 1])
        else:
            x2 = int(self.user_v_lines[col] + avg_tile_width)

        y1 = int(self.user_h_lines[row])
        if row + 1 < len(self.user_h_lines):
            y2 = int(self.user_h_lines[row + 1])
        else:
            y2 = int(self.user_h_lines[row] + avg_tile_height)

        # Get full tile image for shape detection
        x1_full = max(0, x1)
        x2_full = min(img_array.shape[1], x2)
        y1_full = max(0, y1)
        y2_full = min(img_array.shape[0], y2)
        tile_full = img_array[y1_full:y2_full, x1_full:x2_full]

        # Extract center region for RGB (avoid borders)
        margin_x = max(1, (x2 - x1) // 4)
        margin_y = max(1, (y2 - y1) // 4)
        x1_crop = max(0, x1 + margin_x)
        x2_crop = min(img_array.shape[1], x2 - margin_x)
        y1_crop = max(0, y1 + margin_y)
        y2_crop = min(img_array.shape[0], y2 - margin_y)
        tile_center = img_array[y1_crop:y2_crop, x1_crop:x2_crop]

        if tile_center.size > 0 and tile_full.size > 0:
            # Extract RGB
            mean_rgb = np.mean(tile_center, axis=(0, 1))
            rgb = tuple(int(v) for v in mean_rgb)

            # Extract shape features using tile classifier
            try:
                # Import here to avoid circular imports
                from vision.tile_classifier import TileClassifier

                # Convert RGB to BGR for OpenCV
                tile_bgr = cv2.cvtColor(tile_full, cv2.COLOR_RGB2BGR)

                # Create classifier instance (cached for performance)
                if not hasattr(self, '_tile_classifier'):
                    self._tile_classifier = TileClassifier()

                # Get shape features
                shape_result = self._tile_classifier.detect_number_by_shape(tile_bgr)
                raw_shape_features = shape_result.get('features', {})

                # Clean shape features - remove any non-JSON-serializable data
                shape_features = self._clean_shape_features(raw_shape_features)

            except Exception as e:
                self.logger.warning(f"Failed to extract shape features: {e}")
                shape_features = {}  # Fall back to RGB only

            # Store combined RGB + shape features (v3.0)
            if label not in self.color_data:
                self.color_data[label] = []

            # Store as dict with both RGB and shape
            self.color_data[label].append({
                'rgb': rgb,
                'shape': shape_features
            })

    def _save_history(self):
        """Save current state to history for undo/redo."""
        # Remove any history after current index
        self.history = self.history[:self.history_index + 1]

        # Add current state
        state = {
            'h_lines': self.user_h_lines.copy(),
            'v_lines': self.user_v_lines.copy()
        }
        self.history.append(state)

        # Limit history size
        if len(self.history) > self.max_history:
            self.history.pop(0)
        else:
            self.history_index += 1

        self._update_ui_state()

    def _undo(self):
        """Undo last action."""
        if self.grid_confirmed:
            return

        if self.history_index > 0:
            self.history_index -= 1
            state = self.history[self.history_index]
            self.user_h_lines = state['h_lines'].copy()
            self.user_v_lines = state['v_lines'].copy()
            self._redraw_lines()
            self.status_label.config(text="Undo")
            self._update_ui_state()

    def _redo(self):
        """Redo last undone action."""
        if self.grid_confirmed:
            return

        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            state = self.history[self.history_index]
            self.user_h_lines = state['h_lines'].copy()
            self.user_v_lines = state['v_lines'].copy()
            self._redraw_lines()
            self.status_label.config(text="Redo")
            self._update_ui_state()

    def _update_ui_state(self):
        """Update UI button states based on current state."""
        # Update undo/redo buttons (only active in grid editing mode)
        if not self.grid_confirmed:
            self.undo_btn.config(state=tk.NORMAL if self.history_index > 0 else tk.DISABLED)
            self.redo_btn.config(state=tk.NORMAL if self.history_index < len(self.history) - 1 else tk.DISABLED)
        else:
            self.undo_btn.config(state=tk.DISABLED)
            self.redo_btn.config(state=tk.DISABLED)

    def _bind_shortcuts(self):
        """Bind keyboard shortcuts."""
        self.window.bind('<Control-z>', lambda e: self._undo())
        self.window.bind('<Control-y>', lambda e: self._redo())
        self.window.bind('<Delete>', lambda e: self._delete_selected() if not self.grid_confirmed else None)
        self.window.bind('h', lambda e: self._set_mode('add_h') if not self.grid_confirmed else None)
        self.window.bind('v', lambda e: self._set_mode('add_v') if not self.grid_confirmed else None)
        self.window.bind('s', lambda e: self._set_mode('select') if not self.grid_confirmed else None)
        self.window.bind('<Escape>', lambda e: self._cancel())

    def _save_unified_training_data(self):
        """Save unified training data (grid configuration + tile labels) in v2.0 format with board states."""
        if not self.grid_confirmed:
            messagebox.showwarning(
                "Grid Not Confirmed",
                "Please confirm the grid first by clicking 'Confirm Grid for Labeling'."
            )
            return

        if not self.tile_labels or not self.color_data:
            messagebox.showwarning(
                "No Labels",
                "Please label some tiles first before saving training data."
            )
            return

        try:
            # Create grid configuration
            grid_config = {
                'h_lines': [float(y) for y in self.user_h_lines],
                'v_lines': [float(x) for x in self.user_v_lines],
                'rows': len(self.user_h_lines) - 1,
                'cols': len(self.user_v_lines) - 1,
                'line_thickness': self.line_thickness
            }

            # Prepare tile features data (v3.0 format: RGB + shape)
            tile_features_data = self.color_data  # Already in v3.0 format: {label: [{'rgb': ..., 'shape': ...}]}

            # Create output directory
            output_dir = Path(__file__).parent.parent / "training_data"
            output_dir.mkdir(exist_ok=True)

            # Use v3.0 writer with RGB + shape features
            writer = TrainingDataV3Writer(output_dir=str(output_dir))

            # Prepare board states list
            board_states = []
            if self.board_state_snapshot:
                board_states.append(self.board_state_snapshot)

            # Create v3.0 training data
            training_data = writer.create_training_data(
                grid_config=grid_config,
                tile_features=tile_features_data,  # Changed from tile_labels to tile_features
                board_states=board_states if board_states else None,
                move_records=None  # Can be extended later
            )

            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            json_path = output_dir / f"unified_training_{timestamp}_v3.json"

            # Save JSON file
            with open(json_path, 'w') as f:
                json.dump(training_data, f, indent=2)

            # Create summary using v3.0 writer
            summary = writer.create_summary(training_data)
            summary_path = output_dir / f"unified_training_{timestamp}_v3_summary.txt"
            with open(summary_path, 'w') as f:
                f.write(summary)

            # Show success message with v3.0 features
            board_state_info = ""
            if self.board_state_snapshot:
                tile_count = len(self.board_state_snapshot.tiles)
                board_state_info = f"Board state: {tile_count} tiles captured\n"

            # Calculate total samples
            total_samples = sum(len(features) for features in self.color_data.values())

            # Log success message instead of popup
            success_msg = (
                f"✓ Training Data Saved (v3.0 - RGB + Shape)\n"
                f"  File: {json_path.name}\n"
                f"  Grid: {training_data['grid_config']['rows']}x{training_data['grid_config']['cols']}\n"
                f"  Labeled tiles: {len(self.tile_labels)}\n"
                f"  Total samples: {total_samples}\n"
                f"  Label types: {', '.join(sorted(self.color_data.keys()))}\n"
                f"  {board_state_info}"
                f"  Features: RGB + Shape (aspect ratio, solidity, holes, etc.)\n"
                f"  Location: {output_dir}"
            )

            self.status_label.config(text=f"Training data v3.0 saved: {json_path.name}")
            self.logger.info(f"Saved unified training data v3.0 to {json_path}")
            print(success_msg)  # Output to console

        except Exception as e:
            self.logger.error(f"Error saving training data: {e}", exc_info=True)
            messagebox.showerror("Error", f"Failed to save training data:\n{str(e)}")

    def _save_annotated_image(self):
        """Save annotated image with grid lines drawn."""
        try:
            from utils.grid_dataset import GridDatasetManager

            manager = GridDatasetManager()
            saved_path = manager.save_annotated_image(
                self.original_image,
                np.array(self.user_h_lines),
                np.array(self.user_v_lines),
                self.line_thickness
            )

            # Log success message instead of popup
            print(f"✓ Annotated image saved: {saved_path}")
            self.status_label.config(text=f"Saved: {Path(saved_path).name}")

        except Exception as e:
            self.logger.error(f"Error saving annotated image: {e}", exc_info=True)
            messagebox.showerror("Error", f"Failed to save image:\n{str(e)}")

    def _export_dataset(self):
        """Export as training dataset with metadata."""
        try:
            from utils.grid_dataset import GridDatasetManager

            manager = GridDatasetManager()
            json_path = manager.export_dataset(
                image=self.original_image,
                h_lines=np.array(self.user_h_lines),
                v_lines=np.array(self.user_v_lines),
                screenshot_path=self.screenshot_path
            )

            # Log success message instead of popup
            print(f"✓ Dataset exported: {json_path}")
            self.status_label.config(text=f"Exported: {Path(json_path).name}")

        except Exception as e:
            self.logger.error(f"Error exporting dataset: {e}", exc_info=True)
            messagebox.showerror("Error", f"Failed to export dataset:\n{str(e)}")

    def _apply_and_save_all(self):
        """Apply grid and automatically save all data (training, annotated image, dataset)."""
        if len(self.user_h_lines) < 2 or len(self.user_v_lines) < 2:
            messagebox.showwarning(
                "Invalid Grid",
                "Grid must have at least 2 horizontal and 2 vertical lines."
            )
            return

        # Automatically save everything if tiles were labeled
        if self.grid_confirmed and len(self.tile_labels) > 0:
            # Save training data
            self._save_unified_training_data()

            # Save annotated image
            self._save_annotated_image()

            # Export dataset
            self._export_dataset()

        # Return grid configuration (lines are already in original coordinates since scale=1.0)
        self.result = {
            'h_lines': np.array(self.user_h_lines),
            'v_lines': np.array(self.user_v_lines),
            'line_thickness': self.line_thickness
        }
        self.window.destroy()

    def _use_grid(self):
        """Accept current grid and close window, optionally saving training data."""
        if len(self.user_h_lines) < 2 or len(self.user_v_lines) < 2:
            messagebox.showwarning(
                "Invalid Grid",
                "Grid must have at least 2 horizontal and 2 vertical lines."
            )
            return

        # If tiles were labeled, ask if user wants to save training data
        if self.grid_confirmed and len(self.tile_labels) > 0:
            save_training = messagebox.askyesno(
                "Save Training Data?",
                f"You have labeled {len(self.tile_labels)} tiles.\n\n"
                "Would you like to save this as training data before continuing?"
            )
            if save_training:
                self._save_unified_training_data()

        # Return grid configuration (lines are already in original coordinates since scale=1.0)
        self.result = {
            'h_lines': np.array(self.user_h_lines),
            'v_lines': np.array(self.user_v_lines),
            'line_thickness': self.line_thickness
        }
        self.window.destroy()

    def _cancel(self):
        """Cancel and close window."""
        self.result = None
        self.window.destroy()

    def wait_for_result(self) -> Optional[Dict]:
        """
        Wait for user to finish annotation.

        Returns:
            Dictionary with h_lines, v_lines, and line_thickness, or None if cancelled
        """
        self.window.wait_window()
        return self.result

    # ==================== Phase 4: Board State Capture Methods ====================

    def _initialize_board_state_snapshot(self) -> None:
        """Initialize board state snapshot when grid is confirmed."""
        rows = len(self.user_h_lines) - 1
        cols = len(self.user_v_lines) - 1

        self.board_state_snapshot = BoardStateSnapshot(rows=rows, cols=cols)

        # Initialize all tiles as covered (state 10)
        for row in range(rows):
            for col in range(cols):
                self.board_state_snapshot.set_tile(row, col, 10)  # 10 = covered

        self.logger.info(f"Initialized board state snapshot: {rows}x{cols}")
        self._update_capture_info()

    def _update_board_state_from_labels(self) -> None:
        """Update board state snapshot from current tile labels."""
        if not self.board_state_snapshot:
            return

        for (row, col), label in self.tile_labels.items():
            # Convert label to tile state
            if label.isdigit():
                # Number tile (0-8)
                state = int(label)
            elif label == "flag":
                state = 9  # Flagged
            elif label == "covered":
                state = 10  # Covered
            else:
                state = -1  # Unknown

            self.board_state_snapshot.set_tile(row, col, state)

        self._update_capture_info()

    def _update_capture_info(self) -> None:
        """Update the board state capture info label."""
        if not self.board_state_snapshot:
            self.capture_info_label.config(text="Auto-capture: Ready")
            return

        tile_count = len(self.board_state_snapshot.tiles)
        ground_truth_count = len(self.board_state_snapshot.ground_truth)

        info_text = f"Captured: {tile_count} tiles"
        if ground_truth_count > 0:
            info_text += f", {ground_truth_count} ground truth"

        self.capture_info_label.config(text=info_text)

    def _get_board_state_snapshot(self) -> Optional[BoardStateSnapshot]:
        """
        Get current board state snapshot.

        Returns:
            BoardStateSnapshot or None if not available
        """
        return self.board_state_snapshot
