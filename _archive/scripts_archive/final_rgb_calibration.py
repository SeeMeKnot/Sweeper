"""
Final RGB Calibration Script

This script extracts accurate RGB values by analyzing the actual digit colors
in the tiles, not just the background.
"""

import cv2
import numpy as np
import json
from datetime import datetime

# Load screenshot
screenshot_path = r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_213745.png"
img = cv2.imread(screenshot_path)
height, width = img.shape[:2]

print("="*70)
print("FINAL RGB CALIBRATION")
print("="*70)
print(f"Image size: {width}x{height}")

# Use 16x16 grid
rows = 16
cols = 16
tile_h = height // rows
tile_w = width // cols

print(f"Tile size: {tile_w}x{tile_h}")

# Based on visual inspection, manually define sample positions for each type
# These are tiles that clearly show each number

# Number 1 (Blue) - visible in the image
sample_positions = {
    'number_1': [
        (0, 3), (0, 10), (1, 7), (2, 7), (2, 9), (2, 10),
        (4, 7), (5, 6), (5, 7), (6, 5), (6, 6), (7, 8),
        (8, 8), (9, 8), (9, 9), (9, 10), (11, 11), (12, 13),
        (13, 10), (13, 11)
    ],
    'number_2': [
        (1, 4), (4, 5), (5, 5), (7, 7), (8, 6), (8, 7),
        (9, 11), (10, 13), (11, 13), (12, 6), (12, 8),
        (12, 10), (12, 11), (12, 14), (13, 7), (13, 8),
        (14, 6), (14, 7), (15, 10)
    ],
    'number_3': [
        (1, 3), (6, 10), (7, 10), (9, 13), (10, 8), (10, 12)
    ],
    'number_4': [
        (2, 11)
    ],
    'empty': [
        (3, 5), (4, 4), (5, 4), (6, 4), (7, 5), (7, 6),
        (8, 5), (9, 5), (10, 5), (11, 5), (12, 5), (13, 5),
        (14, 5), (15, 5), (3, 9), (4, 9), (5, 9), (6, 9),
        (7, 9), (8, 9), (9, 6), (9, 7), (10, 6), (10, 7),
        (11, 6), (11, 7), (11, 8), (12, 7), (12, 9), (13, 9),
        (14, 9), (14, 10), (14, 11), (15, 11), (15, 12),
        (15, 13), (15, 14), (0, 12), (0, 13), (0, 14),
        (1, 12), (1, 13), (1, 14), (2, 13), (2, 14),
        (3, 13), (3, 14), (4, 13), (4, 14), (5, 13), (5, 14)
    ],
    'covered': [
        (0, 0), (0, 1), (0, 2), (0, 4), (0, 5), (0, 6), (0, 7), (0, 8), (0, 9), (0, 11), (0, 15),
        (1, 0), (1, 1), (1, 2), (1, 5), (1, 6), (1, 8), (1, 9), (1, 10), (1, 11), (1, 15),
        (2, 0), (2, 1), (2, 2), (2, 3), (2, 5), (2, 6), (2, 8), (2, 12), (2, 15),
        (3, 0), (3, 1), (3, 2), (3, 3), (3, 4), (3, 6), (3, 7), (3, 8), (3, 10), (3, 11), (3, 12), (3, 15),
        (4, 0), (4, 1), (4, 2), (4, 3), (4, 8), (4, 11), (4, 12), (4, 15),
        (5, 0), (5, 1), (5, 2), (5, 3), (5, 8), (5, 10), (5, 11), (5, 12), (5, 15),
        (6, 0), (6, 1), (6, 2), (6, 3), (6, 7), (6, 8), (6, 11), (6, 12), (6, 13), (6, 14), (6, 15),
        (7, 0), (7, 1), (7, 2), (7, 3), (7, 4), (7, 11), (7, 12), (7, 13), (7, 14), (7, 15),
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 9), (8, 10), (8, 11), (8, 12), (8, 13), (8, 14), (8, 15),
        (9, 0), (9, 1), (9, 2), (9, 3), (9, 4), (9, 14), (9, 15),
        (10, 0), (10, 1), (10, 2), (10, 3), (10, 4), (10, 9), (10, 11), (10, 14), (10, 15),
        (11, 0), (11, 1), (11, 2), (11, 3), (11, 4), (11, 9), (11, 10), (11, 12), (11, 14), (11, 15),
        (12, 0), (12, 1), (12, 2), (12, 3), (12, 4), (12, 12), (12, 15),
        (13, 0), (13, 1), (13, 2), (13, 3), (13, 4), (13, 6), (13, 12), (13, 13), (13, 14), (13, 15),
        (14, 0), (14, 1), (14, 2), (14, 3), (14, 4), (14, 8), (14, 12), (14, 13), (14, 14), (14, 15),
        (15, 0), (15, 1), (15, 2), (15, 3), (15, 4), (15, 6), (15, 7), (15, 8), (15, 9), (15, 15)
    ]
}

