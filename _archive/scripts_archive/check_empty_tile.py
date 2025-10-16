"""
Check if number 3 tiles are being caught by the empty tile check.
"""

import cv2
import numpy as np
from vision.tile_classifier import TileClassifier
from vision.board_detector import BoardDetector

# Load the board
img_path = r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\board_capture_20251013_200937\00_original.png"
img = cv2.imread(img_path)

# Initialize classifier
classifier = TileClassifier(use_ocr=False, use_color_calibration=False)

# Detect board
detector = BoardDetector()
grid_result = detector.detect_grid(img)

# Sample a tile that should be number 3
row_idx, col_idx = 9, 2

x1 = int(grid_result.v_lines[col_idx])
x2 = int(grid_result.v_lines[col_idx + 1])
y1 = int(grid_result.h_lines[row_idx])
y2 = int(grid_result.h_lines[row_idx + 1])

tile = img[y1:y2, x1:x2]

print("Testing tile at (9, 2) - should be Number 3")
print("="*80)

# Check if it's being caught by _is_empty_tile
is_empty = classifier._is_empty_tile(tile)
print(f"Is caught by empty tile check: {is_empty}")

# Try number recognition
number = classifier.recognize_number(tile)
print(f"Number recognition result: {number}")

# Try _recognize_by_color directly
number_by_color = classifier._recognize_by_color(tile)
print(f"_recognize_by_color result: {number_by_color}")

# Full classification
result = classifier.classify_tile(tile)
print(f"\nFull classification:")
print(f"  State: {result.state.value}")
print(f"  Value: {result.value}")
print(f"  Confidence: {result.confidence:.2f}")
print(f"  Method: {result.method}")
