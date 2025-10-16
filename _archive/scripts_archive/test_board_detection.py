"""
Test script for debugging board detection.

This script loads test screenshots and analyzes the board detection process,
saving debug images at each step.
"""

import cv2
import numpy as np
from PIL import Image
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from vision.board_detector import BoardDetector

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def save_debug_image(img: np.ndarray, filepath: str, lines_h=None, lines_v=None):
    """
    Save debug image with detected lines overlaid.

    Args:
        img: Image array
        filepath: Output filepath
        lines_h: Horizontal line positions
        lines_v: Vertical line positions
    """
    # Make a copy for drawing
    debug_img = img.copy() if len(img.shape) == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    # Draw horizontal lines in red
    if lines_h is not None:
        for y in lines_h:
            cv2.line(debug_img, (0, int(y)), (debug_img.shape[1], int(y)), (0, 0, 255), 2)

    # Draw vertical lines in blue
    if lines_v is not None:
        for x in lines_v:
            cv2.line(debug_img, (int(x), 0), (int(x), debug_img.shape[0]), (255, 0, 0), 2)

    cv2.imwrite(filepath, debug_img)
    logger.info(f"Saved debug image: {filepath}")


def visualize_edge_detection(img_bgr: np.ndarray, output_dir: Path):
    """
    Visualize different edge detection strategies.

    Args:
        img_bgr: Input image in BGR format
        output_dir: Directory to save debug images
    """
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # Strategy 1: Standard Canny
    edges1 = cv2.Canny(gray, 50, 150, apertureSize=3)
    cv2.imwrite(str(output_dir / "01_edges_canny_standard.png"), edges1)

    # Strategy 2: Adaptive threshold + Canny
    adaptive = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 11, 2
    )
    cv2.imwrite(str(output_dir / "02_adaptive_threshold.png"), adaptive)

    edges2 = cv2.Canny(adaptive, 50, 150, apertureSize=3)
    cv2.imwrite(str(output_dir / "03_edges_canny_adaptive.png"), edges2)

    # Combined edges
    edges_combined = cv2.bitwise_or(edges1, edges2)
    cv2.imwrite(str(output_dir / "04_edges_combined.png"), edges_combined)

    return edges_combined


def analyze_hough_lines(edges: np.ndarray, output_dir: Path):
    """
    Test different Hough Line parameters and visualize results.

    Args:
        edges: Edge-detected image
        output_dir: Directory to save debug images
    """
    results = []

    # Parameter set 1: Standard
    lines1 = cv2.HoughLinesP(
        edges, rho=1, theta=np.pi / 180,
        threshold=50, minLineLength=30, maxLineGap=15
    )
    results.append(("Standard (50/30/15)", lines1))

    # Parameter set 2: More sensitive
    lines2 = cv2.HoughLinesP(
        edges, rho=1, theta=np.pi / 180,
        threshold=30, minLineLength=20, maxLineGap=20
    )
    results.append(("Sensitive (30/20/20)", lines2))

    # Parameter set 3: Less sensitive
    lines3 = cv2.HoughLinesP(
        edges, rho=1, theta=np.pi / 180,
        threshold=70, minLineLength=50, maxLineGap=10
    )
    results.append(("Less sensitive (70/50/10)", lines3))

    # Visualize each parameter set
    for idx, (name, lines) in enumerate(results):
        if lines is None:
            logger.warning(f"{name}: No lines detected")
            continue

        logger.info(f"{name}: {len(lines)} lines detected")

        # Draw all lines on a copy of edges
        line_img = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        for line in lines:
            x1, y1, x2, y2 = line[0]
            # Color-code: horizontal=red, vertical=blue, diagonal=green
            if abs(y2 - y1) < 5:
                color = (0, 0, 255)  # Red for horizontal
            elif abs(x2 - x1) < 5:
                color = (255, 0, 0)  # Blue for vertical
            else:
                color = (0, 255, 0)  # Green for diagonal
            cv2.line(line_img, (x1, y1), (x2, y2), color, 1)

        cv2.imwrite(str(output_dir / f"05_hough_lines_{idx+1}.png"), line_img)

    return results


def test_screenshot(screenshot_path: Path, output_dir: Path):
    """
    Test board detection on a single screenshot with detailed debugging.

    Args:
        screenshot_path: Path to screenshot
        output_dir: Directory to save debug images
    """
    logger.info(f"\n{'='*80}")
    logger.info(f"Testing: {screenshot_path.name}")
    logger.info(f"{'='*80}")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load image
    image = Image.open(screenshot_path)
    logger.info(f"Image size: {image.size} (width x height)")

    # Convert to numpy array
    img_array = np.array(image)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

    # Save original
    cv2.imwrite(str(output_dir / "00_original.png"), img_bgr)

    # Visualize edge detection
    logger.info("\n--- Edge Detection ---")
    edges = visualize_edge_detection(img_bgr, output_dir)

    # Analyze Hough line detection
    logger.info("\n--- Hough Line Detection ---")
    hough_results = analyze_hough_lines(edges, output_dir)

    # Run actual board detector
    logger.info("\n--- Board Detection ---")
    detector = BoardDetector()
    grid_info = detector.detect_grid(image)

    if grid_info:
        logger.info(f"DETECTED GRID: {grid_info.rows} x {grid_info.cols}")
        logger.info(f"Tile size: {grid_info.tile_size}")

        # Get the lines that were detected
        h_lines, v_lines = detector.find_grid_lines(img_bgr)
        logger.info(f"Horizontal lines: {len(h_lines)} - {h_lines}")
        logger.info(f"Vertical lines: {len(v_lines)} - {v_lines}")

        # Save final result with grid overlay
        save_debug_image(img_bgr, str(output_dir / "06_final_grid.png"), h_lines, v_lines)

        # Draw tile centers
        tile_img = img_bgr.copy()
        for row in range(grid_info.rows):
            for col in range(grid_info.cols):
                x, y = grid_info.tile_positions[row, col]
                cv2.circle(tile_img, (x, y), 3, (0, 255, 0), -1)
        cv2.imwrite(str(output_dir / "07_tile_centers.png"), tile_img)

        # Validate grid
        is_valid = detector.validate_grid(grid_info)
        logger.info(f"Grid validation: {'PASSED' if is_valid else 'FAILED'}")

    else:
        logger.error("DETECTION FAILED!")

    return grid_info


def main():
    """Run tests on all screenshots."""
    screenshots_dir = Path(__file__).parent.parent / "screenshots"
    debug_dir = Path(__file__).parent / "debug_output"

    # Find all board capture screenshots (not annotated ones)
    screenshots = sorted([
        f for f in screenshots_dir.glob("board_capture_*.png")
        if "annotated" not in f.name
    ])

    logger.info(f"Found {len(screenshots)} screenshots to test")

    results = []
    for screenshot in screenshots:
        output_dir = debug_dir / screenshot.stem
        try:
            grid_info = test_screenshot(screenshot, output_dir)
            results.append((screenshot.name, grid_info))
        except Exception as e:
            logger.error(f"Error testing {screenshot.name}: {e}", exc_info=True)
            results.append((screenshot.name, None))

    # Summary
    logger.info(f"\n{'='*80}")
    logger.info("SUMMARY")
    logger.info(f"{'='*80}")
    for name, grid_info in results:
        if grid_info:
            logger.info(f"{name}: {grid_info.rows}x{grid_info.cols}")
        else:
            logger.info(f"{name}: FAILED")


if __name__ == "__main__":
    main()