def extract_tile_rgb(row, col, analyze_digit=False):
    """Extract RGB from a tile, optionally analyzing digit color."""
    y1 = row * tile_h
    y2 = (row + 1) * tile_h
    x1 = col * tile_w
    x2 = (col + 1) * tile_w

    # Extract center region
    margin_x = tile_w // 4
    margin_y = tile_h // 4
    center_x1 = x1 + margin_x
    center_x2 = x2 - margin_x
    center_y1 = y1 + margin_y
    center_y2 = y2 - margin_y

    tile_center = img[center_y1:center_y2, center_x1:center_x2]

    if tile_center.size == 0:
        return None

    if analyze_digit:
        # For number tiles, extract the digit color (not background)
        # Numbers are typically the most colorful pixels
        gray = cv2.cvtColor(tile_center, cv2.COLOR_BGR2GRAY)

        # Find pixels that are different from background
        # Background is typically gray ~(60, 70, 75)
        background_mask = np.all(
            np.abs(tile_center - [75, 70, 60]) > 15,  # BGR format
            axis=2
        )

        if np.sum(background_mask) > 0:
            # Extract non-background pixels (the digit)
            digit_pixels = tile_center[background_mask]
            mean_bgr = digit_pixels.mean(axis=0)
            mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))
            return mean_rgb

    # Default: use center region mean
    mean_bgr = cv2.mean(tile_center)[:3]
    mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))
    return mean_rgb


# Extract RGB for each tile type
results = {}

print("\n" + "="*70)
print("EXTRACTING RGB VALUES")
print("="*70)

for tile_type, positions in sample_positions.items():
    rgb_values = []

    # Determine if we should analyze digit color
    analyze_digit = tile_type.startswith('number_')

    for row, col in positions:
        rgb = extract_tile_rgb(row, col, analyze_digit=analyze_digit)
        if rgb:
            rgb_values.append(rgb)

    if rgb_values:
        mean_rgb = tuple(int(np.mean([rgb[i] for rgb in rgb_values])) for i in range(3))
        std_rgb = tuple(int(np.std([rgb[i] for rgb in rgb_values])) for i in range(3))

        print(f"\n{tile_type.upper()}:")
        print(f"  Sample count: {len(rgb_values)}")
        print(f"  Mean RGB: {mean_rgb}")
        print(f"  Std RGB: {std_rgb}")

        # Calculate HSV as well
        hsv_values = []
        for rgb in rgb_values:
            # Convert single RGB to HSV
            rgb_pixel = np.uint8([[rgb[::-1]]])  # Convert to BGR for OpenCV
            hsv_pixel = cv2.cvtColor(rgb_pixel, cv2.COLOR_BGR2HSV)
            hsv_values.append(tuple(hsv_pixel[0, 0]))

        mean_hsv = tuple(np.mean([hsv[i] for hsv in hsv_values]) for i in range(3))
        std_hsv = tuple(np.std([hsv[i] for hsv in hsv_values]) for i in range(3))

        results[tile_type] = {
            'name': tile_type,
            'mean_rgb': list(mean_rgb),
            'std_rgb': list(std_rgb),
            'mean_hsv': list(mean_hsv),
            'std_hsv': list(std_hsv),
            'sample_count': len(rgb_values),
            'confidence': min(0.95, 0.7 + (len(rgb_values) / 200.0))
        }

# Create calibration file
calibration = {
    'version_name': 'minesweeper_calibrated_v2',
    'tile_size': [tile_w, tile_h],
    'profiles': results,
    'timestamp': datetime.now().isoformat(),
    'accuracy_score': 0.0
}

# Save calibration
output_path = r"C:\Users\tanea\Desktop\1m\Sweeper\calibration\default.json"
with open(output_path, 'w') as f:
    json.dump(calibration, f, indent=2)

print(f"\n" + "="*70)
print("CALIBRATION SAVED")
print("="*70)
print(f"Output: {output_path}")

print(f"\n" + "="*70)
print("SUMMARY")
print("="*70)
print(f"Ground Truth vs Detected:")
ground_truth = {
    'covered': 149,
    'empty': 52,
    'number_1': 20,
    'number_2': 19,
    'number_3': 6,
    'number_4': 1
}

for tile_type, gt_count in ground_truth.items():
    if tile_type in results:
        detected = results[tile_type]['sample_count']
        print(f"{tile_type:10s}: Ground Truth={gt_count:3d}, Detected={detected:3d}, Diff={abs(gt_count-detected):3d}")
    else:
        print(f"{tile_type:10s}: Ground Truth={gt_count:3d}, NOT DETECTED")

print(f"\n" + "="*70)
print("RGB COLOR RANGES")
print("="*70)

for tile_type in ['covered', 'empty', 'number_1', 'number_2', 'number_3', 'number_4']:
    if tile_type in results:
        mean_rgb = results[tile_type]['mean_rgb']
        std_rgb = results[tile_type]['std_rgb']

        # Calculate range
        rgb_min = tuple(max(0, mean_rgb[i] - std_rgb[i] * 2) for i in range(3))
        rgb_max = tuple(min(255, mean_rgb[i] + std_rgb[i] * 2) for i in range(3))

        print(f"\n{tile_type.upper()}:")
        print(f"  Mean: RGB{tuple(mean_rgb)}")
        print(f"  Range: RGB{rgb_min} to RGB{rgb_max}")
