"""
Test script for grid enhancement functionality.

Tests the GridPreprocessor on an existing screenshot to verify
that grid lines are properly enhanced.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from vision.board_detector import BoardDetector
from vision.grid_preprocessor import GridPreprocessor
from utils.logger import setup_logger


def test_grid_enhancement():
    """Test grid enhancement on existing screenshot."""
    logger = setup_logger()
    logger.info("=" * 80)
    logger.info("GRID ENHANCEMENT TEST")
    logger.info("=" * 80)

    # Path to existing screenshot
    screenshot_path = Path(__file__).parent.parent / "screenshots" / "board_capture_20251013_213745.png"

    if not screenshot_path.exists():
        logger.error(f"Screenshot not found: {screenshot_path}")
        # List available screenshots
        screenshot_dir = screenshot_path.parent
        if screenshot_dir.exists():
            available = list(screenshot_dir.glob("*.png"))
            if available:
                logger.info("Available screenshots:")
                for f in available:
                    logger.info(f"  - {f.name}")
                # Use the first available screenshot
                screenshot_path = available[0]
                logger.info(f"Using: {screenshot_path.name}")
            else:
                logger.error("No screenshots found")
                return
        else:
            logger.error(f"Screenshot directory does not exist: {screenshot_dir}")
            return

    logger.info(f"Loading screenshot: {screenshot_path}")

    # Load image
    image = Image.open(screenshot_path)
    logger.info(f"Image size: {image.size}")

    # Initialize components
    detector = BoardDetector()
    preprocessor = GridPreprocessor(line_thickness=10, line_color=(0, 0, 0))

    # Detect grid
    logger.info("\n" + "-" * 80)
    logger.info("STEP 1: Detecting grid...")
    logger.info("-" * 80)
    grid_info = detector.detect_grid(image)

    if grid_info is None:
        logger.error("Grid detection failed!")
        return

    logger.info(f"Grid detected successfully:")
    logger.info(f"  - Dimensions: {grid_info.rows}x{grid_info.cols}")
    logger.info(f"  - Tile size: {grid_info.tile_size}")
    logger.info(f"  - Horizontal lines: {len(grid_info.h_lines)}")
    logger.info(f"  - Vertical lines: {len(grid_info.v_lines)}")
    logger.info(f"  - Consensus spacing H: {grid_info.consensus_spacing_h:.1f}px")
    logger.info(f"  - Consensus spacing V: {grid_info.consensus_spacing_v:.1f}px")

    # Display spacing analysis
    logger.info("\n" + "-" * 80)
    logger.info("SPACING ANALYSIS:")
    logger.info("-" * 80)

    # Analyze horizontal spacing
    h_gaps = np.diff(grid_info.h_lines)
    logger.info(f"Horizontal gaps: min={h_gaps.min():.1f}, max={h_gaps.max():.1f}, "
                f"mean={h_gaps.mean():.1f}, median={np.median(h_gaps):.1f}")
    h_std = np.std(h_gaps)
    logger.info(f"Horizontal gap std dev: {h_std:.1f} ({h_std / grid_info.consensus_spacing_h * 100:.1f}% of consensus)")

    # Analyze vertical spacing
    v_gaps = np.diff(grid_info.v_lines)
    logger.info(f"Vertical gaps: min={v_gaps.min():.1f}, max={v_gaps.max():.1f}, "
                f"mean={v_gaps.mean():.1f}, median={np.median(v_gaps):.1f}")
    v_std = np.std(v_gaps)
    logger.info(f"Vertical gap std dev: {v_std:.1f} ({v_std / grid_info.consensus_spacing_v * 100:.1f}% of consensus)")

    # Enhance grid
    logger.info("\n" + "-" * 80)
    logger.info("STEP 2: Enhancing grid...")
    logger.info("-" * 80)

    enhanced_image, enhancement_info = preprocessor.enhance_grid(
        image,
        grid_info.h_lines,
        grid_info.v_lines,
        grid_info.consensus_spacing_h,
        grid_info.consensus_spacing_v,
        draw_border=True,
        draw_grid=True
    )

    logger.info(f"Grid enhancement complete:")
    logger.info(f"  - Border drawn: {enhancement_info.border_drawn}")
    logger.info(f"  - Horizontal lines drawn: {enhancement_info.horizontal_lines_drawn}")
    logger.info(f"  - Vertical lines drawn: {enhancement_info.vertical_lines_drawn}")
    logger.info(f"  - Enhancement time: {enhancement_info.enhancement_time_ms:.2f}ms")

    # Expected grid size based on consensus spacing
    board_height = grid_info.h_lines[-1] - grid_info.h_lines[0]
    board_width = grid_info.v_lines[-1] - grid_info.v_lines[0]
    expected_rows = int(board_height / grid_info.consensus_spacing_h) + 1
    expected_cols = int(board_width / grid_info.consensus_spacing_v) + 1

    logger.info(f"\n  - Expected grid based on consensus: {expected_rows}x{expected_cols}")
    logger.info(f"  - Detected grid: {grid_info.rows}x{grid_info.cols}")

    if expected_rows != grid_info.rows or expected_cols != grid_info.cols:
        logger.warning("  - Grid size mismatch! Enhancement should help with re-detection.")
    else:
        logger.info("  - Grid size matches expected dimensions.")

    # Save results
    logger.info("\n" + "-" * 80)
    logger.info("STEP 3: Saving results...")
    logger.info("-" * 80)

    output_dir = Path(__file__).parent / "debug_output"
    output_dir.mkdir(exist_ok=True)

    # Save enhanced image
    enhanced_path = output_dir / "test_enhanced_grid.png"
    enhanced_image.save(enhanced_path)
    logger.info(f"Enhanced image saved: {enhanced_path}")

    # Save visualization with detected lines
    debug_path = output_dir / "test_detected_lines.png"
    preprocessor.save_debug_image(
        image,
        str(debug_path),
        grid_info.h_lines,
        grid_info.v_lines,
        draw_detected_lines=True
    )
    logger.info(f"Debug image saved: {debug_path}")

    # Create side-by-side comparison
    logger.info("\n" + "-" * 80)
    logger.info("STEP 4: Creating comparison image...")
    logger.info("-" * 80)

    # Convert images to numpy arrays
    original_array = np.array(image)
    enhanced_array = np.array(enhanced_image)

    # Create side-by-side comparison
    comparison = np.hstack([original_array, enhanced_array])
    comparison_img = Image.fromarray(comparison)

    comparison_path = output_dir / "test_comparison.png"
    comparison_img.save(comparison_path)
    logger.info(f"Comparison image saved: {comparison_path}")

    # Test re-detection on enhanced image
    logger.info("\n" + "-" * 80)
    logger.info("STEP 5: Testing re-detection on enhanced image...")
    logger.info("-" * 80)

    enhanced_grid_info = detector.detect_grid(enhanced_image)

    if enhanced_grid_info is None:
        logger.error("Re-detection failed on enhanced image!")
    else:
        logger.info(f"Re-detection successful:")
        logger.info(f"  - Original: {grid_info.rows}x{grid_info.cols}")
        logger.info(f"  - Enhanced: {enhanced_grid_info.rows}x{enhanced_grid_info.cols}")
        logger.info(f"  - Expected: {expected_rows}x{expected_cols}")

        if enhanced_grid_info.rows == expected_rows and enhanced_grid_info.cols == expected_cols:
            logger.info("  - SUCCESS! Enhanced image produces expected grid size.")
        elif enhanced_grid_info.rows >= grid_info.rows and enhanced_grid_info.cols >= grid_info.cols:
            logger.info("  - IMPROVEMENT! Enhanced image detects more tiles.")
        else:
            logger.warning("  - No improvement in grid detection.")

    logger.info("\n" + "=" * 80)
    logger.info("TEST COMPLETE")
    logger.info("=" * 80)
    logger.info(f"Output directory: {output_dir}")
    logger.info("Files created:")
    logger.info(f"  - {enhanced_path.name}")
    logger.info(f"  - {debug_path.name}")
    logger.info(f"  - {comparison_path.name}")


if __name__ == "__main__":
    test_grid_enhancement()
