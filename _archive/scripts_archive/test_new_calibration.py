"""
Test the updated color calibration on the latest screenshot.
"""
import sys
from pathlib import Path
import cv2
import numpy as np

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from vision.board_detector import BoardDetector
from vision.tile_classifier import TileClassifier
from utils.logger import setup_logger

def main():
    logger = setup_logger()

    # Load the latest screenshot
    screenshot_path = Path("../screenshots/board_capture_20251013_213745.png")

    if not screenshot_path.exists():
        logger.error(f"Screenshot not found: {screenshot_path}")
        return

    logger.info(f"Loading screenshot: {screenshot_path}")
    image = cv2.imread(str(screenshot_path))

    if image is None:
        logger.error("Failed to load image")
        return

    logger.info(f"Image size: {image.shape}")

    # Detect board
    logger.info("Detecting board grid...")
    detector = BoardDetector()
    grid_info = detector.detect_grid(image)

    if not grid_info:
        logger.error("Failed to detect grid")
        return

    logger.info(f"Grid detected: {grid_info.rows}x{grid_info.cols}, tile size: {grid_info.tile_size}")

    # Initialize classifier with color calibration
    logger.info("Initializing tile classifier with color calibration...")
    classifier = TileClassifier(
        use_ocr=False,  # Test CV-only first
        use_color_calibration=True,
        calibration_dir="../calibration"
    )

    # Classify all tiles
    logger.info("Classifying tiles...")

    tile_counts = {
        'covered': 0,
        'empty': 0,
        'flagged': 0,
        'mine': 0,
        'number_1': 0,
        'number_2': 0,
        'number_3': 0,
        'number_4': 0,
        'number_5': 0,
        'number_6': 0,
        'number_7': 0,
        'number_8': 0,
        'unknown': 0
    }

    total_tiles = grid_info.rows * grid_info.cols

    for row in range(grid_info.rows):
        for col in range(grid_info.cols):
            # Get tile position
            x, y = grid_info.tile_positions[row, col]
            tile_w, tile_h = grid_info.tile_size

            # Extract tile image
            x1 = max(0, x - tile_w // 2)
            y1 = max(0, y - tile_h // 2)
            x2 = min(image.shape[1], x + tile_w // 2)
            y2 = min(image.shape[0], y + tile_h // 2)

            tile_image = image[y1:y2, x1:x2]

            if tile_image.size == 0:
                continue

            # Classify tile
            tile_info = classifier.classify_tile(tile_image)

            # Count by type
            if tile_info.state.value == 'covered':
                tile_counts['covered'] += 1
            elif tile_info.state.value == 'uncovered':
                if tile_info.value == 0:
                    tile_counts['empty'] += 1
                elif 1 <= tile_info.value <= 8:
                    tile_counts[f'number_{tile_info.value}'] += 1
                else:
                    tile_counts['unknown'] += 1
            elif tile_info.state.value == 'flagged':
                tile_counts['flagged'] += 1
            elif tile_info.state.value == 'mine':
                tile_counts['mine'] += 1
            else:
                tile_counts['unknown'] += 1

    # Print results
    print("\n" + "="*60)
    print("CLASSIFICATION RESULTS")
    print("="*60)
    print(f"\nTotal tiles: {total_tiles}")
    print(f"\nDetected counts:")
    print(f"  Covered:    {tile_counts['covered']:3d}")
    print(f"  Empty:      {tile_counts['empty']:3d}")
    print(f"  Number 1:   {tile_counts['number_1']:3d}")
    print(f"  Number 2:   {tile_counts['number_2']:3d}")
    print(f"  Number 3:   {tile_counts['number_3']:3d}")
    print(f"  Number 4:   {tile_counts['number_4']:3d}")
    print(f"  Number 5:   {tile_counts['number_5']:3d}")
    print(f"  Number 6:   {tile_counts['number_6']:3d}")
    print(f"  Number 7:   {tile_counts['number_7']:3d}")
    print(f"  Number 8:   {tile_counts['number_8']:3d}")
    print(f"  Flagged:    {tile_counts['flagged']:3d}")
    print(f"  Mines:      {tile_counts['mine']:3d}")
    print(f"  Unknown:    {tile_counts['unknown']:3d}")

    print(f"\n" + "="*60)
    print("GROUND TRUTH (from user)")
    print("="*60)
    print(f"  Covered:    149")
    print(f"  Empty:       52")
    print(f"  Number 1:    20")
    print(f"  Number 2:    19")
    print(f"  Number 3:     6")
    print(f"  Number 4:     1")
    print(f"  Number 5:     0")
    print(f"  Number 6:     0")
    print(f"  Number 7:     0")
    print(f"  Number 8:     0")
    print(f"  Flagged:      0")
    print(f"  Mines:        0")

    # Calculate accuracy
    print(f"\n" + "="*60)
    print("ACCURACY")
    print("="*60)

    ground_truth = {
        'covered': 149,
        'empty': 52,
        'number_1': 20,
        'number_2': 19,
        'number_3': 6,
        'number_4': 1,
        'number_5': 0,
        'number_6': 0,
        'number_7': 0,
        'number_8': 0,
        'flagged': 0,
        'mine': 0
    }

    for key, expected in ground_truth.items():
        detected = tile_counts[key]
        diff = detected - expected
        accuracy = 100 * (1 - abs(diff) / max(expected, 1)) if expected > 0 else (100 if detected == 0 else 0)
        status = "✓" if abs(diff) <= 2 else "✗"
        print(f"  {key:12s}: {detected:3d} vs {expected:3d} (diff: {diff:+3d}) {status}")

    total_correct = sum(min(tile_counts[k], ground_truth[k]) for k in ground_truth.keys())
    overall_accuracy = 100 * total_correct / total_tiles
    print(f"\nOverall accuracy: {overall_accuracy:.1f}%")
    print("="*60)

if __name__ == "__main__":
    main()
