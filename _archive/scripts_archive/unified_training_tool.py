"""
Unified Training Tool - 2-in-1 Grid Adjustment and Tile Labeling

This tool combines:
1. Manual grid line adjustment to fix detection issues
2. Tile labeling for training number recognition

Workflow:
1. Capture board
2. Adjust grid lines until perfect
3. Confirm grid
4. Label tiles
5. Save both grid configuration and training data
"""

import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont
import cv2
import numpy as np
from pathlib import Path
import json
from datetime import datetime
import logging

# Import project modules
from vision.board_detector import BoardDetector, GridInfo
from vision.color_calibrator import ColorCalibrator
from gui.selection_window import SelectionWindow
import mss

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UnifiedTrainingTool:
    """2-in-1 training tool: grid adjustment + tile labeling."""

    def __init__(self, parent_window=None):
        """Initialize the training tool."""
        if parent_window:
            self.window = parent_window
            self.window.deiconify()
        else:
            self.window = tk.Tk()

        self.window.title("Unified Training Tool - Grid Adjustment + Tile Labeling")
        self.window.geometry("1400x900")

        # State
        self.current_image = None
        self.original_image_array = None
        self.grid_locked = False

        # Grid lines (original image coordinates)
        self.user_h_lines = []
        self.user_v_lines = []
        self.line_thickness = 2

        # Tile labeling
        self.tile_labels = {}  # (row, col) -> label
        self.color_data = {}  # label -> [list of RGB tuples]

        # UI state
        self.scale = 1.0
        self.selected_line = None
        self.drag_line_type = None  # 'h' or 'v'
        self.drag_line_idx = None

        # Create UI
        self._create_ui()

        # Initialize components
        self.detector = BoardDetector()
        self.calibrator = ColorCalibrator()
        self.sct = mss.mss()

    def _create_ui(self):
        """Create the user interface."""
        # Top toolbar
        toolbar = ttk.Frame(self.window)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        ttk.Button(toolbar, text="📷 Capture Board", command=self._capture_board).pack(side=tk.LEFT, padx=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        ttk.Label(toolbar, text="STEP 1: Adjust Grid").pack(side=tk.LEFT, padx=5)

        self.add_h_line_btn = ttk.Button(toolbar, text="+ H-Line", command=self._add_h_line, state=tk.DISABLED)
        self.add_h_line_btn.pack(side=tk.LEFT, padx=2)

        self.add_v_line_btn = ttk.Button(toolbar, text="+ V-Line", command=self._add_v_line, state=tk.DISABLED)
        self.add_v_line_btn.pack(side=tk.LEFT, padx=2)

        self.remove_line_btn = ttk.Button(toolbar, text="− Remove Line", command=self._remove_line, state=tk.DISABLED)
        self.remove_line_btn.pack(side=tk.LEFT, padx=2)

        self.confirm_grid_btn = ttk.Button(toolbar, text="✓ Confirm Grid", command=self._confirm_grid, state=tk.DISABLED)
        self.confirm_grid_btn.pack(side=tk.LEFT, padx=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        self.step2_label = ttk.Label(toolbar, text="STEP 2: Label Tiles", foreground="gray")
        self.step2_label.pack(side=tk.LEFT, padx=5)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)

        ttk.Button(toolbar, text="💾 Save Training Data", command=self._save_training_data).pack(side=tk.LEFT, padx=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)

        ttk.Label(toolbar, text="Stats:").pack(side=tk.LEFT, padx=5)
        self.stats_label = ttk.Label(toolbar, text="No data", foreground="gray")
        self.stats_label.pack(side=tk.LEFT)

        # Main container
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left panel - Canvas
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(left_frame, bg='gray20', cursor='crosshair')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind('<Button-1>', self._on_canvas_click)
        self.canvas.bind('<B1-Motion>', self._on_canvas_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_canvas_release)

        # Right panel - Instructions & Label buttons
        right_frame = ttk.Frame(main_frame, width=280)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right_frame.pack_propagate(False)

        # Instructions
        ttk.Label(right_frame, text="Instructions", font=('Arial', 11, 'bold')).pack(pady=(5, 10))

        instructions = """WORKFLOW:

1. Click 'Capture Board' and select your minesweeper board

2. ADJUST GRID LINES:
   - Click and drag lines to adjust
   - Click '+ H-Line' or '+ V-Line' to add
   - Click line then '− Remove Line' to delete
   - Click '✓ Confirm Grid' when perfect

3. LABEL TILES:
   - Select a label button below
   - Click tiles that match that label
   - Repeat for all visible numbers

4. Click 'Save Training Data'

This trains both grid detection and number recognition!"""

        instr_text = tk.Text(right_frame, height=22, width=35, wrap=tk.WORD, bg='#f0f0f0')
        instr_text.insert(1.0, instructions)
        instr_text.config(state=tk.DISABLED)
        instr_text.pack(padx=10, pady=(0, 10))

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Label selection
        self.label_frame_header = ttk.Label(right_frame, text="Select Label (disabled)", font=('Arial', 10, 'bold'), foreground='gray')
        self.label_frame_header.pack(pady=(5, 10))

        self.current_label = tk.StringVar(value="none")

        # Label buttons (initially disabled)
        self.label_buttons = []
        labels = [
            ("Empty (0)", "0", "#808080"),
            ("Number 1", "1", "#0080FF"),
            ("Number 2", "2", "#00FF00"),
            ("Number 3", "3", "#FF0080"),
            ("Number 4", "4", "#8000FF"),
            ("Covered", "covered", "#606060"),
            ("Flag", "flag", "#FF0000"),
        ]

        for text, value, color in labels:
            btn = tk.Radiobutton(
                right_frame, text=text, value=value,
                variable=self.current_label,
                bg=color, fg='white' if value != '0' else 'black',
                selectcolor=color, activebackground=color,
                font=('Arial', 9, 'bold'), relief=tk.RAISED,
                indicatoron=0, width=22, height=1,
                state=tk.DISABLED
            )
            btn.pack(padx=10, pady=2, fill=tk.X)
            self.label_buttons.append(btn)

        # Status
        self.status_label = ttk.Label(self.window, text="Ready. Capture a board to begin.", relief=tk.SUNKEN)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=2, pady=2)

    def _capture_board(self):
        """Capture minesweeper board from screen."""
        try:
            self.status_label.config(text="Select board area...")
            self.window.update()

            # Hide window during capture
            self.window.withdraw()

            # Create temporary root for selection window
            temp_root = tk.Tk()
            temp_root.withdraw()

            # Use SelectionWindow to get region
            selection_window = SelectionWindow(temp_root)
            region = selection_window.select_region()

            # Clean up temp root
            temp_root.destroy()

            # Show window again
            self.window.deiconify()

            if not region:
                self.status_label.config(text="Capture cancelled")
                return

            # Capture the selected region
            x1, y1, x2, y2 = region
            monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
            screenshot = self.sct.grab(monitor)
            screenshot_array = np.array(screenshot)[:, :, :3]  # Remove alpha channel
            self.original_image_array = screenshot_array.copy()
            self.current_image = Image.fromarray(screenshot_array)

            # Detect initial grid
            grid_result = self.detector.detect_grid(screenshot_array)

            if not grid_result:
                messagebox.showwarning("Warning", "Auto-detection failed. Please add lines manually.")
                self.user_h_lines = []
                self.user_v_lines = []
            else:
                self.user_h_lines = list(grid_result.h_lines)
                self.user_v_lines = list(grid_result.v_lines)

            # Reset state
            self.grid_locked = False
            self.tile_labels.clear()
            self.color_data.clear()

            # Enable grid editing buttons
            self.add_h_line_btn.config(state=tk.NORMAL)
            self.add_v_line_btn.config(state=tk.NORMAL)
            self.remove_line_btn.config(state=tk.NORMAL)
            self.confirm_grid_btn.config(state=tk.NORMAL)

            # Display
            self._display_board()
            self.status_label.config(text=f"Board captured. STEP 1: Adjust grid lines, then click '✓ Confirm Grid'")

        except Exception as e:
            logger.error(f"Capture error: {e}", exc_info=True)
            messagebox.showerror("Error", f"Capture failed:\n{str(e)}")
            self.window.deiconify()

    def _display_board(self):
        """Display the board with grid lines."""
        if not self.current_image:
            return

        # Resize to fit canvas
        self.window.update_idletasks()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width < 100:
            canvas_width = 1000
        if canvas_height < 100:
            canvas_height = 800

        img_width, img_height = self.current_image.size
        scale_x = canvas_width / img_width
        scale_y = canvas_height / img_height
        self.scale = min(scale_x, scale_y, 1.5)

        # Scale image
        new_width = int(img_width * self.scale)
        new_height = int(img_height * self.scale)
        display_img = self.current_image.resize((new_width, new_height), Image.LANCZOS)

        # Draw grid lines
        draw = ImageDraw.Draw(display_img)

        # Draw horizontal lines
        for i, y in enumerate(self.user_h_lines):
            y_scaled = int(y * self.scale)
            color = 'cyan' if i == self.selected_line and self.drag_line_type == 'h' else 'yellow'
            draw.line([(0, y_scaled), (new_width, y_scaled)], fill=color, width=2)

        # Draw vertical lines
        for i, x in enumerate(self.user_v_lines):
            x_scaled = int(x * self.scale)
            color = 'cyan' if i == self.selected_line and self.drag_line_type == 'v' else 'yellow'
            draw.line([(x_scaled, 0), (x_scaled, new_height)], fill=color, width=2)

        # Draw labels if grid is locked
        if self.grid_locked:
            try:
                font = ImageFont.truetype("arial.ttf", 20)
            except:
                font = None

            for (row, col), label in self.tile_labels.items():
                # Calculate tile center
                if row < len(self.user_h_lines) - 1 and col < len(self.user_v_lines) - 1:
                    y1 = self.user_h_lines[row]
                    y2 = self.user_h_lines[row + 1]
                    x1 = self.user_v_lines[col]
                    x2 = self.user_v_lines[col + 1]

                    cx = (x1 + x2) / 2
                    cy = (y1 + y2) / 2

                    cx_scaled = int(cx * self.scale)
                    cy_scaled = int(cy * self.scale)

                    # Draw label
                    color_map = {
                        '0': 'gray', '1': 'cyan', '2': 'lime', '3': 'magenta',
                        '4': 'purple', 'covered': 'white', 'flag': 'red'
                    }
                    color = color_map.get(label, 'white')

                    draw.text((cx_scaled, cy_scaled), label, fill=color, font=font, anchor='mm')

        self.photo_image = ImageTk.PhotoImage(display_img)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
        self.canvas.configure(scrollregion=(0, 0, new_width, new_height))

        self._update_stats()

    def _on_canvas_click(self, event):
        """Handle canvas click."""
        if not self.current_image:
            return

        x = event.x / self.scale
        y = event.y / self.scale

        if not self.grid_locked:
            # STEP 1: Grid adjustment mode - find nearest line
            self._find_nearest_line(x, y)
            self._display_board()
        else:
            # STEP 2: Tile labeling mode
            self._label_tile(x, y)

    def _on_canvas_drag(self, event):
        """Handle canvas drag for moving lines."""
        if self.drag_line_type and self.drag_line_idx is not None:
            if self.drag_line_type == 'h':
                self.user_h_lines[self.drag_line_idx] = event.y / self.scale
                self.user_h_lines.sort()
                self.drag_line_idx = self.user_h_lines.index(event.y / self.scale)
            else:  # 'v'
                self.user_v_lines[self.drag_line_idx] = event.x / self.scale
                self.user_v_lines.sort()
                self.drag_line_idx = self.user_v_lines.index(event.x / self.scale)

            self._display_board()

    def _on_canvas_release(self, event):
        """Handle canvas release."""
        self.drag_line_type = None
        self.drag_line_idx = None

    def _find_nearest_line(self, x, y):
        """Find and select nearest grid line to click point."""
        min_dist = float('inf')
        nearest_type = None
        nearest_idx = None

        # Check horizontal lines
        for i, line_y in enumerate(self.user_h_lines):
            dist = abs(y - line_y)
            if dist < min_dist and dist < 20:  # 20 pixel threshold
                min_dist = dist
                nearest_type = 'h'
                nearest_idx = i

        # Check vertical lines
        for i, line_x in enumerate(self.user_v_lines):
            dist = abs(x - line_x)
            if dist < min_dist and dist < 20:
                min_dist = dist
                nearest_type = 'v'
                nearest_idx = i

        if nearest_type:
            self.selected_line = nearest_idx
            self.drag_line_type = nearest_type
            self.drag_line_idx = nearest_idx
            self.status_label.config(text=f"Selected {nearest_type.upper()}-line #{nearest_idx}. Drag to move or click 'Remove Line'")

    def _add_h_line(self):
        """Add horizontal line at center."""
        if self.current_image:
            center_y = self.current_image.size[1] / 2
            self.user_h_lines.append(center_y)
            self.user_h_lines.sort()
            self._display_board()
            self.status_label.config(text="Horizontal line added at center. Drag it to correct position.")

    def _add_v_line(self):
        """Add vertical line at center."""
        if self.current_image:
            center_x = self.current_image.size[0] / 2
            self.user_v_lines.append(center_x)
            self.user_v_lines.sort()
            self._display_board()
            self.status_label.config(text="Vertical line added at center. Drag it to correct position.")

    def _remove_line(self):
        """Remove selected line."""
        if self.selected_line is not None and self.drag_line_type:
            if self.drag_line_type == 'h' and len(self.user_h_lines) > 2:
                del self.user_h_lines[self.selected_line]
                self.status_label.config(text="Horizontal line removed")
            elif self.drag_line_type == 'v' and len(self.user_v_lines) > 2:
                del self.user_v_lines[self.selected_line]
                self.status_label.config(text="Vertical line removed")
            else:
                messagebox.showwarning("Warning", "Cannot remove - minimum 2 lines required")
                return

            self.selected_line = None
            self.drag_line_type = None
            self._display_board()

    def _confirm_grid(self):
        """Confirm grid and move to tile labeling."""
        if len(self.user_h_lines) < 2 or len(self.user_v_lines) < 2:
            messagebox.showwarning("Invalid Grid", "Need at least 2 horizontal and 2 vertical lines")
            return

        self.grid_locked = True

        # Disable grid editing
        self.add_h_line_btn.config(state=tk.DISABLED)
        self.add_v_line_btn.config(state=tk.DISABLED)
        self.remove_line_btn.config(state=tk.DISABLED)
        self.confirm_grid_btn.config(state=tk.DISABLED)

        # Enable tile labeling
        self.label_frame_header.config(text="Select Label:", foreground='black')
        self.step2_label.config(foreground='green')
        for btn in self.label_buttons:
            btn.config(state=tk.NORMAL)

        rows = len(self.user_h_lines) - 1
        cols = len(self.user_v_lines) - 1

        self.canvas.config(cursor='crosshair')
        self.status_label.config(text=f"Grid locked: {rows}x{cols}. STEP 2: Select a label, then click tiles!")
        self._display_board()

    def _label_tile(self, x, y):
        """Label a tile at position (x, y)."""
        label = self.current_label.get()
        if label == "none":
            messagebox.showwarning("No Label", "Please select a label first (right panel)")
            return

        # Find which tile was clicked
        row_idx, col_idx = self._find_tile(x, y)

        if row_idx is None:
            return

        # Label the tile
        self.tile_labels[(row_idx, col_idx)] = label

        # Extract color data
        self._extract_tile_color(row_idx, col_idx, label)

        # Redraw
        self._display_board()

        self.status_label.config(text=f"Labeled tile ({row_idx}, {col_idx}) as '{label}'")

    def _find_tile(self, x, y):
        """Find which tile contains point (x, y)."""
        # Find row
        row_idx = None
        for i in range(len(self.user_h_lines) - 1):
            if self.user_h_lines[i] <= y < self.user_h_lines[i + 1]:
                row_idx = i
                break

        # Find col
        col_idx = None
        for j in range(len(self.user_v_lines) - 1):
            if self.user_v_lines[j] <= x < self.user_v_lines[j + 1]:
                col_idx = j
                break

        return row_idx, col_idx

    def _extract_tile_color(self, row, col, label):
        """Extract RGB color from tile center."""
        img_array = self.original_image_array

        # Get tile bounds
        x1 = int(self.user_v_lines[col])
        x2 = int(self.user_v_lines[col + 1])
        y1 = int(self.user_h_lines[row])
        y2 = int(self.user_h_lines[row + 1])

        # Extract center region
        margin_x = max(1, (x2 - x1) // 4)
        margin_y = max(1, (y2 - y1) // 4)
        tile_center = img_array[y1+margin_y:y2-margin_y, x1+margin_x:x2-margin_x]

        if tile_center.size > 0:
            # Get mean RGB
            mean_rgb = np.mean(tile_center, axis=(0, 1))
            rgb = tuple(int(v) for v in mean_rgb)

            # Store
            if label not in self.color_data:
                self.color_data[label] = []
            self.color_data[label].append(rgb)

    def _update_stats(self):
        """Update statistics display."""
        if not self.grid_locked:
            rows = len(self.user_h_lines) - 1 if len(self.user_h_lines) >= 2 else 0
            cols = len(self.user_v_lines) - 1 if len(self.user_v_lines) >= 2 else 0
            self.stats_label.config(text=f"Grid: {rows}x{cols} ({len(self.user_h_lines)}H × {len(self.user_v_lines)}V)")
        else:
            total = len(self.tile_labels)
            by_label = {}
            for label in self.tile_labels.values():
                by_label[label] = by_label.get(label, 0) + 1

            stats = f"Total: {total} | " + " | ".join([f"{k}:{v}" for k, v in sorted(by_label.items())])
            self.stats_label.config(text=stats)

    def _save_training_data(self):
        """Save grid configuration and labeled tile data."""
        if not self.grid_locked:
            messagebox.showwarning("Grid Not Confirmed", "Please confirm the grid first (Step 1)")
            return

        if not self.color_data:
            messagebox.showwarning("No Data", "No labeled tiles to save. Label some tiles first!")
            return

        try:
            # Create training data
            training_data = {
                'timestamp': datetime.now().isoformat(),
                'grid_config': {
                    'h_lines': [float(y) for y in self.user_h_lines],
                    'v_lines': [float(x) for x in self.user_v_lines],
                    'rows': len(self.user_h_lines) - 1,
                    'cols': len(self.user_v_lines) - 1,
                    'line_thickness': self.line_thickness
                },
                'tile_labels': {
                    'total_tiles': len(self.tile_labels),
                    'labels': {}
                }
            }

            for label, rgb_list in self.color_data.items():
                rgb_array = np.array(rgb_list)
                training_data['tile_labels']['labels'][label] = {
                    'count': len(rgb_list),
                    'mean_rgb': rgb_array.mean(axis=0).tolist(),
                    'std_rgb': rgb_array.std(axis=0).tolist(),
                    'samples': rgb_list[:20]
                }

            # Save to file
            output_dir = Path("training_data")
            output_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            json_path = output_dir / f"unified_training_{timestamp}.json"

            with open(json_path, 'w') as f:
                json.dump(training_data, f, indent=2)

            # Create summary
            summary_lines = [
                "Unified Training Data Summary",
                "=" * 60,
                f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "",
                "GRID CONFIGURATION:",
                f"  Size: {training_data['grid_config']['rows']}×{training_data['grid_config']['cols']}",
                f"  Horizontal lines: {len(self.user_h_lines)}",
                f"  Vertical lines: {len(self.user_v_lines)}",
                "",
                "TILE LABELS:",
                f"  Total labeled tiles: {len(self.tile_labels)}",
                ""
            ]

            for label, rgb_list in sorted(self.color_data.items()):
                rgb_array = np.array(rgb_list)
                mean_rgb = rgb_array.mean(axis=0)
                summary_lines.append(
                    f"  {label}: {len(rgb_list)} samples, "
                    f"mean RGB=({mean_rgb[0]:.0f}, {mean_rgb[1]:.0f}, {mean_rgb[2]:.0f})"
                )

            summary = "\n".join(summary_lines)

            summary_path = output_dir / f"unified_training_{timestamp}_summary.txt"
            with open(summary_path, 'w') as f:
                f.write(summary)

            messagebox.showinfo(
                "Saved!",
                f"Training data saved successfully!\n\n"
                f"Data file: {json_path.name}\n"
                f"Summary: {summary_path.name}\n\n"
                f"Grid: {training_data['grid_config']['rows']}×{training_data['grid_config']['cols']}\n"
                f"Labeled tiles: {len(self.tile_labels)}\n"
                f"Label types: {', '.join(sorted(self.color_data.keys()))}\n\n"
                f"This trains BOTH grid detection and number recognition!"
            )

            self.status_label.config(text=f"Training data saved: {json_path.name}")

        except Exception as e:
            logger.error(f"Save error: {e}", exc_info=True)
            messagebox.showerror("Error", f"Failed to save:\n{str(e)}")

    def run(self):
        """Run the tool."""
        self.window.mainloop()


if __name__ == "__main__":
    tool = UnifiedTrainingTool()
    tool.run()
