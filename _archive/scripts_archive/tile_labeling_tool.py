"""
Interactive tile labeling tool for training the number recognition system.

This tool allows you to:
1. Capture a minesweeper board
2. Click on tiles to label them with the correct number
3. Save the labeled data to improve recognition accuracy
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
from vision.board_detector import BoardDetector
from vision.color_calibrator import ColorCalibrator

# Import screen capture components directly to avoid circular imports
from gui.selection_window import SelectionWindow
import mss

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TileLabelingTool:
    """Interactive tool for labeling tiles to train recognition."""

    def __init__(self, parent_window=None):
        """Initialize the labeling tool.

        Args:
            parent_window: Optional parent window. If None, creates new Tk window.
        """
        if parent_window:
            self.window = parent_window
            self.window.deiconify()  # Show the window
        else:
            self.window = tk.Tk()

        self.window.title("Tile Labeling Tool - Train Number Recognition")
        self.window.geometry("1400x900")

        # State
        self.current_image = None
        self.grid_result = None
        self.tile_labels = {}  # (row, col) -> label
        self.color_data = {}  # label -> [list of RGB tuples]

        # Grid adjustment state
        self.grid_locked = False
        self.user_h_lines = []
        self.user_v_lines = []
        self.selected_line = None
        self.line_thickness = 2

        # Create UI
        self._create_ui()

        # Initialize detector and calibrator
        self.detector = BoardDetector()
        self.calibrator = ColorCalibrator()
        self.sct = mss.mss()  # Screen capture instance

    def _create_ui(self):
        """Create the user interface."""
        # Top toolbar
        toolbar = ttk.Frame(self.window)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        ttk.Button(toolbar, text="📷 Capture Board", command=self._capture_board).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="💾 Save Training Data", command=self._save_training_data).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🔄 Clear Labels", command=self._clear_labels).pack(side=tk.LEFT, padx=2)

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

        # Right panel - Label buttons & instructions
        right_frame = ttk.Frame(main_frame, width=250)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right_frame.pack_propagate(False)

        # Instructions
        ttk.Label(right_frame, text="Instructions", font=('Arial', 11, 'bold')).pack(pady=(5, 10))

        instructions = """1. Click 'Capture Board' and select your minesweeper board

2. Click a label button below

3. Click tiles on the board that match that label

4. Repeat for all visible numbers

5. Click 'Save Training Data' when done

