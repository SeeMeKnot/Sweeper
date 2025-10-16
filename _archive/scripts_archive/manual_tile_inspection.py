"""
Manual Tile Inspection Tool

This script allows manual inspection of individual tiles to extract
precise RGB values for each number type.
"""

import cv2
import numpy as np
import json
from pathlib import Path

# Load the screenshot
screenshot_path = r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_213745.png"
img = cv2.imread(screenshot_path)

print("Image loaded:", img.shape)

# Based on visual inspection of the board, manually define positions of each number type
# Format: (row, col) positions for each tile type
# Using approximate 16x18 grid from earlier detection

# Looking at the screenshot:
# Number 1 (blue) - visible at multiple positions
number_1_positions = [
    (0, 3), (0, 10), (1, 7), (2, 7), (2, 9), (2, 10),
    (3, 7), (4, 6), (5, 6), (6, 5), (6, 6), (7, 8),
    (8, 8), (9, 8), (9, 9), (9, 10), (10, 10), (11, 11),
    (12, 13), (12, 14)
]

# Number 2 (green) - visible at multiple positions
number_2_positions = [
    (1, 2), (1, 9), (4, 5), (5, 5), (6, 7), (6, 8),
    (7, 7), (8, 6), (8, 7), (9, 11), (9, 12), (10, 13),
    (11, 13), (12, 6), (12, 8), (12, 10), (12, 11),
    (13, 6), (13, 7)
]

# Number 3 (red) - visible at few positions
number_3_positions = [
    (1, 1), (6, 10), (7, 10), (9, 13), (10, 8), (10, 12)
]

# Number 4 (dark blue/purple) - visible at one position
number_4_positions = [
    (2, 11)
]

# Tile size from grid detection
tile_w = 21  # Approximate
tile_h = 24  # Approximate

# Starting offsets (approximate)
offset_x = 8
offset_y = 8

def extract_tile_rgb(row, col):
    """Extract RGB from a specific tile position."""
    # Calculate pixel position
    x1 = offset_x + col * tile_w
    y1 = offset_y + row * tile_h
    x2 = x1 + tile_w
    y2 = y1 + tile_h

    # Extract center region (avoid borders)
    margin_x = tile_w // 4
    margin_y = tile_h // 4

    center_x1 = x1 + margin_x
    center_x2 = x2 - margin_x
    center_y1 = y1 + margin_y
    center_y2 = y2 - margin_y

    # Extract tile center
    tile_center = img[center_y1:center_y2, center_x1:center_x2]

    if tile_center.size == 0:
        return None

    # Calculate mean RGB (BGR in OpenCV)
    mean_bgr = cv2.mean(tile_center)[:3]
    mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

    return mean_rgb


print("\n" + "="*70)
print("MANUAL RGB EXTRACTION")
print("="*70)

# Extract RGB for each number type
results = {}

print("\nNumber 1 (Blue):")
number_1_rgbs = []
for row, col in number_1_positions:
    rgb = extract_tile_rgb(row, col)
    if rgb:
        number_1_rgbs.append(rgb)
        print(f"  Position ({row:2d}, {col:2d}): RGB{rgb}")

if number_1_rgbs:
    mean_rgb_1 = tuple(int(np.mean([rgb[i] for rgb in number_1_rgbs])) for i in range(3))
    std_rgb_1 = tuple(int(np.std([rgb[i] for rgb in number_1_rgbs])) for i in range(3))
    print(f"  Mean RGB: {mean_rgb_1}")
    print(f"  Std RGB: {std_rgb_1}")
    print(f"  Count: {len(number_1_rgbs)}")
    results['number_1'] = {'mean_rgb': mean_rgb_1, 'std_rgb': std_rgb_1, 'count': len(number_1_rgbs)}

print("\nNumber 2 (Green):")
number_2_rgbs = []
for row, col in number_2_positions:
    rgb = extract_tile_rgb(row, col)
    if rgb:
        number_2_rgbs.append(rgb)
        print(f"  Position ({row:2d}, {col:2d}): RGB{rgb}")

if number_2_rgbs:
    mean_rgb_2 = tuple(int(np.mean([rgb[i] for rgb in number_2_rgbs])) for i in range(3))
    std_rgb_2 = tuple(int(np.std([rgb[i] for rgb in number_2_rgbs])) for i in range(3))
    print(f"  Mean RGB: {mean_rgb_2}")
    print(f"  Std RGB: {std_rgb_2}")
    print(f"  Count: {len(number_2_rgbs)}")
    results['number_2'] = {'mean_rgb': mean_rgb_2, 'std_rgb': std_rgb_2, 'count': len(number_2_rgbs)}

print("\nNumber 3 (Red):")
number_3_rgbs = []
for row, col in number_3_positions:
    rgb = extract_tile_rgb(row, col)
    if rgb:
        number_3_rgbs.append(rgb)
        print(f"  Position ({row:2d}, {col:2d}): RGB{rgb}")

