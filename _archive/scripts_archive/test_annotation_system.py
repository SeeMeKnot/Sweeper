"""
Test script for the interactive grid annotation system.

This script demonstrates the annotation window with a sample image.
"""

import tkinter as tk
from PIL import Image
import numpy as np
import sys
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def create_test_image():
    """Create a simple test grid image."""
    # Create a 300x300 white image with a grid
    img = Image.new('RGB', (300, 300), color='white')
    import cv2
    img_array = np.array(img)

    # Draw a simple grid
    for i in range(0, 300, 30):
        # Horizontal lines
        cv2.line(img_array, (0, i), (300, i), (200, 200, 200), 1)
        # Vertical lines
        cv2.line(img_array, (i, 0), (i, 300), (200, 200, 200), 1)

    # Add some colored squares to make it more interesting
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    for i in range(4):
        x = (i % 2) * 150 + 45
        y = (i // 2) * 150 + 45
        cv2.rectangle(img_array, (x, y), (x+60, y+60), colors[i], -1)

    return Image.fromarray(img_array)


def test_with_existing_image(image_path: str):
    """Test with an existing image."""
    logger.info(f"Testing with image: {image_path}")

    try:
        image = Image.open(image_path)
        logger.info(f"Loaded image: {image.width}x{image.height}")

        # Create dummy grid lines (detect them from the image)
        from vision.board_detector import BoardDetector

        detector = BoardDetector()
        grid_info = detector.detect_grid(image)

        if grid_info is None:
            logger.error("Could not detect grid in image")
            logger.info("Creating default grid lines...")
            # Create default grid
            h_lines = np.arange(0, image.height, 30)
            v_lines = np.arange(0, image.width, 30)
        else:
            logger.info(f"Detected grid: {grid_info.rows}x{grid_info.cols}")
            h_lines = grid_info.h_lines
            v_lines = grid_info.v_lines

        # Create annotation window
        root = tk.Tk()
        root.withdraw()  # Hide main window

        from gui.annotation_window import AnnotationWindow

        annotation_window = AnnotationWindow(
            root,
            image,
            h_lines,
            v_lines,
            screenshot_path=image_path
        )

        # Wait for result
        result = annotation_window.wait_for_result()

        if result is None:
            logger.info("Annotation cancelled")
        else:
            logger.info("Annotation completed!")
            logger.info(f"Horizontal lines: {len(result['h_lines'])}")
            logger.info(f"Vertical lines: {len(result['v_lines'])}")
            logger.info(f"Line thickness: {result['line_thickness']}")
            logger.info(f"Grid size: {len(result['h_lines'])-1}x{len(result['v_lines'])-1}")

        root.destroy()

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)


def test_with_generated_image():
    """Test with a generated test image."""
    logger.info("Testing with generated test image...")

    # Create test image
    image = create_test_image()
    logger.info(f"Created test image: {image.width}x{image.height}")

    # Create simple grid lines
    h_lines = np.array([0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300])
    v_lines = np.array([0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300])

    # Create annotation window
    root = tk.Tk()
    root.withdraw()  # Hide main window

    from gui.annotation_window import AnnotationWindow

    annotation_window = AnnotationWindow(
        root,
        image,
        h_lines,
        v_lines,
        screenshot_path=None
    )

    # Wait for result
    result = annotation_window.wait_for_result()

    if result is None:
        logger.info("Annotation cancelled")
    else:
        logger.info("Annotation completed!")
        logger.info(f"Horizontal lines: {len(result['h_lines'])}")
        logger.info(f"Vertical lines: {len(result['v_lines'])}")
        logger.info(f"Line thickness: {result['line_thickness']}")
        logger.info(f"Grid size: {len(result['h_lines'])-1}x{len(result['v_lines'])-1}")

    root.destroy()


def main():
    """Main test function."""
    logger.info("=" * 60)
    logger.info("Grid Annotation System Test")
    logger.info("=" * 60)

    # Check for command line argument (image path)
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        if Path(image_path).exists():
            test_with_existing_image(image_path)
        else:
            logger.error(f"Image not found: {image_path}")
            logger.info("Using generated test image instead...")
            test_with_generated_image()
    else:
        # Look for any existing screenshots
        screenshot_dir = Path(__file__).parent / "screenshots"
        if screenshot_dir.exists():
            png_files = list(screenshot_dir.glob("*.png"))
            if png_files:
                logger.info(f"Found {len(png_files)} screenshot(s)")
                logger.info(f"Using: {png_files[0]}")
                test_with_existing_image(str(png_files[0]))
                return

        # Check debug_ocr_examples directory
        debug_dir = Path(__file__).parent / "debug_ocr_examples"
        if debug_dir.exists():
            png_files = list(debug_dir.glob("*.png"))
            if png_files:
                logger.info(f"Found {len(png_files)} example image(s)")
                logger.info(f"Using: {png_files[0]}")
                test_with_existing_image(str(png_files[0]))
                return

        # No existing images, use generated test
        logger.info("No existing images found. Using generated test image.")
        test_with_generated_image()


if __name__ == "__main__":
    main()