This will train the system to recognize numbers accurately!"""

        instr_text = tk.Text(right_frame, height=14, width=30, wrap=tk.WORD, bg='#f0f0f0')
        instr_text.insert(1.0, instructions)
        instr_text.config(state=tk.DISABLED)
        instr_text.pack(padx=10, pady=(0, 10))

        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # Label selection
        ttk.Label(right_frame, text="Select Label:", font=('Arial', 10, 'bold')).pack(pady=(5, 10))

        self.current_label = tk.StringVar(value="none")

        # Label buttons
        labels = [
            ("Empty (0)", "0", "#808080"),
            ("Number 1", "1", "#0080FF"),
            ("Number 2", "2", "#00FF00"),
            ("Number 3", "3", "#FF0080"),
            ("Number 4", "4", "#8000FF"),
            ("Covered", "covered", "#606060"),
            ("Flag", "flag", "#FF0000"),
            ("Mine", "mine", "#000000"),
        ]

        for text, value, color in labels:
            btn = tk.Radiobutton(
                right_frame, text=text, value=value,
                variable=self.current_label,
                bg=color, fg='white' if value != '0' else 'black',
                selectcolor=color, activebackground=color,
                font=('Arial', 9, 'bold'), relief=tk.RAISED,
                indicatoron=0, width=18, height=1
            )
            btn.pack(padx=10, pady=2, fill=tk.X)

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
            self.current_image = Image.fromarray(screenshot_array)

            # Detect grid
            self.grid_result = self.detector.detect_grid(screenshot_array)

            if not self.grid_result:
                messagebox.showerror("Error", "Failed to detect grid. Try capturing again.")
                self.status_label.config(text="Grid detection failed")
                return

            # Display
            self._display_board()
            self.status_label.config(text=f"Board captured: {self.grid_result.rows}x{self.grid_result.cols} grid. Click a label, then click tiles!")

        except Exception as e:
            logger.error(f"Capture error: {e}", exc_info=True)
            messagebox.showerror("Error", f"Capture failed:\n{str(e)}")
            self.window.deiconify()

    def _display_board(self):
        """Display the captured board on canvas."""
        if not self.current_image or not self.grid_result:
            return

        # Resize to fit canvas
        self.window.update_idletasks()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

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
        for y in self.grid_result.h_lines:
            y_scaled = int(y * self.scale)
            draw.line([(0, y_scaled), (new_width, y_scaled)], fill='yellow', width=1)
        for x in self.grid_result.v_lines:
            x_scaled = int(x * self.scale)
            draw.line([(x_scaled, 0), (x_scaled, new_height)], fill='yellow', width=1)

        # Draw labels
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            font = None

        for (row, col), label in self.tile_labels.items():
            # Get tile center
            if row < self.grid_result.rows and col < self.grid_result.cols:
                cx, cy = self.grid_result.tile_positions[row, col]
                cx_scaled = int(cx * self.scale)
                cy_scaled = int(cy * self.scale)

                # Draw label
                color_map = {
                    '0': 'gray', '1': 'cyan', '2': 'lime', '3': 'magenta',
                    '4': 'purple', 'covered': 'white', 'flag': 'red', 'mine': 'orange'
                }
                color = color_map.get(label, 'white')

                draw.text((cx_scaled, cy_scaled), label, fill=color, font=font, anchor='mm')

        self.photo_image = ImageTk.PhotoImage(display_img)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
        self.canvas.configure(scrollregion=(0, 0, new_width, new_height))

        self._update_stats()

    def _on_canvas_click(self, event):
        """Handle canvas click to label a tile."""
        if not self.grid_result or not self.current_image:
            return

        label = self.current_label.get()
        if label == "none":
            messagebox.showwarning("No Label", "Please select a label first (right panel)")
            return

        # Convert canvas coords to image coords
        x = event.x / self.scale
        y = event.y / self.scale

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
        """Find which tile contains the point (x, y)."""
        # Find row
        for i in range(len(self.grid_result.h_lines) - 1):
            if self.grid_result.h_lines[i] <= y < self.grid_result.h_lines[i + 1]:
                row_idx = i
                break
        else:
            return None, None

        # Find col
        for j in range(len(self.grid_result.v_lines) - 1):
            if self.grid_result.v_lines[j] <= x < self.grid_result.v_lines[j + 1]:
                col_idx = j
                break
        else:
            return None, None

        return row_idx, col_idx

    def _extract_tile_color(self, row, col, label):
        """Extract RGB color from tile center."""
        img_array = np.array(self.current_image)

        # Get tile bounds
        x1 = int(self.grid_result.v_lines[col])
        x2 = int(self.grid_result.v_lines[col + 1])
        y1 = int(self.grid_result.h_lines[row])
        y2 = int(self.grid_result.h_lines[row + 1])

        # Extract center region (avoid borders)
        margin_x = (x2 - x1) // 4
        margin_y = (y2 - y1) // 4
        tile_center = img_array[y1+margin_y:y2-margin_y, x1+margin_x:x2-margin_x]

        # Get mean RGB
        mean_bgr = cv2.mean(tile_center)[:3]
        rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

        # Store
        if label not in self.color_data:
            self.color_data[label] = []
        self.color_data[label].append(rgb)

    def _update_stats(self):
        """Update statistics display."""
        total = len(self.tile_labels)
        by_label = {}
        for label in self.tile_labels.values():
            by_label[label] = by_label.get(label, 0) + 1

        stats = f"Total: {total} | " + " | ".join([f"{k}:{v}" for k, v in sorted(by_label.items())])
        self.stats_label.config(text=stats)

    def _clear_labels(self):
        """Clear all labels."""
        if messagebox.askyesno("Clear", "Clear all labels?"):
            self.tile_labels.clear()
            self.color_data.clear()
            if self.current_image:
                self._display_board()
            self.status_label.config(text="Labels cleared")

    def _save_training_data(self):
        """Save labeled tiles as training data."""
        if not self.color_data:
            messagebox.showwarning("No Data", "No labeled tiles to save. Label some tiles first!")
            return

        try:
            # Create training data
            training_data = {
                'timestamp': datetime.now().isoformat(),
                'total_tiles': len(self.tile_labels),
                'labels': {}
            }

            for label, rgb_list in self.color_data.items():
                rgb_array = np.array(rgb_list)
                training_data['labels'][label] = {
                    'count': len(rgb_list),
                    'mean_rgb': rgb_array.mean(axis=0).tolist(),
                    'std_rgb': rgb_array.std(axis=0).tolist(),
                    'samples': rgb_list[:20]  # Save first 20 samples
                }

            # Save to file
            output_dir = Path("calibration_data")
            output_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            json_path = output_dir / f"tile_labels_{timestamp}.json"

            with open(json_path, 'w') as f:
                json.dump(training_data, f, indent=2)

            # Create summary report
            summary_lines = [
                "Training Data Summary",
                "=" * 50,
                f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"Total labeled tiles: {len(self.tile_labels)}",
                "",
                "Labels breakdown:"
            ]

            for label, rgb_list in sorted(self.color_data.items()):
                rgb_array = np.array(rgb_list)
                mean_rgb = rgb_array.mean(axis=0)
                summary_lines.append(
                    f"  {label}: {len(rgb_list)} samples, "
                    f"mean RGB=({mean_rgb[0]:.0f}, {mean_rgb[1]:.0f}, {mean_rgb[2]:.0f})"
                )

            summary = "\n".join(summary_lines)

            # Save summary
            summary_path = output_dir / f"tile_labels_{timestamp}_summary.txt"
            with open(summary_path, 'w') as f:
                f.write(summary)

            messagebox.showinfo(
                "Saved!",
                f"Training data saved successfully!\n\n"
                f"Data file: {json_path.name}\n"
                f"Summary: {summary_path.name}\n\n"
                f"Total tiles labeled: {len(self.tile_labels)}\n"
                f"Label types: {', '.join(sorted(self.color_data.keys()))}\n\n"
                f"This data can be used to improve number recognition!"
            )

            self.status_label.config(text=f"Training data saved: {json_path.name}")

        except Exception as e:
            logger.error(f"Save error: {e}", exc_info=True)
            messagebox.showerror("Error", f"Failed to save:\n{str(e)}")

    def run(self):
        """Run the tool."""
        self.window.mainloop()


if __name__ == "__main__":
    tool = TileLabelingTool()
    tool.run()
