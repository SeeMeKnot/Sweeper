"""
Main application window for Minesweeper Analyzer.

Provides the main GUI with buttons for Capture, Analyze, and Determine operations.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import logging
from typing import Optional
import cv2
import numpy as np

from capture.screen_capture import ScreenCapture
from vision.board_detector import BoardDetector
from vision.tile_classifier import TileClassifier
from vision.grid_preprocessor import GridPreprocessor
from solver.probability_solver import ProbabilitySolver
from solver.board_state import BoardState
from gui.overlay_window import OverlayWindow
from utils.tracking import TrackedOperation, track_start, track_update, track_complete, track_fail


class AppWindow:
    """Main application window with controls and console output."""

    def __init__(self, root: tk.Tk):
        """
        Initialize the main application window.

        Args:
            root: The tkinter root window
        """
        self.root = root
        self.logger = logging.getLogger(__name__)

        # Initialize components
        # Use 'standard' quality to avoid sharpening/denoising that alters RGB values
        self.screen_capture = ScreenCapture(quality="standard")
        self.board_detector = BoardDetector()
        self.tile_classifier = TileClassifier()
        self.grid_preprocessor = GridPreprocessor()
        self.probability_solver = ProbabilitySolver()

        # State
        self.overlay: Optional[OverlayWindow] = None
        self.current_board_state: Optional[BoardState] = None
        self.captured_image = None
        self.captured_region = None
        self.grid_info = None
        self.saved_screenshot_path = None

        # Setup window
        self._setup_window()
        self._create_widgets()

    def _setup_window(self):
        """Configure the main window properties."""
        self.root.title("Minesweeper Analyzer v0.1.0")
        self.root.geometry("600x500")

        # Set transparency (0% transparent = 1.0 alpha, fully visible)
        self.root.attributes('-alpha', 1.0)

        # Make window topmost
        self.root.attributes('-topmost', True)

        # Register cleanup handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)

    def _create_widgets(self):
        """Create and layout all GUI widgets."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=0, column=0, pady=10, sticky=tk.W)

        # Buttons - Row 1
        self.capture_btn = ttk.Button(
            button_frame,
            text="Capture",
            command=self.on_capture_click
        )
        self.capture_btn.grid(row=0, column=0, padx=5)

        self.manual_adjust_btn = ttk.Button(
            button_frame,
            text="Manual Adjust",
            command=self.on_manual_adjust_click,
            state=tk.DISABLED
        )
        self.manual_adjust_btn.grid(row=0, column=1, padx=5)

        self.analyze_btn = ttk.Button(
            button_frame,
            text="Analyze",
            command=self.on_analyze_click,
            state=tk.DISABLED
        )
        self.analyze_btn.grid(row=0, column=2, padx=5)

        self.determine_btn = ttk.Button(
            button_frame,
            text="Determine",
            command=self.on_determine_click,
            state=tk.DISABLED
        )
        self.determine_btn.grid(row=0, column=3, padx=5)

        # Console output
        console_label = ttk.Label(main_frame, text="Console Output:")
        console_label.grid(row=1, column=0, sticky=tk.W, pady=(10, 5))

        self.console = scrolledtext.ScrolledText(
            main_frame,
            width=70,
            height=25,
            state=tk.DISABLED,
            wrap=tk.WORD
        )
        self.console.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)

        # Initial message
        self.update_console("Minesweeper Analyzer initialized.")
        self.update_console("Click 'Capture' to select a screen region.")

    def on_capture_click(self):
        """Handle Capture button click."""
        task_id = track_start("capture-system", "Capturing screen region...")

        try:
            self.update_console("\n--- CAPTURE MODE ---")
            self.update_console("Draw a rectangle around the Minesweeper board...")

            # Hide main window temporarily
            self.root.withdraw()

            track_update(task_id, "Waiting for user to select region...")

            # Select region
            region = self.screen_capture.select_region()

            if region is None:
                self.update_console("Capture cancelled.")
                self.root.deiconify()
                track_complete(task_id, "Capture cancelled by user")
                return

            track_update(task_id, "Capturing selected region...")

            # Capture the region (enhance=False to preserve original RGB values)
            self.captured_image = self.screen_capture.capture_region(region, enhance=False)
            self.captured_region = region

            # Save screenshot
            self.saved_screenshot_path = self.screen_capture.save_screenshot(self.captured_image, "board_capture")

            x1, y1, x2, y2 = region
            width, height = x2 - x1, y2 - y1
            self.update_console(f"Captured region: ({x1}, {y1}) to ({x2}, {y2})")
            self.update_console(f"Size: {width}x{height} pixels")
            self.update_console(f"Screenshot saved: {self.saved_screenshot_path}")

            # Enable manual adjust and analyze buttons
            self.manual_adjust_btn.config(state=tk.NORMAL)
            self.analyze_btn.config(state=tk.NORMAL)

            # Show main window again
            self.root.deiconify()

            track_complete(task_id, f"Capture complete: {width}x{height}px region saved")

        except Exception as e:
            self.logger.error(f"Capture error: {e}", exc_info=True)
            self.update_console(f"ERROR: {e}")
            self.root.deiconify()
            track_fail(task_id, str(e))

    def on_manual_adjust_click(self):
        """Handle Manual Adjust button click."""
        task_id = track_start("manual-annotation", "Opening manual adjustment mode...")

        try:
            self.update_console("\n--- MANUAL ADJUSTMENT + TRAINING MODE ---")
            self.update_console("Opening 2-in-1 tool: Grid Adjustment + Tile Labeling...")
            self.update_console("")
            self.update_console("WORKFLOW:")
            self.update_console("  STEP 1: Adjust grid lines")
            self.update_console("          - Drag lines to correct positions")
            self.update_console("          - Add/remove lines as needed")
            self.update_console("          - Click 'Confirm Grid' when perfect")
            self.update_console("")
            self.update_console("  STEP 2: Label tiles (optional training)")
            self.update_console("          - Select label, click tiles to train")
            self.update_console("          - Click 'Save Training Data' when done")
            self.update_console("")

            # First, detect grid to get initial lines
            if self.grid_info is None:
                track_update(task_id, "Detecting initial grid lines...")
                self.update_console("Detecting grid for manual adjustment...")
                self.grid_info = self.board_detector.detect_grid(self.captured_image)

                if self.grid_info is None:
                    self.update_console("ERROR: Could not detect initial grid.")
                    self.update_console("Please try capturing a clearer image.")
                    track_fail(task_id, "Grid detection failed")
                    return

                self.update_console(
                    f"Initial grid detected: {self.grid_info.rows}x{self.grid_info.cols}"
                )

            # Open annotation window
            from gui.annotation_window import AnnotationWindow

            track_update(task_id, "Opening annotation interface...")

            annotation_window = AnnotationWindow(
                self.root,
                self.captured_image,
                self.grid_info.h_lines,
                self.grid_info.v_lines,
                self.saved_screenshot_path
            )

            track_update(task_id, "Waiting for user annotations...")

            # Wait for user to finish
            result = annotation_window.wait_for_result()

            if result is None:
                self.update_console("Manual adjustment cancelled.")
                track_complete(task_id, "Manual adjustment cancelled by user")
                return

            track_update(task_id, "Applying manual adjustments...")

            # Update grid info with manually adjusted lines
            self.update_console("Applying manual grid adjustments...")

            # Update the grid preprocessor line thickness
            self.grid_preprocessor.line_thickness = result['line_thickness']

            # Recalculate grid info with manual lines
            from vision.board_detector import GridInfo

            h_lines = result['h_lines']
            v_lines = result['v_lines']

            # Calculate new grid dimensions
            rows = len(h_lines) - 1
            cols = len(v_lines) - 1

            # Calculate tile positions
            tile_positions = self.board_detector.calculate_tile_positions(h_lines, v_lines)

            # Calculate tile size
            tile_width = int(np.mean(np.diff(v_lines)))
            tile_height = int(np.mean(np.diff(h_lines)))

            # Calculate consensus spacing
            consensus_spacing_h = np.mean(np.diff(h_lines))
            consensus_spacing_v = np.mean(np.diff(v_lines))

            # Update grid info
            self.grid_info = GridInfo(
                rows=rows,
                cols=cols,
                tile_positions=tile_positions,
                tile_size=(tile_width, tile_height),
                h_lines=h_lines,
                v_lines=v_lines,
                consensus_spacing_h=consensus_spacing_h,
                consensus_spacing_v=consensus_spacing_v
            )

            self.update_console(
                f"Manual grid applied: {rows}x{cols} "
                f"({len(h_lines)}H x {len(v_lines)}V lines, "
                f"{result['line_thickness']}px thick)"
            )
            self.update_console("Grid ready for analysis. Click 'Analyze' to continue.")

            # Enable analyze button
            self.analyze_btn.config(state=tk.NORMAL)

            track_complete(task_id, f"Manual adjustment complete: {rows}x{cols} grid with {len(h_lines)}H x {len(v_lines)}V lines")

        except Exception as e:
            self.logger.error(f"Manual adjustment error: {e}", exc_info=True)
            self.update_console(f"ERROR: {e}")
            track_fail(task_id, str(e))

    def on_analyze_click(self):
        """Handle Analyze button click."""
        task_id = track_start("analysis-pipeline", "Starting board analysis...")

        try:
            self.update_console("\n--- ANALYZE MODE ---")
            self.update_console("NOTE: Analyzing the CAPTURED image.")
            self.update_console("      If the game has changed, click 'Capture' first!")

            # Detect grid if not already done
            if self.grid_info is None:
                track_update(task_id, "Detecting board grid...")
                self.update_console("Detecting board grid...")
                self.grid_info = self.board_detector.detect_grid(self.captured_image)

                if self.grid_info is None:
                    self.update_console("ERROR: Could not detect board grid.")
                    track_fail(task_id, "Grid detection failed")
                    return

                self.update_console(
                    f"Grid detected: {self.grid_info.rows}x{self.grid_info.cols}"
                )
                track_update(task_id, f"Grid detected: {self.grid_info.rows}x{self.grid_info.cols}")

            # Apply grid enhancement
            track_update(task_id, "Enhancing grid lines...")
            self.update_console("Enhancing grid lines...")
            enhanced_image, enhancement_info = self.grid_preprocessor.enhance_grid(
                self.captured_image,
                self.grid_info.h_lines,
                self.grid_info.v_lines,
                self.grid_info.consensus_spacing_h,
                self.grid_info.consensus_spacing_v
            )

            self.update_console(
                f"Grid enhanced: {enhancement_info.horizontal_lines_drawn}H + "
                f"{enhancement_info.vertical_lines_drawn}V lines "
                f"({enhancement_info.enhancement_time_ms:.1f}ms)"
            )

            # Save enhanced image for debugging
            enhanced_path = self.screen_capture.save_screenshot(enhanced_image, "enhanced_board")
            self.update_console(f"Enhanced image saved: {enhanced_path}")

            # Use enhanced image for classification
            classification_image = enhanced_image

            total_tiles = self.grid_info.rows * self.grid_info.cols
            track_update(task_id, f"Classifying {total_tiles} tiles...")
            self.update_console("Classifying tiles...")

            # Classify tiles with validation tracking
            self.current_board_state = BoardState(
                self.grid_info.rows,
                self.grid_info.cols
            )

            # Convert classification image to numpy array
            img_array = np.array(classification_image)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            # STEP 2 VALIDATION: Track classification confidence
            classified_count = 0
            low_confidence_tiles = []  # Track tiles with low confidence
            very_low_confidence_tiles = []  # Track tiles with very low confidence
            classification_warnings = []  # Collect warnings about uncertain classifications

            for row in range(self.grid_info.rows):
                for col in range(self.grid_info.cols):
                    # Get tile position and size
                    x_center, y_center = self.grid_info.tile_positions[row, col]
                    tile_w, tile_h = self.grid_info.tile_size

                    # Extract tile image
                    x1 = int(x_center - tile_w // 2)
                    y1 = int(y_center - tile_h // 2)
                    x2 = int(x_center + tile_w // 2)
                    y2 = int(y_center + tile_h // 2)

                    # Ensure coordinates are within bounds
                    x1 = max(0, x1)
                    y1 = max(0, y1)
                    x2 = min(img_bgr.shape[1], x2)
                    y2 = min(img_bgr.shape[0], y2)

                    tile_img = img_bgr[y1:y2, x1:x2]

                    # Classify tile (with position for better logging)
                    tile_info = self.tile_classifier.classify_tile(tile_img, log_position=f"({row},{col})")

                    # Update board state
                    from solver.board_state import TileState as BoardTileState
                    state_map = {
                        "covered": BoardTileState.COVERED,
                        "uncovered": BoardTileState.UNCOVERED,
                        "flagged": BoardTileState.FLAGGED,
                        "mine": BoardTileState.MINE,
                        "exploded": BoardTileState.EXPLODED
                    }

                    board_state = state_map.get(tile_info.state.value, BoardTileState.COVERED)
                    self.current_board_state.set_tile(row, col, board_state, tile_info.value)

                    # STEP 2 VALIDATION: Track confidence levels
                    if tile_info.confidence > 0.7:
                        classified_count += 1
                    elif tile_info.confidence < 0.5:
                        # Very low confidence - likely to be wrong
                        very_low_confidence_tiles.append((row, col, tile_info.state.value, tile_info.value, tile_info.confidence))
                    elif tile_info.confidence < 0.7:
                        # Low confidence - might be wrong
                        low_confidence_tiles.append((row, col, tile_info.state.value, tile_info.value, tile_info.confidence))

                    # Special warning for numbered tiles (critical for solver)
                    if tile_info.state.value == "uncovered" and tile_info.value > 0:
                        if tile_info.confidence < 0.75:
                            classification_warnings.append(
                                f"  ⚠️  Tile ({row}, {col}): Number {tile_info.value} detected with {tile_info.confidence*100:.0f}% confidence"
                            )

                    # Update progress every 32 tiles
                    tile_num = row * self.grid_info.cols + col + 1
                    if tile_num % 32 == 0:
                        track_update(task_id, f"Classified {tile_num}/{total_tiles} tiles...")

            # STEP 3 VALIDATION: Display concise warnings if needed
            self.update_console(f"Classified {classified_count}/{total_tiles} tiles successfully")

            # Only show warnings for serious issues (very low confidence)
            if very_low_confidence_tiles:
                self.update_console(f"\n⚠️  WARNING: {len(very_low_confidence_tiles)} tiles with very low confidence (<50%)")
                for row, col, state, value, conf in very_low_confidence_tiles[:3]:
                    label = f"Number {value}" if value > 0 else state
                    self.update_console(f"  - Tile ({row}, {col}): {label} ({conf*100:.0f}%)")
                if len(very_low_confidence_tiles) > 3:
                    self.update_console(f"  - ... and {len(very_low_confidence_tiles) - 3} more")
                self.update_console("  → Consider adding more training data (Manual Adjust)")
                self.update_console("")

            # Display board state
            self.update_console("\nBoard State:")
            self.update_console(self.current_board_state.to_string())

            # Overlay disabled - board state shown in console instead
            # (Removed automatic overlay creation after analysis)

            # Enable determine button
            self.determine_btn.config(state=tk.NORMAL)

            track_complete(task_id, f"Analysis complete: {classified_count}/{total_tiles} tiles classified successfully")

        except Exception as e:
            self.logger.error(f"Analysis error: {e}", exc_info=True)
            self.update_console(f"ERROR: {e}")
            track_fail(task_id, str(e))

    def on_determine_click(self):
        """Handle Determine button click - Analyze board and recommend moves."""
        task_id = track_start("probability-solver", "Calculating mine probabilities...")

        try:
            self.update_console("\n--- DETERMINE MODE ---")
            self.update_console("Calculating mine probabilities...")

            # Calculate probabilities
            probabilities = self.probability_solver.calculate_probabilities(
                self.current_board_state
            )

            track_update(task_id, "Analyzing probabilities for recommendations...")

            # Analyze probabilities to find safe/mine/uncertain tiles
            safe_tiles = []
            mine_tiles = []
            uncertain_tiles = []

            for row in range(self.current_board_state.rows):
                for col in range(self.current_board_state.cols):
                    prob = probabilities[row, col]

                    # Skip uncovered tiles (prob = -1)
                    if prob < 0:
                        continue

                    if prob == 0.0:  # 100% safe
                        safe_tiles.append((row, col))
                    elif prob == 1.0:  # 100% mine
                        mine_tiles.append((row, col))
                    elif 0.0 < prob < 1.0:  # Uncertain
                        uncertain_tiles.append((row, col, prob))

            # Sort uncertain tiles by probability (lowest = safest)
            uncertain_tiles.sort(key=lambda x: x[2])

            # Display analysis summary
            self.update_console(f"\nAnalysis complete ({self.current_board_state.rows}x{self.current_board_state.cols} board)")

            # Show safe moves
            if safe_tiles:
                self.update_console(f"\n{'='*60}")
                self.update_console(f"SAFE MOVES ({len(safe_tiles)} tiles) - Click these:")
                self.update_console(f"{'='*60}")
                for i, (row, col) in enumerate(safe_tiles[:10], 1):  # Show first 10
                    marker = " <-- BEST MOVE!" if i == 1 else ""
                    # Convert to 1-indexed coordinates (1,1) = top-left
                    self.update_console(f"  {i}. Tile ({row+1}, {col+1}) - 0% mine{marker}")
                if len(safe_tiles) > 10:
                    self.update_console(f"  ... and {len(safe_tiles) - 10} more safe tiles")

            # Show mines to flag
            if mine_tiles:
                self.update_console(f"\n{'='*60}")
                self.update_console(f"FLAG THESE ({len(mine_tiles)} mines) - 100% certain:")
                self.update_console(f"{'='*60}")
                for i, (row, col) in enumerate(mine_tiles[:10], 1):  # Show first 10
                    # Convert to 1-indexed coordinates (1,1) = top-left
                    self.update_console(f"  {i}. Tile ({row+1}, {col+1}) - 100% mine")
                if len(mine_tiles) > 10:
                    self.update_console(f"  ... and {len(mine_tiles) - 10} more mines")

            # If no certain moves, show best guesses
            if not safe_tiles and not mine_tiles:
                self.update_console(f"\n{'='*60}")
                self.update_console("WARNING: No guaranteed moves found!")
                self.update_console(f"{'='*60}")
                if uncertain_tiles:
                    self.update_console("\nBest probability guesses (safest first):")
                    for i, (row, col, prob) in enumerate(uncertain_tiles[:5], 1):
                        # Convert to 1-indexed coordinates (1,1) = top-left
                        self.update_console(f"  {i}. Tile ({row+1}, {col+1}) - {prob*100:.1f}% mine (risk)")
                    self.update_console("\nWarning: All moves involve risk. Choose carefully!")
                else:
                    self.update_console("\nNo covered tiles remaining - board may be complete!")

            # Statistics
            self.update_console(f"\n{'='*60}")
            self.update_console("STATISTICS:")
            self.update_console(f"{'='*60}")
            covered_count = len(safe_tiles) + len(mine_tiles) + len(uncertain_tiles)
            self.update_console(f"  Total covered tiles: {covered_count}")
            self.update_console(f"  Safe moves found: {len(safe_tiles)}")
            self.update_console(f"  Mines to flag: {len(mine_tiles)}")
            self.update_console(f"  Uncertain tiles: {len(uncertain_tiles)}")
            if uncertain_tiles:
                avg_prob = sum(t[2] for t in uncertain_tiles) / len(uncertain_tiles)
                self.update_console(f"  Average mine probability: {avg_prob*100:.1f}%")

            # Recommendation
            self.update_console(f"\n{'='*60}")
            self.update_console("RECOMMENDATION:")
            self.update_console(f"{'='*60}")
            if safe_tiles:
                row, col = safe_tiles[0]
                # Convert to 1-indexed coordinates (1,1) = top-left
                self.update_console(f"  Start by clicking tile ({row+1}, {col+1}) - guaranteed safe!")
                if mine_tiles:
                    self.update_console(f"  Then flag the {len(mine_tiles)} certain mine(s)")
                self.update_console(f"  This will reveal new information for further analysis")
            elif mine_tiles:
                self.update_console(f"  Flag the {len(mine_tiles)} certain mine(s) first")
                self.update_console(f"  Then re-analyze the board for new safe moves")
            elif uncertain_tiles:
                row, col, prob = uncertain_tiles[0]
                # Convert to 1-indexed coordinates (1,1) = top-left
                self.update_console(f"  Best guess: Tile ({row+1}, {col+1}) with {prob*100:.1f}% mine risk")
                self.update_console(f"  Consider if this risk is acceptable")
            else:
                self.update_console(f"  No moves available - check if board is complete!")

            track_complete(task_id, f"Recommendations: {len(safe_tiles)} safe, {len(mine_tiles)} mines")

        except Exception as e:
            self.logger.error(f"Determine error: {e}", exc_info=True)
            self.update_console(f"ERROR: {e}")
            track_fail(task_id, str(e))

    def update_console(self, message: str):
        """
        Update console output with a new message.

        Args:
            message: Message to display
        """
        self.console.config(state=tk.NORMAL)
        self.console.insert(tk.END, message + "\n")
        self.console.see(tk.END)
        self.console.config(state=tk.DISABLED)

    def set_transparency(self, alpha: float):
        """
        Set window transparency.

        Args:
            alpha: Transparency level (0.0 = invisible, 1.0 = opaque)
        """
        self.root.attributes('-alpha', alpha)

    def on_window_close(self):
        """Handle window close event - cleanup screenshots and exit."""
        try:
            self.update_console("\nCleaning up screenshots...")

            # Get screenshot directory
            screenshot_dir = self.screen_capture.screenshot_dir

            # Delete all PNG files in the screenshot directory
            if screenshot_dir.exists():
                deleted_count = 0
                for screenshot_file in screenshot_dir.glob("*.png"):
                    try:
                        screenshot_file.unlink()
                        deleted_count += 1
                    except Exception as e:
                        self.logger.warning(f"Could not delete {screenshot_file}: {e}")

                self.update_console(f"Deleted {deleted_count} screenshot(s)")
            else:
                self.update_console("Screenshot directory not found")

            # Close overlay if exists
            if self.overlay:
                try:
                    self.overlay.destroy()
                except:
                    pass

        except Exception as e:
            self.logger.error(f"Cleanup error: {e}", exc_info=True)
        finally:
            # Destroy the window
            self.root.destroy()
