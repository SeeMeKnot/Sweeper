"""
Final test report for board detection fix.

Validates that the board detector correctly identifies grid dimensions
and generates a detailed report.
"""

from PIL import Image
from pathlib import Path
from vision.board_detector import BoardDetector
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_all_screenshots():
    """Test all available screenshots and generate report."""
    screenshots_dir = Path(__file__).parent.parent / "screenshots"
    screenshots = sorted([
        f for f in screenshots_dir.glob("board_capture_*.png")
        if "annotated" not in f.name
    ])

    detector = BoardDetector()

    print("\n" + "="*80)
    print("MINESWEEPER BOARD DETECTION - FINAL TEST REPORT")
    print("="*80)

    results = []
    all_passed = True

    for screenshot in screenshots:
        print(f"\n{screenshot.name}")
        print("-" * 80)

        try:
            # Load image
            image = Image.open(screenshot)
            img_w, img_h = image.size
            print(f"Image size: {img_w}x{img_h} pixels")

            # Detect grid
            grid_info = detector.detect_grid(image)

            if grid_info is None:
                print("RESULT: DETECTION FAILED")
                all_passed = False
                results.append((screenshot.name, None, False))
                continue

            print(f"Detected grid: {grid_info.rows}x{grid_info.cols}")
            print(f"Tile size: {grid_info.tile_size[0]}x{grid_info.tile_size[1]} pixels")

            # Validate grid
            is_valid = detector.validate_grid(grid_info)

            # Check if it's a standard Minesweeper size
            standard_sizes = [(9, 9), (16, 16), (30, 16)]
            is_standard = (grid_info.rows, grid_info.cols) in standard_sizes

            if is_valid and is_standard:
                print(f"RESULT: PASSED - Valid {grid_info.rows}x{grid_info.cols} Minesweeper grid")
                results.append((screenshot.name, grid_info, True))
            elif is_valid:
                print(f"RESULT: PASSED - Valid {grid_info.rows}x{grid_info.cols} custom grid")
                results.append((screenshot.name, grid_info, True))
            else:
                print(f"RESULT: FAILED - Grid validation failed")
                all_passed = False
                results.append((screenshot.name, grid_info, False))

        except Exception as e:
            print(f"RESULT: ERROR - {e}")
            all_passed = False
            results.append((screenshot.name, None, False))

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    passed = sum(1 for _, _, p in results if p)
    total = len(results)

    print(f"Tests passed: {passed}/{total}")

    for name, grid_info, passed_test in results:
        status = "PASS" if passed_test else "FAIL"
        if grid_info:
            print(f"  [{status}] {name}: {grid_info.rows}x{grid_info.cols}")
        else:
            print(f"  [{status}] {name}: Detection failed")

    print("\n" + "="*80)
    if all_passed:
        print("ALL TESTS PASSED - Board detection is working correctly!")
    else:
        print("SOME TESTS FAILED - Please review the results above")
    print("="*80 + "\n")

    return all_passed

if __name__ == "__main__":
    success = test_all_screenshots()
    exit(0 if success else 1)
