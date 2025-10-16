"""
Comprehensive Tile Report

This script creates a detailed report showing the classification
logic step-by-step for a sample of tiles.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import cv2
import numpy as np

# Load screenshot
screenshot_path = r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_213745.png"
img = cv2.imread(screenshot_path)
height, width = img.shape[:2]

# Use 16x16 grid
rows = 16
cols = 16
tile_h = height // rows
tile_w = width // cols

# Sample positions from each type
test_positions = {
    'covered_1': (0, 0),
    'covered_2': (1, 0),
    'empty_1': (3, 5),
    'empty_2': (5, 4),
    'number_1_a': (0, 3),
    'number_1_b': (2, 9),
    'number_2_a': (1, 4),
    'number_2_b': (4, 5),
    'number_3_a': (1, 3),
    'number_4': (2, 11)
}

def analyze_tile_comprehensive(row, col, label):
    """Comprehensive analysis of a single tile."""
    y1 = row * tile_h
    y2 = (row + 1) * tile_h
    x1 = col * tile_w
    x2 = (col + 1) * tile_w

    tile_img = img[y1:y2, x1:x2]

    if tile_img.size == 0:
        return None

    # Calculate all features
    gray = cv2.cvtColor(tile_img, cv2.COLOR_BGR2GRAY)
    variance = np.var(gray)
    mean_brightness = np.mean(gray)

    mean_bgr = cv2.mean(tile_img)[:3]
    mean_rgb = np.array([int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0])])

    hsv = cv2.cvtColor(tile_img, cv2.COLOR_BGR2HSV)
    mean_hsv = [np.mean(hsv[:, :, i]) for i in range(3)]

    # Dark pixel percentage
    dark_pixels = np.sum(gray < 50)
    dark_percentage = dark_pixels / gray.size

    # Edge density
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.count_nonzero(edges) / edges.size

    # RGB distances
    covered_rgb = np.array([71, 82, 87])
    empty_rgb = np.array([70, 84, 89])
    dist_covered = np.linalg.norm(mean_rgb - covered_rgb)
    dist_empty = np.linalg.norm(mean_rgb - empty_rgb)

    print(f"\n{label} - Position ({row}, {col})")
    print("="*60)
    print(f"RGB: {tuple(mean_rgb)}")
    print(f"RGB dist to covered: {dist_covered:.1f}")
    print(f"RGB dist to empty: {dist_empty:.1f}")
    print(f"HSV: H={mean_hsv[0]:.1f}, S={mean_hsv[1]:.1f}, V={mean_hsv[2]:.1f}")
    print(f"Variance: {variance:.1f}")
    print(f"Brightness: {mean_brightness:.1f}")
    print(f"Dark pixel %: {dark_percentage:.2%}")
    print(f"Edge density: {edge_density:.2%}")

    # Classification checks
    print("\nClassification Checks:")

    # Is covered?
    is_covered_color = dist_covered < 25
    has_low_saturation = 50 < mean_hsv[1] < 75
    has_low_dark_pixels = 0.15 < dark_percentage < 0.28
    is_medium_bright = 75 < mean_hsv[2] < 95

    covered_result = is_covered_color and has_low_saturation and has_low_dark_pixels and is_medium_bright

    print(f"  Covered check:")
    print(f"    - Color match: {is_covered_color} (dist={dist_covered:.1f} < 25)")
    print(f"    - Low saturation: {has_low_saturation} (S={mean_hsv[1]:.1f}, want 50-75)")
    print(f"    - Low dark pixels: {has_low_dark_pixels} ({dark_percentage:.2%}, want 15%-28%)")
    print(f"    - Medium bright: {is_medium_bright} (V={mean_hsv[2]:.1f}, want 75-95)")
    print(f"    - RESULT: {'COVERED' if covered_result else 'NOT covered'}")

    # Is empty?
    is_empty_color = dist_empty < 30
    has_higher_saturation = 70 < mean_hsv[1] < 95
    has_more_dark_pixels = 0.25 < dark_percentage < 0.35
    is_medium_value = 70 < mean_hsv[2] < 85

    empty_result = is_empty_color and has_higher_saturation and has_more_dark_pixels and is_medium_value

    print(f"  Empty check:")
    print(f"    - Color match: {is_empty_color} (dist={dist_empty:.1f} < 30)")
    print(f"    - Higher saturation: {has_higher_saturation} (S={mean_hsv[1]:.1f}, want 70-95)")
    print(f"    - More dark pixels: {has_more_dark_pixels} ({dark_percentage:.2%}, want 25%-35%)")
    print(f"    - Medium value: {is_medium_value} (V={mean_hsv[2]:.1f}, want 70-85)")
    print(f"    - RESULT: {'EMPTY' if empty_result else 'NOT empty'}")

    # Is mine?
    mine_ref_rgb = np.array([75, 83, 91])
    dist_mine = np.linalg.norm(mean_rgb - mine_ref_rgb)

    h_tile, w_tile = gray.shape
    center_region = gray[h_tile//4:3*h_tile//4, w_tile//4:3*w_tile//4]
    very_dark_center = np.sum(center_region < 30)
    dark_center_percentage = very_dark_center / center_region.size

    is_mine_color = dist_mine < 15
    has_mine_symbol = dark_center_percentage > 0.20
    has_complex_edges = edge_density > 0.15

    mine_result = is_mine_color and has_mine_symbol and has_complex_edges

    print(f"  Mine check:")
    print(f"    - Color match: {is_mine_color} (dist={dist_mine:.1f} < 15)")
    print(f"    - Mine symbol: {has_mine_symbol} (center dark={dark_center_percentage:.2%}, want >20%)")
    print(f"    - Complex edges: {has_complex_edges} (edge density={edge_density:.2%}, want >15%)")
    print(f"    - RESULT: {'MINE' if mine_result else 'NOT mine'}")

    return {
        'rgb': tuple(mean_rgb),
        'hsv': mean_hsv,
        'variance': variance,
        'dark_pct': dark_percentage,
        'edge_density': edge_density,
        'covered': covered_result,
        'empty': empty_result,
        'mine': mine_result
    }

print("="*60)
print("COMPREHENSIVE TILE CLASSIFICATION REPORT")
print("="*60)

for label, (row, col) in test_positions.items():
    analyze_tile_comprehensive(row, col, label)