if number_3_rgbs:
    mean_rgb_3 = tuple(int(np.mean([rgb[i] for rgb in number_3_rgbs])) for i in range(3))
    std_rgb_3 = tuple(int(np.std([rgb[i] for rgb in number_3_rgbs])) for i in range(3))
    print(f"  Mean RGB: {mean_rgb_3}")
    print(f"  Std RGB: {std_rgb_3}")
    print(f"  Count: {len(number_3_rgbs)}")
    results['number_3'] = {'mean_rgb': mean_rgb_3, 'std_rgb': std_rgb_3, 'count': len(number_3_rgbs)}

print("\nNumber 4 (Dark Blue/Purple):")
number_4_rgbs = []
for row, col in number_4_positions:
    rgb = extract_tile_rgb(row, col)
    if rgb:
        number_4_rgbs.append(rgb)
        print(f"  Position ({row:2d}, {col:2d}): RGB{rgb}")

if number_4_rgbs:
    mean_rgb_4 = tuple(int(np.mean([rgb[i] for rgb in number_4_rgbs])) for i in range(3))
    std_rgb_4 = tuple(int(np.std([rgb[i] for rgb in number_4_rgbs])) for i in range(3))
    print(f"  Mean RGB: {mean_rgb_4}")
    print(f"  Std RGB: {std_rgb_4}")
    print(f"  Count: {len(number_4_rgbs)}")
    results['number_4'] = {'mean_rgb': mean_rgb_4, 'std_rgb': std_rgb_4, 'count': len(number_4_rgbs)}

# Also extract covered and empty tiles
print("\nCovered tiles (sample):")
covered_positions = [(0, 0), (0, 1), (0, 2), (1, 0), (2, 0)]
covered_rgbs = []
for row, col in covered_positions:
    rgb = extract_tile_rgb(row, col)
    if rgb:
        covered_rgbs.append(rgb)
        print(f"  Position ({row:2d}, {col:2d}): RGB{rgb}")

if covered_rgbs:
    mean_rgb_covered = tuple(int(np.mean([rgb[i] for rgb in covered_rgbs])) for i in range(3))
    std_rgb_covered = tuple(int(np.std([rgb[i] for rgb in covered_rgbs])) for i in range(3))
    print(f"  Mean RGB: {mean_rgb_covered}")
    print(f"  Std RGB: {std_rgb_covered}")
    results['covered'] = {'mean_rgb': mean_rgb_covered, 'std_rgb': std_rgb_covered, 'count': len(covered_rgbs)}

print("\nEmpty tiles (sample):")
empty_positions = [(3, 5), (4, 4), (5, 4), (6, 4), (7, 5)]
empty_rgbs = []
for row, col in empty_positions:
    rgb = extract_tile_rgb(row, col)
    if rgb:
        empty_rgbs.append(rgb)
        print(f"  Position ({row:2d}, {col:2d}): RGB{rgb}")

if empty_rgbs:
    mean_rgb_empty = tuple(int(np.mean([rgb[i] for rgb in empty_rgbs])) for i in range(3))
    std_rgb_empty = tuple(int(np.std([rgb[i] for rgb in empty_rgbs])) for i in range(3))
    print(f"  Mean RGB: {mean_rgb_empty}")
    print(f"  Std RGB: {std_rgb_empty}")
    results['empty'] = {'mean_rgb': mean_rgb_empty, 'std_rgb': std_rgb_empty, 'count': len(empty_rgbs)}

# Save results
output_path = r"C:\Users\tanea\Desktop\1m\Sweeper\data\manual_rgb_extraction.json"
with open(output_path, 'w') as f:
    json.dump(results, f, indent=2)

print(f"\nResults saved to: {output_path}")

print("\n" + "="*70)
print("SUMMARY")
print("="*70)
print("\nKey differences to look for:")
if 'number_1' in results and 'number_2' in results:
    rgb1 = results['number_1']['mean_rgb']
    rgb2 = results['number_2']['mean_rgb']
    distance = np.linalg.norm(np.array(rgb1) - np.array(rgb2))
    print(f"Number 1 vs Number 2 RGB distance: {distance:.1f}")
    print(f"  Number 1: {rgb1}")
    print(f"  Number 2: {rgb2}")

if 'number_2' in results and 'number_3' in results:
    rgb2 = results['number_2']['mean_rgb']
    rgb3 = results['number_3']['mean_rgb']
    distance = np.linalg.norm(np.array(rgb2) - np.array(rgb3))
    print(f"Number 2 vs Number 3 RGB distance: {distance:.1f}")
    print(f"  Number 2: {rgb2}")
    print(f"  Number 3: {rgb3}")

if 'covered' in results and 'empty' in results:
    rgb_c = results['covered']['mean_rgb']
    rgb_e = results['empty']['mean_rgb']
    distance = np.linalg.norm(np.array(rgb_c) - np.array(rgb_e))
    print(f"Covered vs Empty RGB distance: {distance:.1f}")
    print(f"  Covered: {rgb_c}")
    print(f"  Empty: {rgb_e}")
