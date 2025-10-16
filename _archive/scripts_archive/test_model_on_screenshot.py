"""
Test the trained Minesweeper classifier on a screenshot.

This script demonstrates how the training data is used to classify tiles.
The system uses RGB color matching from your labeled training data.

Usage:
1. Place a minesweeper screenshot in the Sweeper folder
2. Run: python test_model_on_screenshot.py <screenshot_filename>
"""

import sys
import cv2
import numpy as np
from pathlib import Path
import os

# Change to data directory so imports work correctly
script_dir = Path(__file__).parent
data_dir = script_dir / "data"
os.chdir(str(data_dir))

# Add data directory to path
sys.path.insert(0, str(data_dir))

from vision.tile_classifier import TileClassifier
from utils.training_data_loader import get_training_loader


def load_and_process_screenshot(screenshot_path):
    """Load screenshot and divide into grid cells."""
    img = cv2.imread(str(screenshot_path))
    if img is None:
        print(f"Error: Could not load image from {screenshot_path}")
        return None, None

    print(f"Loaded image: {img.shape[1]}x{img.shape[0]}")

    # Prompt for grid dimensions
    print("\nEnter the grid dimensions:")
    rows = int(input("  Rows: "))
    cols = int(input("  Cols: "))

    height, width = img.shape[:2]
    cell_h = height // rows
    cell_w = width // cols

    print(f"\nGrid: {rows}x{cols}, Cell size: {cell_w}x{cell_h} pixels")

    return img, (rows, cols, cell_w, cell_h)


def test_classifier(screenshot_path):
    """Test the classifier on a screenshot."""
    print("=" * 70)
    print("MINESWEEPER TILE CLASSIFIER TEST")
    print("=" * 70)

    # Load training data
    print("\n[1/4] Loading training data...")
    training_loader = get_training_loader()

    if not training_loader.has_training_data():
        print("❌ No training data found!")
        print("\nTo create training data:")
        print("  1. Run: python data/unified_training_tool.py")
        print("  2. Capture a board and label some tiles")
        print("  3. Save the training data")
        return

    print("✓ Training data loaded")
    print(training_loader.get_training_summary())

    # Initialize classifier
    print("\n[2/4] Initializing tile classifier...")
    classifier = TileClassifier(
        use_ocr=False,  # Disable OCR for faster testing
        use_color_calibration=True
    )
    print("✓ Classifier initialized")

    # Load screenshot
    print(f"\n[3/4] Loading screenshot: {screenshot_path}")
    img, grid_info = load_and_process_screenshot(screenshot_path)
    if img is None:
        return

    rows, cols, cell_w, cell_h = grid_info

    # Classify each tile
    print(f"\n[4/4] Classifying {rows * cols} tiles...")
    print("-" * 70)

    board = []
    detected_counts = {str(i): 0 for i in range(9)}
    detected_counts.update({'covered': 0, 'flag': 0, 'mine': 0, 'unknown': 0})

    for i in range(rows):
        row_str = f"Row {i:2d}: "
        for j in range(cols):
            # Extract tile
            x = j * cell_w
            y = i * cell_h
            tile = img[y:y+cell_h, x:x+cell_w]

            # Classify
            result = classifier.classify_tile(tile)

            # Convert to display character
            if result.state.value == "covered":
                char = "■"
                detected_counts['covered'] += 1
            elif result.state.value == "flagged":
                char = "F"
                detected_counts['flag'] += 1
            elif result.state.value == "mine":
                char = "*"
                detected_counts['mine'] += 1
            elif result.state.value == "uncovered":
                if result.value == 0:
                    char = "."
                    detected_counts['0'] += 1
                elif 1 <= result.value <= 8:
                    char = str(result.value)
                    detected_counts[str(result.value)] += 1
                else:
                    char = "?"
                    detected_counts['unknown'] += 1
            else:
                char = "?"
                detected_counts['unknown'] += 1

            row_str += char + " "

        board.append(row_str)
        print(row_str)

    # Print statistics
    print("-" * 70)
    print("\nDETECTION SUMMARY:")
    print(f"  Covered tiles: {detected_counts['covered']}")
    print(f"  Empty (0):     {detected_counts['0']}")
    for i in range(1, 9):
        count = detected_counts[str(i)]
        if count > 0:
            print(f"  Number {i}:      {count}")
    if detected_counts['flag'] > 0:
        print(f"  Flags:         {detected_counts['flag']}")
    if detected_counts['mine'] > 0:
        print(f"  Mines:         {detected_counts['mine']}")
    if detected_counts['unknown'] > 0:
        print(f"  Unknown:       {detected_counts['unknown']}")

    print("\n" + "=" * 70)
    print("LEGEND:")
    print("  ■ = Covered tile (not clicked)")
    print("  . = Empty (0 mines nearby)")
    print("  1-8 = Number of nearby mines")
    print("  F = Flag")
    print("  * = Mine")
    print("  ? = Could not classify")
    print("=" * 70)

    # Save annotated image
    output_path = Path(screenshot_path).parent / f"classified_{Path(screenshot_path).name}"

    # Draw grid and labels
    annotated = img.copy()
    for i in range(rows):
        for j in range(cols):
            x = j * cell_w
            y = i * cell_h

            # Draw grid
            cv2.rectangle(annotated, (x, y), (x + cell_w, y + cell_h), (0, 255, 0), 1)

    cv2.imwrite(str(output_path), annotated)
    print(f"\nAnnotated image saved to: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_model_on_screenshot.py <screenshot_filename>")
        print("\nExample:")
        print("  1. Save a minesweeper screenshot to the Sweeper folder")
        print("  2. Run: python test_model_on_screenshot.py my_screenshot.png")
        sys.exit(1)

    # Get screenshot path BEFORE changing directory
    screenshot_arg = sys.argv[1]
    screenshot_path = Path(screenshot_arg)

    # If relative path, look in Sweeper directory (parent of data dir)
    if not screenshot_path.is_absolute():
        screenshot_path = script_dir / screenshot_arg

    if not screenshot_path.exists():
        print(f"Error: Screenshot not found: {screenshot_path}")
        sys.exit(1)

    test_classifier(screenshot_path)
