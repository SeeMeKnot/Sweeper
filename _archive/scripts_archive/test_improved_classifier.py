"""
Test script to verify improved tile classification with actual screenshots.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import cv2
import numpy as np
from vision.tile_classifier import TileClassifier, TileState
from vision.board_detector import BoardDetector
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def test_screenshot(screenshot_path, classifier, detector):
    """Test classification on a single screenshot."""
    print(f"\n{'='*60}")
    print(f"Testing: {screenshot_path.name}")
    print('='*60)

    # Load image
    pil_image = Image.open(screenshot_path)
    cv_image = cv2.imread(str(screenshot_path))

    # Detect grid
    grid_info = detector.detect_grid(pil_image)

    if grid_info is None:
        print("ERROR: Failed to detect grid")
        return None

    print(f"Grid: {grid_info.rows}x{grid_info.cols}, tile size: {grid_info.tile_size}")

    # Sample and classify tiles
    results = {
        'covered': 0,
        'empty': 0,
        'flagged': 0,
        'mine': 0,
        'numbers': {i: 0 for i in range(1, 9)},
        'unknown': 0,
        'total': 0
    }

    # Test first 20 tiles for detailed output
    samples_shown = 0
    max_samples = 20

    for row in range(grid_info.rows):
        for col in range(grid_info.cols):
            x, y = grid_info.tile_positions[row, col]
            w, h = grid_info.tile_size

            # Extract tile
            x1 = max(0, x - w // 2)
            y1 = max(0, y - h // 2)
            x2 = min(cv_image.shape[1], x + w // 2)
            y2 = min(cv_image.shape[0], y + h // 2)

            tile = cv_image[y1:y2, x1:x2]

            if tile.size == 0:
                continue

            # Classify
            tile_info = classifier.classify_tile(tile)
            results['total'] += 1

            # Count by type
            if tile_info.state == TileState.COVERED:
                results['covered'] += 1
            elif tile_info.state == TileState.UNCOVERED:
                if tile_info.value == 0:
                    results['empty'] += 1
                elif 1 <= tile_info.value <= 8:
                    results['numbers'][tile_info.value] += 1
                else:
                    results['unknown'] += 1
            elif tile_info.state == TileState.FLAGGED:
                results['flagged'] += 1
            elif tile_info.state == TileState.MINE:
                results['mine'] += 1
            else:
                results['unknown'] += 1

            # Show first few samples
            if samples_shown < max_samples:
                mean_bgr = cv2.mean(tile)[:3]
                mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))
                gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
                variance = np.var(gray)

                state_str = tile_info.state.value
                if tile_info.state == TileState.UNCOVERED and tile_info.value >= 0:
                    state_str = f"number_{tile_info.value}"

                print(f"  [{row:2d},{col:2d}] {state_str:12s} RGB{mean_rgb} "
                      f"var={variance:6.1f} conf={tile_info.confidence:.2f} ({tile_info.method})")
                samples_shown += 1

    # Print summary
    print(f"\n{'-'*60}")
    print("CLASSIFICATION SUMMARY:")
    print(f"  Total tiles: {results['total']}")
    print(f"  Covered: {results['covered']}")
    print(f"  Empty: {results['empty']}")
    print(f"  Flagged: {results['flagged']}")
    print(f"  Mines: {results['mine']}")
    print(f"  Numbers: {sum(results['numbers'].values())}")
    for num, count in results['numbers'].items():
        if count > 0:
            print(f"    Number {num}: {count}")
    print(f"  Unknown: {results['unknown']}")

    # Calculate accuracy estimate
    classified = results['total'] - results['unknown']
    if results['total'] > 0:
        accuracy = (classified / results['total']) * 100
        print(f"\nClassification rate: {accuracy:.1f}% ({classified}/{results['total']})")

    return results


def main():
    """Run tests on all screenshots."""
    print("Testing Improved Tile Classifier")
    print("="*60)

    # Initialize classifier with color calibration
    calibration_dir = Path(__file__).parent.parent / "calibration"
    classifier = TileClassifier(
        use_ocr=True,
        ocr_confidence_threshold=0.5,
        prefer_ocr=False,
        use_color_calibration=True,
        calibration_dir=str(calibration_dir)
    )

    # Initialize detector
    detector = BoardDetector()

    # Get screenshots
    screenshot_dir = Path(__file__).parent.parent / "screenshots"
    screenshots = sorted(screenshot_dir.glob("board_capture_*.png"))

    print(f"Found {len(screenshots)} screenshots\n")

    # Test each screenshot
    all_results = []
    for screenshot_path in screenshots:
        results = test_screenshot(screenshot_path, classifier, detector)
        if results:
            all_results.append(results)

    # Overall summary
    if all_results:
        print(f"\n{'='*60}")
        print("OVERALL SUMMARY")
        print('='*60)

        total_tiles = sum(r['total'] for r in all_results)
        total_covered = sum(r['covered'] for r in all_results)
        total_empty = sum(r['empty'] for r in all_results)
        total_flagged = sum(r['flagged'] for r in all_results)
        total_mines = sum(r['mine'] for r in all_results)
        total_numbers = sum(sum(r['numbers'].values()) for r in all_results)
        total_unknown = sum(r['unknown'] for r in all_results)

        print(f"Total tiles analyzed: {total_tiles}")
        print(f"  Covered: {total_covered} ({total_covered/total_tiles*100:.1f}%)")
        print(f"  Empty: {total_empty} ({total_empty/total_tiles*100:.1f}%)")
        print(f"  Numbers: {total_numbers} ({total_numbers/total_tiles*100:.1f}%)")
        print(f"  Mines: {total_mines} ({total_mines/total_tiles*100:.1f}%)")
        print(f"  Flagged: {total_flagged} ({total_flagged/total_tiles*100:.1f}%)")
        print(f"  Unknown: {total_unknown} ({total_unknown/total_tiles*100:.1f}%)")

        classified = total_tiles - total_unknown
        overall_accuracy = (classified / total_tiles) * 100
        print(f"\nOverall classification rate: {overall_accuracy:.1f}%")

        # Color calibration info
        if classifier._color_calibrator and classifier._color_calibrator.current_calibration:
            cal = classifier._color_calibrator.current_calibration
            print(f"\nUsing color calibration: {cal.version_name}")
            print(f"Profiles available: {', '.join(cal.profiles.keys())}")


if __name__ == "__main__":
    main()
