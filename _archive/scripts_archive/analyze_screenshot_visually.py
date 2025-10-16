"""
Visual RGB Analysis Tool

This script creates a detailed analysis of the screenshot by:
1. Detecting all tiles accurately
2. Extracting RGB values
3. Creating color-coded visualization
4. Using variance and HSV to distinguish tile types
"""

import cv2
import numpy as np
import json

# Load screenshot
screenshot_path = r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_213745.png"
img = cv2.imread(screenshot_path)
height, width = img.shape[:2]

print(f"Image size: {width}x{height}")

# Use a simpler approach: divide image into 16x16 grid
rows = 16
cols = 16

tile_h = height // rows
tile_w = width // cols

print(f"Tile size: {tile_w}x{tile_h}")

# Extract RGB from all tiles
tile_data = []

for row in range(rows):
    for col in range(cols):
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
            continue

        # Calculate features
        mean_bgr = cv2.mean(tile_center)[:3]
        mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

        gray = cv2.cvtColor(tile_center, cv2.COLOR_BGR2GRAY)
        variance = np.var(gray)

        tile_center_hsv = cv2.cvtColor(tile_center, cv2.COLOR_BGR2HSV)
        mean_hsv = cv2.mean(tile_center_hsv)[:3]

        tile_data.append({
            'row': row,
            'col': col,
            'rgb': mean_rgb,
            'variance': variance,
            'hsv': mean_hsv
        })

print(f"Extracted {len(tile_data)} tiles")

# Classify tiles based on characteristics
# Covered: High variance (3D effect), RGB ~(76, 85, 91)
# Empty: Low variance (flat), darker, RGB ~(58, 67, 73)
# Number 1: Blue-ish, RGB with higher G and B components
# Number 2: Green-ish, RGB with higher G component
# Number 3: Red-ish, RGB with higher R component
# Number 4: Purple/Dark Blue

covered_tiles = []
empty_tiles = []
number_1_tiles = []
number_2_tiles = []
number_3_tiles = []
number_4_tiles = []
other_tiles = []

for tile in tile_data:
    rgb = tile['rgb']
    var = tile['variance']
    hsv = tile['hsv']

    # Heuristic classification
    # Covered: high variance, medium brightness
    if var > 800 and 70 < rgb[0] < 85 and 80 < rgb[1] < 95 and 85 < rgb[2] < 100:
        covered_tiles.append(tile)
    # Empty: low variance, darker
    elif var < 300 and 55 < rgb[0] < 65 and 60 < rgb[1] < 75 and 68 < rgb[2] < 78:
        empty_tiles.append(tile)
    # Number 1 (Blue): higher variance, blue/cyan-ish
    # Looking for tiles with distinctive color patterns
    elif var > 3000:  # Numbers have high variance due to digit pixels
        # Check color characteristics
        if 75 < rgb[1] < 140 and 105 < rgb[2] < 130:  # High G and B (cyan/blue)
            number_1_tiles.append(tile)
        elif 55 < rgb[1] < 80 and rgb[1] > rgb[0]:  # Green component higher (green)
            number_2_tiles.append(tile)
        elif rgb[0] > rgb[1] and rgb[0] > 60:  # Red component higher (red)
            number_3_tiles.append(tile)
        elif 70 < rgb[0] < 85 and rgb[2] > rgb[1]:  # Purple/dark blue
            number_4_tiles.append(tile)
        else:
            other_tiles.append(tile)
    else:
        other_tiles.append(tile)

print(f"\n" + "="*70)
print("CLASSIFICATION RESULTS")
print("="*70)
print(f"Covered tiles: {len(covered_tiles)}")
print(f"Empty tiles: {len(empty_tiles)}")
print(f"Number 1 tiles: {len(number_1_tiles)}")
print(f"Number 2 tiles: {len(number_2_tiles)}")
print(f"Number 3 tiles: {len(number_3_tiles)}")
print(f"Number 4 tiles: {len(number_4_tiles)}")
print(f"Other tiles: {len(other_tiles)}")

# Calculate mean RGB for each type
def calc_mean_rgb(tiles):
    if not tiles:
        return None
    rgb_values = [t['rgb'] for t in tiles]
    mean = tuple(int(np.mean([rgb[i] for rgb in rgb_values])) for i in range(3))
    std = tuple(int(np.std([rgb[i] for rgb in rgb_values])) for i in range(3))
    return mean, std

