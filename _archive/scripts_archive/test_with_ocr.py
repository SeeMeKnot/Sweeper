"""
Test script to verify number recognition with OCR enabled.
"""

import cv2
import numpy as np
from vision.tile_classifier import TileClassifier
from vision.board_detector import BoardDetector

# Load the board
img_path = r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\board_capture_20251013_200937\00_original.png"
img = cv2.imread(img_path)

print("Testing number recognition WITH OCR enabled...")
print("="*80)

# Initialize classifier WITH OCR
classifier = TileClassifier(use_ocr=True, use_color_calibration=False, prefer_ocr=False)

# Detect board
detector = BoardDetector()
grid_result = detector.detect_grid(img)

print(f"Detected {grid_result.rows}x{grid_result.cols} grid")
print()

# Count each number type
counts = {
    'covered': 0,
    'empty': 0,
    'mine': 0,
    'flag': 0,
    1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0,
    'unknown': 0
}

# Classify all tiles
for row_idx in range(grid_result.rows):
    for col_idx in range(grid_result.cols):
        x1 = int(grid_result.v_lines[col_idx])
        x2 = int(grid_result.v_lines[col_idx + 1])
        y1 = int(grid_result.h_lines[row_idx])
        y2 = int(grid_result.h_lines[row_idx + 1])

        tile = img[y1:y2, x1:x2]

        if tile.size == 0:
            continue

        # Classify
        result = classifier.classify_tile(tile)

        # Count
        if result.state.value == 'covered':
            counts['covered'] += 1
        elif result.state.value == 'mine':
            counts['mine'] += 1
        elif result.state.value == 'flagged':
            counts['flag'] += 1
        elif result.state.value == 'uncovered':
            if result.value == 0:
                counts['empty'] += 1
            elif 1 <= result.value <= 8:
                counts[result.value] += 1
            else:
                counts['unknown'] += 1

print("CLASSIFICATION RESULTS (WITH OCR):")
print("="*80)
print(f"Covered tiles: {counts['covered']}")
print(f"Empty tiles:   {counts['empty']}")
print(f"Mines:         {counts['mine']}")
print(f"Flags:         {counts['flag']}")
print()
print("Numbers:")
for num in range(1, 9):
    if counts[num] > 0:
        print(f"  Number {num}: {counts[num]}")
print()
print(f"Unknown:       {counts['unknown']}")
print()
print("="*80)
print("EXPECTED:")
print("="*80)
print("Number 1: Many (blue/cyan)")
print("Number 2: Many (green)")
print("Number 3: Several (red/pink)")
print()

if counts[1] > 10 and counts[2] > 10 and counts[3] > 3:
    print("SUCCESS: All three numbers detected!")
else:
    print("FAILURE: Not all numbers detected")
    print(f"  Got: 1={counts[1]}, 2={counts[2]}, 3={counts[3]}")
