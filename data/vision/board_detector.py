"""
Board detection module.

Detects minesweeper grid boundaries and tile positions.
"""

import cv2
import numpy as np
from PIL import Image
from dataclasses import dataclass
from typing import Optional, Tuple, List
import logging

from utils.tracking import TrackedOperation
from utils.training_data_loader import get_training_loader


@dataclass
class GridInfo:
    """Information about detected grid structure."""
    rows: int
    cols: int
    tile_positions: np.ndarray  # Shape (rows, cols, 2) for (x, y) centers
    tile_size: Tuple[int, int]  # (width, height) of a single tile
    h_lines: np.ndarray  # Horizontal line positions (y-coordinates)
    v_lines: np.ndarray  # Vertical line positions (x-coordinates)
    consensus_spacing_h: float  # Consensus horizontal spacing
    consensus_spacing_v: float  # Consensus vertical spacing


class BoardDetector:
    """Detects minesweeper board grid structure."""

    def __init__(self):
        """Initialize board detector."""
        self.logger = logging.getLogger(__name__)

        # Load training data for grid spacing hints
        self.training_loader = None
        self.trained_tile_size = None
        self._load_training_hints()

    def _load_training_hints(self):
        """Load grid spacing hints from training data to improve detection accuracy."""
        try:
            self.training_loader = get_training_loader()
            if self.training_loader.aggregated_data:
                spacing = self.training_loader.aggregated_data.get('grid_spacing', {})
                width = spacing.get('mean_tile_width')
                height = spacing.get('mean_tile_height')
                if width and height:
                    self.trained_tile_size = (width, height)
                    self.logger.info(
                        f"Using trained tile size hint: {width:.1f}x{height:.1f}px "
                        f"(from {spacing.get('tile_width_samples', 0)} samples)"
                    )
        except Exception as e:
            self.logger.debug(f"Training data not available for grid hints: {e}")

    def _adaptive_edge_detection(self, gray: np.ndarray) -> np.ndarray:
        """
        Adaptive edge detection based on image contrast.

        Different Minesweeper themes have different contrast levels.
        This method adjusts Canny thresholds based on the image characteristics.

        Args:
            gray: Grayscale image

        Returns:
            Edge detection result
        """
        # Calculate image contrast (standard deviation)
        contrast = gray.std()
        self.logger.debug(f"Image contrast: {contrast:.1f}")

        if contrast < 30:  # Low contrast image (faint grid lines)
            # Use histogram equalization to boost contrast
            gray_eq = cv2.equalizeHist(gray)
            lower, upper = 20, 60
            self.logger.debug("Low contrast detected - using aggressive thresholds (20, 60)")
        elif contrast > 80:  # High contrast image (thick, dark lines)
            # Use conservative thresholds to avoid noise
            gray_eq = gray
            lower, upper = 60, 150
            self.logger.debug("High contrast detected - using conservative thresholds (60, 150)")
        else:  # Normal contrast
            gray_eq = gray
            lower, upper = 40, 100
            self.logger.debug("Normal contrast detected - using standard thresholds (40, 100)")

        edges = cv2.Canny(gray_eq, lower, upper, apertureSize=3)
        return edges

    def _enhance_grid_lines(self, gray: np.ndarray) -> np.ndarray:
        """
        Enhance grid lines using morphological operations and contrast enhancement.

        This preprocessing step helps detect both thick and thin grid lines more reliably.

        Args:
            gray: Grayscale image

        Returns:
            Enhanced grayscale image with emphasized grid lines
        """
        # Remove noise with gentle blur
        gray = cv2.GaussianBlur(gray, (3, 3), 0)

        # Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Morphological closing to connect broken lines
        # Horizontal kernel for horizontal lines
        kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 1))
        closed_h = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel_h)

        # Vertical kernel for vertical lines
        kernel_v = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 15))
        closed_v = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel_v)

        # Combine both directional enhancements
        closed = cv2.bitwise_or(closed_h, closed_v)

        self.logger.debug("Grid line enhancement applied")
        return closed

    def detect_grid(self, image: Image.Image) -> Optional[GridInfo]:
        """
        Detect grid structure in the captured image.

        Args:
            image: PIL Image of the minesweeper board

        Returns:
            GridInfo object or None if detection failed
        """
        with TrackedOperation("vision-system", "Detecting minesweeper grid") as tracker:
            # Convert PIL to numpy array (BGR for OpenCV)
            img_array = np.array(image)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            try:
                tracker.update("Finding grid lines in image...")

                # Find grid lines
                h_lines, v_lines = self.find_grid_lines(img_bgr)

                if len(h_lines) < 2 or len(v_lines) < 2:
                    self.logger.error("Insufficient grid lines detected")
                    tracker.complete("Grid detection failed: insufficient lines")
                    return None

                tracker.update(f"Detected {len(h_lines)}H x {len(v_lines)}V lines, calculating grid...")

                # Calculate grid dimensions
                rows = len(h_lines) - 1
                cols = len(v_lines) - 1

                # Calculate tile positions
                tile_positions = self.calculate_tile_positions(h_lines, v_lines)

                # Calculate tile size
                tile_width = int(np.mean(np.diff(v_lines)))
                tile_height = int(np.mean(np.diff(h_lines)))

                # Calculate consensus spacing
                consensus_spacing_h = self._calculate_consensus_spacing(h_lines)
                consensus_spacing_v = self._calculate_consensus_spacing(v_lines)

                grid_info = GridInfo(
                    rows=rows,
                    cols=cols,
                    tile_positions=tile_positions,
                    tile_size=(tile_width, tile_height),
                    h_lines=h_lines,
                    v_lines=v_lines,
                    consensus_spacing_h=consensus_spacing_h,
                    consensus_spacing_v=consensus_spacing_v
                )

                self.logger.info(
                    f"Grid detected: {rows}x{cols}, tile size: {tile_width}x{tile_height}, "
                    f"consensus spacing: {consensus_spacing_h:.1f}x{consensus_spacing_v:.1f}"
                )

                tracker.complete(f"Grid detection complete: {rows}x{cols}, {tile_width}x{tile_height}px tiles")
                return grid_info

            except Exception as e:
                self.logger.error(f"Grid detection failed: {e}", exc_info=True)
                return None

    def find_grid_lines(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Find horizontal and vertical grid lines with improved robustness.

        Args:
            image: Image in BGR format

        Returns:
            Tuple of (horizontal_lines, vertical_lines) as sorted arrays of positions
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        height, width = gray.shape

        # PHASE 1 IMPROVEMENT: Apply grid line enhancement preprocessing
        enhanced = self._enhance_grid_lines(gray)

        # PHASE 2 IMPROVEMENT: Use adaptive edge detection based on image contrast
        # Strategy 1: Adaptive Canny on original gray (contrast-aware thresholds)
        edges1 = self._adaptive_edge_detection(gray)

        # Strategy 2: Standard Canny on enhanced image (for clear lines)
        edges2 = cv2.Canny(enhanced, 40, 120, apertureSize=3)

        # Strategy 3: Sensitive Canny on enhanced image (for faint lines)
        edges3 = cv2.Canny(enhanced, 20, 60, apertureSize=3)

        # Combine edge detection results (adaptive gets priority)
        edges = cv2.bitwise_or(edges1, edges2)
        edges = cv2.bitwise_or(edges, edges3)

        # Dilate edges slightly to connect nearby line segments
        kernel = np.ones((2, 2), np.uint8)
        edges = cv2.dilate(edges, kernel, iterations=1)

        # Try multiple Hough Transform parameter sets
        h_positions_all = []
        v_positions_all = []

        # Minimum line length requirements - adjusted for rectangular boards
        # For wide boards (width > height * 1.5), use more lenient vertical line requirements
        # This handles cases like 16x30 boards where vertical lines may be fragmented
        aspect_ratio = width / height if height > 0 else 1.0

        if aspect_ratio > 1.5:
            # Wide board: relax vertical line requirements
            min_h_length = int(width * 0.6)   # Horizontal: 60% of width
            min_v_length = int(height * 0.4)  # Vertical: 40% of height (more lenient)
            self.logger.debug(f"Wide board detected (aspect {aspect_ratio:.2f}), using lenient vertical line detection")
        elif aspect_ratio < 0.67:
            # Tall board: relax horizontal line requirements
            min_h_length = int(width * 0.4)   # Horizontal: 40% of width (more lenient)
            min_v_length = int(height * 0.6)  # Vertical: 60% of height
            self.logger.debug(f"Tall board detected (aspect {aspect_ratio:.2f}), using lenient horizontal line detection")
        else:
            # Square-ish board: use standard requirements
            min_h_length = int(width * 0.6)
            min_v_length = int(height * 0.6)

        # Parameter set 1: Standard detection with strict length requirements
        lines1 = cv2.HoughLinesP(
            edges, rho=1, theta=np.pi / 180,
            threshold=50, minLineLength=max(min_h_length, min_v_length), maxLineGap=15
        )
        if lines1 is not None:
            h_pos, v_pos = self._extract_line_positions(lines1, width, height, min_h_length, min_v_length)
            h_positions_all.extend(h_pos)
            v_positions_all.extend(v_pos)

        # Parameter set 2: More sensitive but still requires long lines
        lines2 = cv2.HoughLinesP(
            edges, rho=1, theta=np.pi / 180,
            threshold=30, minLineLength=int(min(min_h_length, min_v_length) * 0.85), maxLineGap=20
        )
        if lines2 is not None:
            h_pos, v_pos = self._extract_line_positions(lines2, width, height, min_h_length, min_v_length)
            h_positions_all.extend(h_pos)
            v_positions_all.extend(v_pos)

        # Parameter set 3: Less sensitive for very clear lines
        lines3 = cv2.HoughLinesP(
            edges, rho=1, theta=np.pi / 180,
            threshold=70, minLineLength=max(min_h_length, min_v_length), maxLineGap=10
        )
        if lines3 is not None:
            h_pos, v_pos = self._extract_line_positions(lines3, width, height, min_h_length, min_v_length)
            h_positions_all.extend(h_pos)
            v_positions_all.extend(v_pos)

        if not h_positions_all and not v_positions_all:
            self.logger.warning("No lines detected with any method")
            # Fallback: try to detect grid by color transitions
            return self._detect_grid_by_color(image)

        # PHASE 1 IMPROVEMENT: Use adaptive clustering threshold based on image size
        # Larger images need more tolerance to handle thicker lines
        cluster_threshold = max(8, int(min(width, height) * 0.008))  # ~0.8% of dimension
        self.logger.debug(f"Using adaptive clustering threshold: {cluster_threshold}px")

        # Remove duplicates and sort with adaptive clustering
        h_lines = self._cluster_lines(h_positions_all, threshold=cluster_threshold)
        v_lines = self._cluster_lines(v_positions_all, threshold=cluster_threshold)

        # CRITICAL FIX: If we have horizontal lines but no vertical lines, synthesize them
        if len(h_lines) >= 2 and len(v_lines) < 2:
            self.logger.warning(f"Found {len(h_lines)} horizontal lines but only {len(v_lines)} vertical lines")
            self.logger.info("Synthesizing vertical grid lines from horizontal spacing and training data")
            v_lines = self._synthesize_vertical_lines(width, h_lines)

        # Similarly, if we have vertical lines but no horizontal lines
        if len(v_lines) >= 2 and len(h_lines) < 2:
            self.logger.warning(f"Found {len(v_lines)} vertical lines but only {len(h_lines)} horizontal lines")
            self.logger.info("Synthesizing horizontal grid lines from vertical spacing and training data")
            h_lines = self._synthesize_horizontal_lines(height, v_lines)

        # Fit to regular grid pattern
        h_lines, v_lines = self._fit_to_regular_grid(h_lines, v_lines, image.shape)

        # Validate and potentially refine grid
        h_lines, v_lines = self._refine_grid_lines(h_lines, v_lines, image.shape)

        self.logger.info(
            f"Detected {len(h_lines)} horizontal and {len(v_lines)} vertical lines"
        )

        # PHASE 1 IMPROVEMENT: Save debug visualization
        self._save_debug_visualization(image, h_lines, v_lines, edges, enhanced)

        return h_lines, v_lines

    def _extract_line_positions(
        self,
        lines: np.ndarray,
        img_width: int,
        img_height: int,
        min_h_length: int,
        min_v_length: int
    ) -> Tuple[List[int], List[int]]:
        """
        Extract horizontal and vertical line positions with length filtering.

        Args:
            lines: Lines from HoughLinesP
            img_width: Image width
            img_height: Image height
            min_h_length: Minimum horizontal line length
            min_v_length: Minimum vertical line length

        Returns:
            Tuple of (h_positions, v_positions)
        """
        h_positions = []
        v_positions = []

        for line in lines:
            x1, y1, x2, y2 = line[0]
            line_length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)

            # Check if line is horizontal (small y difference)
            if abs(y2 - y1) < 5 and line_length >= min_h_length * 0.85:
                y_pos = (y1 + y2) // 2
                h_positions.append(y_pos)

            # Check if line is vertical (small x difference)
            elif abs(x2 - x1) < 5 and line_length >= min_v_length * 0.85:
                x_pos = (x1 + x2) // 2
                v_positions.append(x_pos)

        return h_positions, v_positions

    def _detect_grid_by_color(
        self,
        image: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fallback method: detect grid by analyzing color transitions.

        Args:
            image: Image in BGR format

        Returns:
            Tuple of (horizontal_lines, vertical_lines)
        """
        self.logger.info("Attempting grid detection by color transitions")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Detect horizontal lines by scanning columns
        h_positions = []
        v_positions = []

        # Sample every 10th row/column for efficiency
        for y in range(0, h, max(1, h // 100)):
            row = gray[y, :]
            # Find transitions (likely grid lines)
            diff = np.abs(np.diff(row.astype(int)))
            peaks = np.where(diff > 30)[0]
            if len(peaks) > 5:  # Likely a grid line row
                h_positions.append(y)

        for x in range(0, w, max(1, w // 100)):
            col = gray[:, x]
            diff = np.abs(np.diff(col.astype(int)))
            peaks = np.where(diff > 30)[0]
            if len(peaks) > 5:  # Likely a grid line column
                v_positions.append(x)

        h_lines = self._cluster_lines(h_positions, threshold=10)
        v_lines = self._cluster_lines(v_positions, threshold=10)

        return h_lines, v_lines

    def _synthesize_vertical_lines(self, width: int, h_lines: np.ndarray) -> np.ndarray:
        """
        Synthesize vertical grid lines when they can't be detected.

        Uses horizontal line spacing and training data to infer tile width.

        Args:
            width: Image width
            h_lines: Detected horizontal lines

        Returns:
            Synthesized vertical line positions
        """
        # Estimate tile size from horizontal spacing
        h_spacing = np.median(np.diff(h_lines)) if len(h_lines) > 1 else width / 20

        # If we have training data, use it to infer vertical spacing
        if self.trained_tile_size:
            # Assume square tiles (or use training ratio)
            tile_width = self.trained_tile_size[0]
            self.logger.info(f"Using trained tile width: {tile_width:.1f}px")
        else:
            # Assume square tiles if no training data
            tile_width = h_spacing
            self.logger.info(f"Assuming square tiles with width: {tile_width:.1f}px")

        # Generate regular vertical lines across the width
        n_vertical = int(round(width / tile_width)) + 1
        v_lines = np.array([i * tile_width for i in range(n_vertical)])

        # Ensure lines fit within image bounds
        v_lines = v_lines[v_lines <= width]

        self.logger.info(f"Synthesized {len(v_lines)} vertical lines with spacing {tile_width:.1f}px")
        return v_lines

    def _synthesize_horizontal_lines(self, height: int, v_lines: np.ndarray) -> np.ndarray:
        """
        Synthesize horizontal grid lines when they can't be detected.

        Uses vertical line spacing and training data to infer tile height.

        Args:
            height: Image height
            v_lines: Detected vertical lines

        Returns:
            Synthesized horizontal line positions
        """
        # Estimate tile size from vertical spacing
        v_spacing = np.median(np.diff(v_lines)) if len(v_lines) > 1 else height / 20

        # If we have training data, use it to infer horizontal spacing
        if self.trained_tile_size:
            # Assume square tiles (or use training ratio)
            tile_height = self.trained_tile_size[1]
            self.logger.info(f"Using trained tile height: {tile_height:.1f}px")
        else:
            # Assume square tiles if no training data
            tile_height = v_spacing
            self.logger.info(f"Assuming square tiles with height: {tile_height:.1f}px")

        # Generate regular horizontal lines across the height
        n_horizontal = int(round(height / tile_height)) + 1
        h_lines = np.array([i * tile_height for i in range(n_horizontal)])

        # Ensure lines fit within image bounds
        h_lines = h_lines[h_lines <= height]

        self.logger.info(f"Synthesized {len(h_lines)} horizontal lines with spacing {tile_height:.1f}px")
        return h_lines

    def _refine_grid_lines(
        self,
        h_lines: np.ndarray,
        v_lines: np.ndarray,
        image_shape: Tuple[int, int, int]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Refine detected grid lines to ensure regular spacing.

        Args:
            h_lines: Horizontal line positions
            v_lines: Vertical line positions
            image_shape: Shape of the image

        Returns:
            Refined (h_lines, v_lines)
        """
        if len(h_lines) < 2 or len(v_lines) < 2:
            return h_lines, v_lines

        # Calculate expected spacing
        h_spacing = np.median(np.diff(h_lines))
        v_spacing = np.median(np.diff(v_lines))

        # Check for missing lines and interpolate
        h_lines_refined = self._interpolate_missing_lines(h_lines, h_spacing, image_shape[0])
        v_lines_refined = self._interpolate_missing_lines(v_lines, v_spacing, image_shape[1])

        return h_lines_refined, v_lines_refined

    def _interpolate_missing_lines(
        self,
        lines: np.ndarray,
        expected_spacing: float,
        max_pos: int
    ) -> np.ndarray:
        """
        Interpolate missing grid lines based on expected spacing.

        Args:
            lines: Detected line positions
            expected_spacing: Expected spacing between lines
            max_pos: Maximum position (image dimension)

        Returns:
            Refined line positions
        """
        if len(lines) < 2:
            return lines

        refined = [lines[0]]
        tolerance = expected_spacing * 0.4

        for i in range(1, len(lines)):
            gap = lines[i] - refined[-1]

            if gap > expected_spacing + tolerance:
                # Missing lines detected - interpolate
                n_missing = int(round(gap / expected_spacing)) - 1
                for j in range(1, n_missing + 1):
                    interpolated = refined[-1] + j * expected_spacing
                    if interpolated < max_pos:
                        refined.append(int(interpolated))

            refined.append(lines[i])

        return np.array(refined)

    def _fit_to_regular_grid(
        self,
        h_lines: np.ndarray,
        v_lines: np.ndarray,
        image_shape: Tuple[int, int, int]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fit detected lines to a regular grid pattern.

        This removes outliers and ensures the grid has regular spacing.

        Args:
            h_lines: Horizontal line positions
            v_lines: Vertical line positions
            image_shape: Shape of the image

        Returns:
            Refined (h_lines, v_lines) forming a regular grid
        """
        if len(h_lines) < 2 or len(v_lines) < 2:
            return h_lines, v_lines

        # Find the most common spacing for both directions
        h_lines_fitted = self._find_regular_spacing(h_lines, image_shape[0])
        v_lines_fitted = self._find_regular_spacing(v_lines, image_shape[1])

        return h_lines_fitted, v_lines_fitted

    def _find_regular_spacing(
        self,
        lines: np.ndarray,
        max_dimension: int
    ) -> np.ndarray:
        """
        Find the most regular spacing pattern in detected lines.

        Uses a robust approach to identify the dominant regular grid pattern.

        Args:
            lines: Detected line positions
            max_dimension: Maximum dimension (height or width)

        Returns:
            Refined line positions with regular spacing
        """
        if len(lines) < 3:
            return lines

        # Try different tile sizes and find the one that best fits the detected lines
        best_score = -1
        best_grid = None
        best_spacing = None

        # Calculate all gaps between consecutive lines to estimate tile size range
        gaps = np.diff(lines)
        min_gap = np.min(gaps)
        max_gap = np.max(gaps)
        median_gap = np.median(gaps)

        # Determine search range - prioritize trained spacing if available
        if self.trained_tile_size:
            # Use average of trained width/height as reference
            trained_size = np.mean(self.trained_tile_size)
            # Search ±30% around trained size with priority
            priority_min = int(trained_size * 0.7)
            priority_max = int(trained_size * 1.3)
            self.logger.debug(f"Prioritizing tile size range {priority_min}-{priority_max}px (trained: {trained_size:.1f}px)")
        else:
            priority_min = priority_max = None

        # Build list of tile sizes to try, with trained sizes first
        tile_sizes_to_try = []

        # First, add priority range if we have training data
        if priority_min is not None:
            tile_sizes_to_try.extend(range(priority_min, priority_max + 1))

        # Then add fallback range (median-based), excluding already-tried sizes
        fallback_min = max(10, int(median_gap * 0.7))
        fallback_max = min(int(median_gap * 1.3), int(max_dimension / 5))
        for size in range(fallback_min, fallback_max + 1):
            if priority_min is None or not (priority_min <= size <= priority_max):
                tile_sizes_to_try.append(size)

        # Try tile sizes in priority order
        for tile_size in tile_sizes_to_try:
            # Calculate how many tiles would fit
            n_tiles = int(round(max_dimension / tile_size))

            # Skip if unreasonable grid size
            if n_tiles < 5 or n_tiles > 50:
                continue

            # Try multiple starting offsets to find the best fit
            # This handles cases where the first/last grid lines might be missing
            best_offset_score = -1
            best_offset_grid = None

            # PHASE 2 IMPROVEMENT: Simplified and more targeted offset search
            # Try fewer, more targeted starting offsets
            # Priority order: detected lines > trained data > edge positions
            start_positions = []

            # Priority 1: Start from first detected line (most reliable)
            start_positions.append(lines[0] % tile_size)

            # Priority 2: Start from last detected line
            if len(lines) > 1:
                start_positions.append(lines[-1] % tile_size)

            # Priority 3: Start from median detected line (if enough lines)
            if len(lines) >= 3:
                start_positions.append(lines[len(lines) // 2] % tile_size)

            # Priority 4: Try half-tile offset from first line (catches off-by-half patterns)
            start_positions.append((lines[0] + tile_size / 2) % tile_size)

            # Priority 5: Only try edge offsets if trained data strongly suggests it
            # This avoids false positives from random edge features
            if self.trained_tile_size:
                # Just try a few strategic edge positions
                for edge_offset in [0, int(tile_size * 0.1), int(tile_size * 0.2)]:
                    if edge_offset < tile_size:
                        start_positions.append(edge_offset)

            for start_offset in start_positions:
                candidate_grid = [start_offset + i * tile_size for i in range(-1, n_tiles + 3)]
                candidate_grid = [pos for pos in candidate_grid if 0 <= pos <= max_dimension]

                if len(candidate_grid) < 3:
                    continue

                # Score this grid based on how well it matches detected lines
                score = self._score_grid_fit(np.array(candidate_grid), lines, tile_size)

                if score > best_offset_score:
                    best_offset_score = score
                    best_offset_grid = candidate_grid

            if best_offset_score > best_score:
                best_score = best_offset_score
                best_grid = best_offset_grid
                best_spacing = tile_size

        if best_grid is None or best_score < 0.3:
            # Fallback to simple median spacing
            self.logger.warning("Could not find regular grid pattern, using median spacing")
            return self._fallback_regular_spacing(lines, median_gap, max_dimension)

        self.logger.debug(f"Best grid spacing: {best_spacing} pixels (score: {best_score:.2f}, {len(best_grid)} lines)")

        # Post-process: ensure the grid spans close to the full image dimension
        # If the grid doesn't start near 0 or end near max_dimension, extend it
        final_grid = self._ensure_full_coverage(np.array(best_grid), best_spacing, max_dimension)

        return final_grid

    def _ensure_full_coverage(
        self,
        grid: np.ndarray,
        spacing: float,
        max_dimension: int
    ) -> np.ndarray:
        """
        Ensure grid lines cover the full image dimension.

        Adds missing lines at the start or end if needed.

        Args:
            grid: Current grid line positions
            spacing: Grid spacing (tile size)
            max_dimension: Maximum dimension (height or width)

        Returns:
            Extended grid with full coverage
        """
        if len(grid) < 2:
            return grid

        extended_grid = list(grid)

        # Check if we need lines at the start
        if grid[0] > spacing * 0.7:
            # Likely missing lines at the beginning
            n_prepend = int(round(grid[0] / spacing))
            for i in range(n_prepend, 0, -1):
                pos = grid[0] - i * spacing
                if pos >= -spacing * 0.3:  # Allow slightly negative to catch edge lines
                    extended_grid.insert(0, max(0, int(pos)))

        # Check if we need lines at the end
        remaining = max_dimension - grid[-1]
        if remaining > spacing * 0.7:
            # Likely missing lines at the end
            n_append = int(round(remaining / spacing))
            for i in range(1, n_append + 1):
                pos = grid[-1] + i * spacing
                if pos <= max_dimension + spacing * 0.3:  # Allow slightly beyond edge
                    extended_grid.append(min(max_dimension, int(pos)))

        return np.array(extended_grid)

    def _score_grid_fit(
        self,
        candidate_grid: np.ndarray,
        detected_lines: np.ndarray,
        tile_size: float
    ) -> float:
        """
        Score how well a candidate regular grid fits the detected lines.

        Args:
            candidate_grid: Candidate regular grid positions
            detected_lines: Actually detected line positions
            tile_size: Tile size of candidate grid

        Returns:
            Score between 0 and 1 (higher is better)
        """
        tolerance = tile_size * 0.25

        # Count how many detected lines are close to candidate grid lines
        matches = 0
        for detected in detected_lines:
            distances = np.abs(candidate_grid - detected)
            if np.min(distances) <= tolerance:
                matches += 1

        # Score is percentage of detected lines that match
        detection_coverage = matches / len(detected_lines)

        # Also penalize if too many candidate lines have no match
        reverse_matches = 0
        for candidate in candidate_grid:
            distances = np.abs(detected_lines - candidate)
            if np.min(distances) <= tolerance:
                reverse_matches += 1

        candidate_coverage = reverse_matches / len(candidate_grid)

        # Bonus for having more lines (prefer grids that span the full image)
        line_count_bonus = min(len(candidate_grid) / 20.0, 0.1)  # Up to 0.1 bonus

        # PHASE 2 IMPROVEMENT: MUCH STRONGER bonus for matching trained tile size
        # This prioritizes patterns that match your actual game dimensions
        training_bonus = 0.0
        if self.trained_tile_size:
            # Use average of trained width/height as reference
            trained_size = np.mean(self.trained_tile_size)
            size_diff_ratio = abs(tile_size - trained_size) / trained_size

            if size_diff_ratio < 0.05:    # Within 5% of trained size
                training_bonus = 0.40      # Was 0.15 - MUCH stronger
                self.logger.debug(f"Excellent trained size match: {tile_size:.1f} ≈ {trained_size:.1f} (+0.40)")
            elif size_diff_ratio < 0.10:  # Within 10% of trained size
                training_bonus = 0.25      # Was 0.08
                self.logger.debug(f"Good trained size match: {tile_size:.1f} ≈ {trained_size:.1f} (+0.25)")
            elif size_diff_ratio < 0.20:  # Within 20% of trained size
                training_bonus = 0.15      # Was 0.03
                self.logger.debug(f"Fair trained size match: {tile_size:.1f} ≈ {trained_size:.1f} (+0.15)")
            elif size_diff_ratio < 0.30:  # Within 30% of trained size
                training_bonus = 0.05      # Small bonus
                self.logger.debug(f"Weak trained size match: {tile_size:.1f} ≈ {trained_size:.1f} (+0.05)")

        # PHASE 2 IMPROVEMENT: Rebalanced scoring to give more weight to training data
        # Original: 0.65 * detection + 0.25 * candidate + 0.10 * bonuses
        # New:      0.50 * detection + 0.20 * candidate + up to 0.50 in bonuses
        score = 0.50 * detection_coverage + 0.20 * candidate_coverage + line_count_bonus + training_bonus

        return score

    def _fallback_regular_spacing(
        self,
        lines: np.ndarray,
        expected_spacing: float,
        max_dimension: int
    ) -> np.ndarray:
        """
        Fallback method using simple median spacing.

        Args:
            lines: Detected line positions
            expected_spacing: Expected spacing between lines
            max_dimension: Maximum dimension

        Returns:
            Grid with regular spacing
        """
        # Filter out lines that don't fit the regular pattern
        refined = [lines[0]]
        tolerance = expected_spacing * 0.3

        for line in lines[1:]:
            expected_pos = refined[-1] + expected_spacing
            if abs(line - expected_pos) <= tolerance:
                refined.append(line)
            elif line - refined[-1] > expected_spacing * 1.5:
                # Missing line - interpolate
                n_missing = int(round((line - refined[-1]) / expected_spacing)) - 1
                for j in range(1, n_missing + 1):
                    interpolated = refined[-1] + j * expected_spacing
                    if interpolated < max_dimension:
                        refined.append(int(interpolated))
                refined.append(line)

        return np.array(refined)

    def _calculate_consensus_spacing(
        self,
        lines: np.ndarray,
        consensus_threshold: float = 0.85
    ) -> float:
        """
        Calculate the consensus spacing from detected lines.

        Finds the most common spacing where 85%+ of lines agree on this spacing.

        Args:
            lines: Array of line positions
            consensus_threshold: Fraction of lines that should agree (0.85 = 85%)

        Returns:
            Consensus spacing in pixels
        """
        if len(lines) < 2:
            return 0.0

        # Calculate all gaps between consecutive lines
        gaps = np.diff(lines)

        if len(gaps) == 0:
            return 0.0

        # Use median as a robust estimator
        median_gap = np.median(gaps)

        # Count how many gaps are within 20% of the median
        tolerance = median_gap * 0.2
        consistent_gaps = gaps[np.abs(gaps - median_gap) <= tolerance]

        # Calculate consensus ratio
        consensus_ratio = len(consistent_gaps) / len(gaps)

        if consensus_ratio >= consensus_threshold:
            # Strong consensus - use mean of consistent gaps
            consensus_spacing = np.mean(consistent_gaps)
            self.logger.debug(
                f"Consensus spacing: {consensus_spacing:.1f}px "
                f"({consensus_ratio:.1%} agreement)"
            )
            return float(consensus_spacing)
        else:
            # No strong consensus, use median as fallback
            self.logger.debug(
                f"Weak consensus ({consensus_ratio:.1%}), using median"
            )
            return float(median_gap)

    def _cluster_lines(self, positions: List[int], threshold: int = 10) -> np.ndarray:
        """
        Cluster similar line positions.

        Args:
            positions: List of line positions
            threshold: Distance threshold for clustering

        Returns:
            Sorted array of clustered positions
        """
        if not positions:
            return np.array([])

        positions = sorted(positions)
        clusters = []
        current_cluster = [positions[0]]

        for pos in positions[1:]:
            if pos - current_cluster[-1] <= threshold:
                current_cluster.append(pos)
            else:
                # Save mean of current cluster
                clusters.append(int(np.mean(current_cluster)))
                current_cluster = [pos]

        # Add last cluster
        clusters.append(int(np.mean(current_cluster)))

        return np.array(clusters)

    def _save_debug_visualization(
        self,
        image: np.ndarray,
        h_lines: np.ndarray,
        v_lines: np.ndarray,
        edges: np.ndarray,
        enhanced: Optional[np.ndarray] = None
    ) -> None:
        """
        Save debug visualization showing detected lines and edge detection.

        This creates a side-by-side comparison image showing:
        1. Original image
        2. Enhanced image (if provided)
        3. Edge detection result
        4. Final grid lines overlaid on original

        Args:
            image: Original image in BGR format
            h_lines: Detected horizontal line positions
            v_lines: Detected vertical line positions
            edges: Edge detection result (grayscale)
            enhanced: Enhanced grayscale image (optional)
        """
        try:
            # Create debug output directory
            from pathlib import Path
            debug_dir = Path(__file__).parent.parent / "debug_output"
            debug_dir.mkdir(exist_ok=True)

            # Create visualization with detected lines
            debug_img = image.copy()

            # Draw detected horizontal lines in red
            for y in h_lines:
                cv2.line(debug_img, (0, int(y)), (image.shape[1], int(y)), (0, 0, 255), 2)
                # Add line position label
                cv2.putText(
                    debug_img, f"{int(y)}",
                    (5, int(y) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1
                )

            # Draw detected vertical lines in green
            for x in v_lines:
                cv2.line(debug_img, (int(x), 0), (int(x), image.shape[0]), (0, 255, 0), 2)
                # Add line position label
                cv2.putText(
                    debug_img, f"{int(x)}",
                    (int(x) + 5, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1
                )

            # Add grid info text
            grid_text = f"Grid: {len(h_lines)}H x {len(v_lines)}V"
            cv2.putText(
                debug_img, grid_text,
                (10, image.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2
            )

            # Convert edge detection to BGR for visualization
            debug_edges = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)

            # Build comparison images
            if enhanced is not None:
                # Show 4-panel: original, enhanced, edges, detected
                debug_enhanced = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
                # Resize all to same height for comparison
                h = min(image.shape[0], 800)  # Max height 800px
                scale = h / image.shape[0]
                w = int(image.shape[1] * scale)

                img_resized = cv2.resize(image, (w, h))
                enhanced_resized = cv2.resize(debug_enhanced, (w, h))
                edges_resized = cv2.resize(debug_edges, (w, h))
                debug_resized = cv2.resize(debug_img, (w, h))

                # Add labels
                label_height = 30
                for img, label in [
                    (img_resized, "Original"),
                    (enhanced_resized, "Enhanced"),
                    (edges_resized, "Edges"),
                    (debug_resized, "Detected Grid")
                ]:
                    cv2.rectangle(img, (0, 0), (w, label_height), (0, 0, 0), -1)
                    cv2.putText(
                        img, label, (10, 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2
                    )

                combined = np.hstack([img_resized, enhanced_resized, edges_resized, debug_resized])
            else:
                # Show 3-panel: original, edges, detected
                h = min(image.shape[0], 800)
                scale = h / image.shape[0]
                w = int(image.shape[1] * scale)

                img_resized = cv2.resize(image, (w, h))
                edges_resized = cv2.resize(debug_edges, (w, h))
                debug_resized = cv2.resize(debug_img, (w, h))

                combined = np.hstack([img_resized, edges_resized, debug_resized])

            # Save debug image
            output_path = debug_dir / "grid_detection_debug.png"
            cv2.imwrite(str(output_path), combined)
            self.logger.info(f"Saved debug visualization to {output_path}")

        except Exception as e:
            self.logger.warning(f"Failed to save debug visualization: {e}")

    def calculate_tile_positions(
        self,
        h_lines: np.ndarray,
        v_lines: np.ndarray
    ) -> np.ndarray:
        """
        Calculate center positions of all tiles.

        Args:
            h_lines: Horizontal line positions
            v_lines: Vertical line positions

        Returns:
            3D array of shape (rows, cols, 2) with (x, y) positions
        """
        rows = len(h_lines) - 1
        cols = len(v_lines) - 1

        positions = np.zeros((rows, cols, 2), dtype=int)

        for row in range(rows):
            y_center = (h_lines[row] + h_lines[row + 1]) // 2

            for col in range(cols):
                x_center = (v_lines[col] + v_lines[col + 1]) // 2
                positions[row, col] = [x_center, y_center]

        return positions

    def validate_grid(
        self,
        grid_info: GridInfo,
        tile_values: Optional[np.ndarray] = None
    ) -> bool:
        """
        Validate that detected grid is reasonable.

        Args:
            grid_info: Grid information to validate
            tile_values: Optional 2D array of detected tile values for validation

        Returns:
            True if grid is valid
        """
        # Check minimum grid size
        if grid_info.rows < 5 or grid_info.cols < 5:
            self.logger.warning(f"Grid too small: {grid_info.rows}x{grid_info.cols}")
            return False

        # Check maximum grid size
        if grid_info.rows > 50 or grid_info.cols > 50:
            self.logger.warning(f"Grid too large: {grid_info.rows}x{grid_info.cols}")
            return False

        # Check tile size
        tile_w, tile_h = grid_info.tile_size
        if tile_w < 10 or tile_h < 10:
            self.logger.warning(f"Tiles too small: {tile_w}x{tile_h}")
            return False

        # Check for regular spacing
        if not self._check_regular_spacing(grid_info):
            self.logger.warning("Grid spacing is irregular")
            return False

        # If tile values provided, validate consistency
        if tile_values is not None:
            if not self._validate_tile_consistency(tile_values):
                self.logger.warning("Tile values appear inconsistent with grid")
                return False

        return True

    def _check_regular_spacing(self, grid_info: GridInfo) -> bool:
        """
        Check if grid has regular spacing.

        Args:
            grid_info: Grid information

        Returns:
            True if spacing is regular
        """
        # Check horizontal spacing
        x_positions = grid_info.tile_positions[:, :, 0]
        x_diffs = np.diff(x_positions, axis=1)
        x_std = np.std(x_diffs)

        # Check vertical spacing
        y_positions = grid_info.tile_positions[:, :, 1]
        y_diffs = np.diff(y_positions, axis=0)
        y_std = np.std(y_diffs)

        # Spacing should be consistent (low standard deviation)
        tile_w, tile_h = grid_info.tile_size
        x_threshold = tile_w * 0.15  # Allow 15% variation
        y_threshold = tile_h * 0.15

        return x_std < x_threshold and y_std < y_threshold

    def _validate_tile_consistency(self, tile_values: np.ndarray) -> bool:
        """
        Validate that tile values make sense for a Minesweeper grid.

        Args:
            tile_values: 2D array of tile values

        Returns:
            True if values are consistent
        """
        # Count different tile types
        unique, counts = np.unique(tile_values, return_counts=True)

        # Should have mix of different values (not all same)
        if len(unique) < 2:
            return False

        # Should not have too many unknown tiles
        unknown_count = np.sum(tile_values == -2)
        unknown_ratio = unknown_count / tile_values.size

        if unknown_ratio > 0.5:  # More than 50% unknown
            self.logger.warning(
                f"Too many unknown tiles: {unknown_ratio:.1%}"
            )
            return False

        return True

    def detect_grid_with_validation(
        self,
        image: Image.Image,
        max_attempts: int = 3
    ) -> Optional[GridInfo]:
        """
        Detect grid with multiple validation attempts.

        Args:
            image: PIL Image of the minesweeper board
            max_attempts: Maximum detection attempts

        Returns:
            GridInfo object or None if detection failed
        """
        for attempt in range(max_attempts):
            grid_info = self.detect_grid(image)

            if grid_info is None:
                continue

            if self.validate_grid(grid_info):
                return grid_info

            self.logger.warning(
                f"Grid validation failed (attempt {attempt + 1}/{max_attempts})"
            )

        return None
