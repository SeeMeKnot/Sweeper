"""
Grid preprocessing module.

Enhances grid lines in minesweeper board images to improve detection accuracy.
Draws thick, high-contrast lines over detected grid lines and borders.
"""

import cv2
import numpy as np
from PIL import Image
from typing import Tuple, List, Optional
import logging
from dataclasses import dataclass

from vision.board_detector import GridInfo
from utils.tracking import TrackedOperation


@dataclass
class GridEnhancementInfo:
    """Information about grid enhancement operation."""
    border_drawn: bool
    horizontal_lines_drawn: int
    vertical_lines_drawn: int
    consensus_spacing_h: float
    consensus_spacing_v: float
    enhancement_time_ms: float


class GridPreprocessor:
    """
    Preprocesses minesweeper board images by enhancing grid lines.

    This class draws thick, high-contrast lines over detected grid lines
    to make tile boundaries crystal clear for improved classification.
    """

    def __init__(self, line_thickness: int = 10, line_color: Tuple[int, int, int] = (0, 0, 0)):
        """
        Initialize grid preprocessor.

        Args:
            line_thickness: Thickness of drawn grid lines in pixels
            line_color: BGR color tuple for grid lines (default: black)
        """
        self.logger = logging.getLogger(__name__)
        self.line_thickness = line_thickness
        self.line_color = line_color

    def enhance_grid(
        self,
        image: Image.Image,
        h_lines: np.ndarray,
        v_lines: np.ndarray,
        consensus_spacing_h: Optional[float] = None,
        consensus_spacing_v: Optional[float] = None,
        draw_border: bool = True,
        draw_grid: bool = True
    ) -> Tuple[Image.Image, GridEnhancementInfo]:
        """
        Enhance grid lines in the image.

        Args:
            image: Input PIL Image
            h_lines: Horizontal line positions (y-coordinates)
            v_lines: Vertical line positions (x-coordinates)
            consensus_spacing_h: Consensus horizontal spacing (if None, calculated from h_lines)
            consensus_spacing_v: Consensus vertical spacing (if None, calculated from v_lines)
            draw_border: Whether to draw border around detected board area
            draw_grid: Whether to draw grid lines at regular intervals

        Returns:
            Tuple of (enhanced_image, enhancement_info)
        """
        with TrackedOperation("grid-enhancer", "Enhancing grid lines") as tracker:
            import time
            start_time = time.time()

            # Convert PIL to OpenCV format
            img_array = np.array(image)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            # Calculate consensus spacing if not provided
            if consensus_spacing_h is None and len(h_lines) >= 2:
                consensus_spacing_h = self._calculate_consensus_spacing(h_lines)
            if consensus_spacing_v is None and len(v_lines) >= 2:
                consensus_spacing_v = self._calculate_consensus_spacing(v_lines)

            tracker.update(f"Spacing: {consensus_spacing_h:.1f}H x {consensus_spacing_v:.1f}V px")

            self.logger.info(
                f"Consensus spacing - H: {consensus_spacing_h:.1f}px, V: {consensus_spacing_v:.1f}px"
            )

            # Draw border
            border_drawn = False
            if draw_border and len(h_lines) >= 2 and len(v_lines) >= 2:
                self._draw_border(img_bgr, h_lines, v_lines)
                border_drawn = True
                tracker.update("Drawing grid lines...")

            # Draw grid lines
            h_lines_drawn = 0
            v_lines_drawn = 0
            if draw_grid:
                if consensus_spacing_h is not None and len(h_lines) >= 2:
                    h_lines_drawn = self._draw_horizontal_grid(
                        img_bgr, h_lines, consensus_spacing_h
                    )
                if consensus_spacing_v is not None and len(v_lines) >= 2:
                    v_lines_drawn = self._draw_vertical_grid(
                        img_bgr, v_lines, consensus_spacing_v
                    )

            # Convert back to PIL
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            enhanced_image = Image.fromarray(img_rgb)

            # Create enhancement info
            enhancement_time = (time.time() - start_time) * 1000  # Convert to ms
            info = GridEnhancementInfo(
                border_drawn=border_drawn,
                horizontal_lines_drawn=h_lines_drawn,
                vertical_lines_drawn=v_lines_drawn,
                consensus_spacing_h=consensus_spacing_h or 0.0,
                consensus_spacing_v=consensus_spacing_v or 0.0,
                enhancement_time_ms=enhancement_time
            )

            self.logger.info(
                f"Grid enhancement complete: {h_lines_drawn} horizontal, {v_lines_drawn} vertical lines "
                f"({enhancement_time:.1f}ms)"
            )

            tracker.complete(f"Grid enhanced: {h_lines_drawn}H + {v_lines_drawn}V lines ({enhancement_time:.1f}ms)")

            return enhanced_image, info

    def _calculate_consensus_spacing(
        self,
        lines: np.ndarray,
        consensus_threshold: float = 0.85
    ) -> float:
        """
        Calculate the consensus spacing from detected lines.

        Finds the most common spacing where 85%+ of lines agree on this spacing.
        Uses a histogram-based approach to find the dominant spacing.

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
            # Weak consensus - try to find the most common spacing using binning
            self.logger.debug(
                f"Weak consensus ({consensus_ratio:.1%}), using histogram approach"
            )
            return self._find_dominant_spacing_histogram(gaps, consensus_threshold)

    def _find_dominant_spacing_histogram(
        self,
        gaps: np.ndarray,
        consensus_threshold: float
    ) -> float:
        """
        Find dominant spacing using histogram binning.

        Args:
            gaps: Array of gap sizes between consecutive lines
            consensus_threshold: Minimum fraction of gaps that should cluster

        Returns:
            Dominant spacing in pixels
        """
        if len(gaps) == 0:
            return 0.0

        # Create histogram with bins representing 10% ranges
        min_gap = np.min(gaps)
        max_gap = np.max(gaps)
        bin_width = (max_gap - min_gap) / 10

        if bin_width < 1:
            # All gaps very similar, use median
            return float(np.median(gaps))

        # Create bins
        bins = np.arange(min_gap, max_gap + bin_width, bin_width)
        hist, bin_edges = np.histogram(gaps, bins=bins)

        # Find bin with most gaps
        max_bin_idx = np.argmax(hist)
        max_bin_count = hist[max_bin_idx]

        # Check if this bin represents consensus
        if max_bin_count / len(gaps) >= consensus_threshold:
            # Get gaps in this bin
            bin_start = bin_edges[max_bin_idx]
            bin_end = bin_edges[max_bin_idx + 1]
            bin_gaps = gaps[(gaps >= bin_start) & (gaps < bin_end)]
            return float(np.mean(bin_gaps))
        else:
            # No strong consensus, use median as fallback
            return float(np.median(gaps))

    def _draw_border(
        self,
        image: np.ndarray,
        h_lines: np.ndarray,
        v_lines: np.ndarray
    ) -> None:
        """
        Draw border around the detected board area.

        Args:
            image: Image array (modified in-place)
            h_lines: Horizontal line positions
            v_lines: Vertical line positions
        """
        # Get border coordinates
        top = int(h_lines[0])
        bottom = int(h_lines[-1])
        left = int(v_lines[0])
        right = int(v_lines[-1])

        # Draw border rectangle
        half_thick = self.line_thickness // 2

        # Top border
        cv2.rectangle(
            image,
            (left - half_thick, top - half_thick),
            (right + half_thick, top + half_thick),
            self.line_color,
            -1  # Filled rectangle
        )

        # Bottom border
        cv2.rectangle(
            image,
            (left - half_thick, bottom - half_thick),
            (right + half_thick, bottom + half_thick),
            self.line_color,
            -1
        )

        # Left border
        cv2.rectangle(
            image,
            (left - half_thick, top - half_thick),
            (left + half_thick, bottom + half_thick),
            self.line_color,
            -1
        )

        # Right border
        cv2.rectangle(
            image,
            (right - half_thick, top - half_thick),
            (right + half_thick, bottom + half_thick),
            self.line_color,
            -1
        )

        self.logger.debug(f"Border drawn: ({left}, {top}) to ({right}, {bottom})")

    def _draw_horizontal_grid(
        self,
        image: np.ndarray,
        h_lines: np.ndarray,
        spacing: float
    ) -> int:
        """
        Draw horizontal grid lines at regular intervals.

        Args:
            image: Image array (modified in-place)
            h_lines: Detected horizontal line positions
            spacing: Regular spacing between lines

        Returns:
            Number of lines drawn
        """
        height, width = image.shape[:2]

        # Determine grid boundaries
        start_y = int(h_lines[0])
        end_y = int(h_lines[-1])

        # Generate regular grid positions
        grid_positions = []
        current_y = start_y
        while current_y <= end_y:
            grid_positions.append(current_y)
            current_y += spacing

        # Draw lines
        half_thick = self.line_thickness // 2
        lines_drawn = 0

        for y in grid_positions:
            y_int = int(y)
            if 0 <= y_int < height:
                cv2.rectangle(
                    image,
                    (0, y_int - half_thick),
                    (width - 1, y_int + half_thick),
                    self.line_color,
                    -1
                )
                lines_drawn += 1

        return lines_drawn

    def _draw_vertical_grid(
        self,
        image: np.ndarray,
        v_lines: np.ndarray,
        spacing: float
    ) -> int:
        """
        Draw vertical grid lines at regular intervals.

        Args:
            image: Image array (modified in-place)
            v_lines: Detected vertical line positions
            spacing: Regular spacing between lines

        Returns:
            Number of lines drawn
        """
        height, width = image.shape[:2]

        # Determine grid boundaries
        start_x = int(v_lines[0])
        end_x = int(v_lines[-1])

        # Generate regular grid positions
        grid_positions = []
        current_x = start_x
        while current_x <= end_x:
            grid_positions.append(current_x)
            current_x += spacing

        # Draw lines
        half_thick = self.line_thickness // 2
        lines_drawn = 0

        for x in grid_positions:
            x_int = int(x)
            if 0 <= x_int < width:
                cv2.rectangle(
                    image,
                    (x_int - half_thick, 0),
                    (x_int + half_thick, height - 1),
                    self.line_color,
                    -1
                )
                lines_drawn += 1

        return lines_drawn

    def save_debug_image(
        self,
        image: Image.Image,
        filepath: str,
        h_lines: Optional[np.ndarray] = None,
        v_lines: Optional[np.ndarray] = None,
        draw_detected_lines: bool = True
    ) -> None:
        """
        Save debug image with detected lines and enhancements visualized.

        Args:
            image: Image to save
            filepath: Output file path
            h_lines: Horizontal line positions (for visualization)
            v_lines: Vertical line positions (for visualization)
            draw_detected_lines: Whether to draw detected lines in a different color
        """
        # Convert to OpenCV format
        img_array = np.array(image)
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        # Draw detected lines in a contrasting color (red) if requested
        if draw_detected_lines:
            if h_lines is not None:
                for y in h_lines:
                    cv2.line(
                        img_bgr,
                        (0, int(y)),
                        (img_bgr.shape[1] - 1, int(y)),
                        (0, 0, 255),  # Red
                        2
                    )

            if v_lines is not None:
                for x in v_lines:
                    cv2.line(
                        img_bgr,
                        (int(x), 0),
                        (int(x), img_bgr.shape[0] - 1),
                        (0, 0, 255),  # Red
                        2
                    )

        # Save image
        cv2.imwrite(filepath, img_bgr)
        self.logger.info(f"Debug image saved: {filepath}")