print(f"\n" + "="*70)
print("RGB VALUES")
print("="*70)

if covered_tiles:
    mean, std = calc_mean_rgb(covered_tiles)
    print(f"Covered: RGB{mean}, Std{std}")

if empty_tiles:
    mean, std = calc_mean_rgb(empty_tiles)
    print(f"Empty: RGB{mean}, Std{std}")

if number_1_tiles:
    mean, std = calc_mean_rgb(number_1_tiles)
    print(f"Number 1: RGB{mean}, Std{std}")
    print(f"  Positions: {[(t['row'], t['col']) for t in number_1_tiles[:5]]}")

if number_2_tiles:
    mean, std = calc_mean_rgb(number_2_tiles)
    print(f"Number 2: RGB{mean}, Std{std}")
    print(f"  Positions: {[(t['row'], t['col']) for t in number_2_tiles[:5]]}")

if number_3_tiles:
    mean, std = calc_mean_rgb(number_3_tiles)
    print(f"Number 3: RGB{mean}, Std{std}")
    print(f"  Positions: {[(t['row'], t['col']) for t in number_3_tiles[:5]]}")

if number_4_tiles:
    mean, std = calc_mean_rgb(number_4_tiles)
    print(f"Number 4: RGB{mean}, Std{std}")
    print(f"  Positions: {[(t['row'], t['col']) for t in number_4_tiles]}")

# Create visualization
vis_img = img.copy()

for tile in covered_tiles:
    row, col = tile['row'], tile['col']
    x1, y1 = col * tile_w, row * tile_h
    cv2.rectangle(vis_img, (x1, y1), (x1 + tile_w, y1 + tile_h), (180, 180, 180), 2)  # Gray

for tile in empty_tiles:
    row, col = tile['row'], tile['col']
    x1, y1 = col * tile_w, row * tile_h
    cv2.rectangle(vis_img, (x1, y1), (x1 + tile_w, y1 + tile_h), (100, 100, 100), 2)  # Dark gray

for tile in number_1_tiles:
    row, col = tile['row'], tile['col']
    x1, y1 = col * tile_w, row * tile_h
    cv2.rectangle(vis_img, (x1, y1), (x1 + tile_w, y1 + tile_h), (255, 0, 0), 2)  # Blue

for tile in number_2_tiles:
    row, col = tile['row'], tile['col']
    x1, y1 = col * tile_w, row * tile_h
    cv2.rectangle(vis_img, (x1, y1), (x1 + tile_w, y1 + tile_h), (0, 255, 0), 2)  # Green

for tile in number_3_tiles:
    row, col = tile['row'], tile['col']
    x1, y1 = col * tile_w, row * tile_h
    cv2.rectangle(vis_img, (x1, y1), (x1 + tile_w, y1 + tile_h), (0, 0, 255), 2)  # Red

for tile in number_4_tiles:
    row, col = tile['row'], tile['col']
    x1, y1 = col * tile_w, row * tile_h
    cv2.rectangle(vis_img, (x1, y1), (x1 + tile_w, y1 + tile_h), (255, 0, 255), 2)  # Purple

output_path = r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\visual_classification.png"
cv2.imwrite(output_path, vis_img)
print(f"\nVisualization saved to: {output_path}")

# Print variance statistics
print(f"\n" + "="*70)
print("VARIANCE STATISTICS")
print("="*70)
print(f"Covered tiles variance: {np.mean([t['variance'] for t in covered_tiles]):.1f}")
print(f"Empty tiles variance: {np.mean([t['variance'] for t in empty_tiles]):.1f}")
if number_1_tiles:
    print(f"Number 1 tiles variance: {np.mean([t['variance'] for t in number_1_tiles]):.1f}")
if number_2_tiles:
    print(f"Number 2 tiles variance: {np.mean([t['variance'] for t in number_2_tiles]):.1f}")
if number_3_tiles:
    print(f"Number 3 tiles variance: {np.mean([t['variance'] for t in number_3_tiles]):.1f}")
if number_4_tiles:
    print(f"Number 4 tiles variance: {np.mean([t['variance'] for t in number_4_tiles]):.1f}")
