"""
Debug script to understand why number 3 isn't being recognized.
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

print("Analyzing unknown/number-3 tiles...")
print("="*80)

# Sample some tiles that should be number 3 (from visual inspection)
# Looking at the board image, number 3s are at approximately:
known_3_positions = [
    (9, 2),   # Row 9, Col 2
    (11, 3),  # Row 11, Col 3
    (14, 9),  # Row 14, Col 9
]

for row_idx, col_idx in known_3_positions:
    if row_idx >= grid_result.rows or col_idx >= grid_result.cols:
        continue

    x1 = int(grid_result.v_lines[col_idx])
    x2 = int(grid_result.v_lines[col_idx + 1])
    y1 = int(grid_result.h_lines[row_idx])
    y2 = int(grid_result.h_lines[row_idx + 1])

    tile = img[y1:y2, x1:x2]

    if tile.size == 0:
        continue

    # Get detailed analysis
    gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)

    mean_bgr = cv2.mean(tile)[:3]
    mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])
    mean_hsv = cv2.mean(hsv)[:3]
    variance = np.var(gray)
    mean_gray = np.mean(gray)

    # Classify it
    result = classifier.classify_tile(tile)

    print(f"\nTile at ({row_idx}, {col_idx}) - Should be Number 3:")
    print(f"  Classified as: {result.state.value}, value={result.value}, conf={result.confidence:.2f}, method={result.method}")
    print(f"  RGB: [{mean_rgb[0]:.1f}, {mean_rgb[1]:.1f}, {mean_rgb[2]:.1f}]")
    print(f"  HSV: [H:{mean_hsv[0]:.1f}, S:{mean_hsv[1]:.1f}, V:{mean_hsv[2]:.1f}]")
    print(f"  Gray: {mean_gray:.1f}, Variance: {variance:.1f}")

    # Check against number 3's range
    color_ranges = {
        1: ([17, 11, 19], [120, 136, 184]),
        2: ([64, 31, 35], [120, 122, 167]),
        3: ([58, 5, 30], [120, 105, 143]),
    }

    print(f"  Range checks:")
    for num, (lower, upper) in color_ranges.items():
        h_match = lower[0] <= mean_hsv[0] <= upper[0]
        s_match = lower[1] <= mean_hsv[1] <= upper[1]
        v_match = lower[2] <= mean_hsv[2] <= upper[2]
        all_match = h_match and s_match and v_match
        print(f"    Number {num}: H={h_match}, S={s_match}, V={v_match} -> {'MATCH' if all_match else 'no match'}")

    # Show if it matches covered or empty
    covered_rgb = np.array([71, 82, 87])
    empty_rgb = np.array([70, 84, 89])
    rgb_dist_covered = np.linalg.norm(mean_rgb - covered_rgb)
    rgb_dist_empty = np.linalg.norm(mean_rgb - empty_rgb)

    print(f"  RGB distance to covered: {rgb_dist_covered:.1f}")
    print(f"  RGB distance to empty: {rgb_dist_empty:.1f}")

print("\n" + "="*80)
print("DIAGNOSIS:")
print("="*80)
print("If number 3s are being classified as 'uncovered' with value -2,")
print("they're probably matching the empty tile check.")
print("If they're matching number 1 or 2, the HSV ranges overlap.")
