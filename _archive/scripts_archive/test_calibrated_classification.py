"""
Test Calibrated Classification

This script tests the updated tile_classifier with the new calibrated RGB values.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import cv2
import numpy as np
from vision.tile_classifier import TileClassifier
from vision.board_detector import BoardDetector
from PIL import Image

# Load screenshot
screenshot_path = r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_213745.png"
img_pil = Image.open(screenshot_path)
img_cv = cv2.imread(screenshot_path)

print("="*70)
print("TESTING CALIBRATED CLASSIFICATION")
print("="*70)

# Initialize classifier with calibration
classifier = TileClassifier(
    use_color_calibration=True,
    calibration_dir=r"C:\Users\tanea\Desktop\1m\Sweeper\calibration",
    use_ocr=False  # Disable OCR for pure color-based testing
)

# Detect grid
detector = BoardDetector()
grid_info = detector.detect_grid(img_pil)

if grid_info is None:
    print("ERROR: Grid detection failed")
    sys.exit(1)

print(f"Grid: {grid_info.rows}x{grid_info.cols}")
print(f"Tile size: {grid_info.tile_size}")

# Classify all tiles
tile_counts = {
    'covered': 0,
    'empty': 0,
    'number_1': 0,
    'number_2': 0,
    'number_3': 0,
    'number_4': 0,
    'flagged': 0,
    'mine': 0,
    'unknown': 0
}

height, width = img_cv.shape[:2]
tile_h = height // grid_info.rows
tile_w = width // grid_info.cols

for row in range(grid_info.rows):
    for col in range(grid_info.cols):
        y1 = row * tile_h
        y2 = (row + 1) * tile_h
        x1 = col * tile_w
        x2 = (col + 1) * tile_w

        tile_img = img_cv[y1:y2, x1:x2]

        if tile_img.size == 0:
            continue

        # Classify tile
        tile_info = classifier.classify_tile(tile_img)

        # Count by type
        if tile_info.state.value == 'covered':
            tile_counts['covered'] += 1
        elif tile_info.state.value == 'uncovered':
            if tile_info.value == 0:
                tile_counts['empty'] += 1
            elif tile_info.value == 1:
                tile_counts['number_1'] += 1
            elif tile_info.value == 2:
                tile_counts['number_2'] += 1
            elif tile_info.value == 3:
                tile_counts['number_3'] += 1
            elif tile_info.value == 4:
                tile_counts['number_4'] += 1
            elif tile_info.value == -2:
                tile_counts['unknown'] += 1
        elif tile_info.state.value == 'flagged':
            tile_counts['flagged'] += 1
        elif tile_info.state.value == 'mine':
            tile_counts['mine'] += 1

print("\n" + "="*70)
print("CLASSIFICATION RESULTS")
print("="*70)

# Ground truth
ground_truth = {
    'covered': 149,
    'empty': 52,
    'number_1': 20,
    'number_2': 19,
    'number_3': 6,
    'number_4': 1,
    'flagged': 0,
    'mine': 0
}

print(f"\n{'Tile Type':<15} {'Ground Truth':<15} {'Detected':<15} {'Difference':<15} {'Accuracy':<15}")
print("-"*75)

total_diff = 0
total_tiles = sum(ground_truth.values())

for tile_type, gt_count in ground_truth.items():
    detected = tile_counts.get(tile_type, 0)
    diff = abs(gt_count - detected)
    total_diff += diff

    if gt_count > 0:
        accuracy = (1 - diff / gt_count) * 100
    else:
        accuracy = 100 if detected == 0 else 0

    print(f"{tile_type:<15} {gt_count:<15} {detected:<15} {diff:<15} {accuracy:>6.1f}%")

# Calculate overall accuracy
overall_accuracy = (1 - total_diff / (total_tiles * 2)) * 100  # Divide by 2 since each error is counted twice
print("-"*75)
print(f"{'OVERALL':<15} {total_tiles:<15} {sum(tile_counts.values()):<15} {total_diff:<15} {overall_accuracy:>6.1f}%")

print(f"\nUnknown tiles: {tile_counts['unknown']}")

print("\n" + "="*70)
print("ANALYSIS")
print("="*70)

# Identify issues
issues = []
for tile_type, gt_count in ground_truth.items():
    detected = tile_counts.get(tile_type, 0)
    diff = abs(gt_count - detected)

    if diff > 5:
        issues.append(f"{tile_type}: off by {diff} tiles")

if issues:
    print("\nIssues detected:")
    for issue in issues:
        print(f"  - {issue}")
else:
    print("\nNo major issues detected! Classification is accurate.")

print("\n" + "="*70)
print("CONCLUSION")
print("="*70)

if overall_accuracy > 90:
    print("SUCCESS: Classification accuracy is excellent (>90%)")
elif overall_accuracy > 80:
    print("GOOD: Classification accuracy is good (>80%)")
elif overall_accuracy > 70:
    print("FAIR: Classification accuracy needs improvement (>70%)")
else:
    print("POOR: Classification accuracy is poor (<70%)")

print(f"\nOverall accuracy: {overall_accuracy:.1f}%")
