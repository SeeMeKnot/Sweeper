"""
Analyze Variance for Different Tile Types

This script analyzes the variance patterns to help distinguish tile types.
"""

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

# Sample positions from ground truth
sample_positions = {
    'covered': [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (2, 0), (3, 0), (4, 0), (5, 0), (6, 0)],
    'empty': [(3, 5), (4, 4), (5, 4), (6, 4), (7, 5), (8, 5), (9, 5), (10, 5), (11, 5), (12, 5)],
    'number_1': [(0, 3), (0, 10), (2, 9), (2, 10), (5, 6), (6, 5), (7, 8), (8, 8), (9, 8), (9, 9)],
    'number_2': [(1, 4), (4, 5), (5, 5), (7, 7), (8, 6), (8, 7), (12, 6), (12, 8), (14, 6), (14, 7)],
    'number_3': [(1, 3), (6, 10), (7, 10), (9, 13), (10, 8), (10, 12)],
    'number_4': [(2, 11)]
}

def analyze_tile(row, col):
    """Analyze a single tile."""
    y1 = row * tile_h
    y2 = (row + 1) * tile_h
    x1 = col * tile_w
    x2 = (col + 1) * tile_w

    tile_img = img[y1:y2, x1:x2]

    if tile_img.size == 0:
        return None

    # Calculate features
    gray = cv2.cvtColor(tile_img, cv2.COLOR_BGR2GRAY)
    variance = np.var(gray)
    mean_brightness = np.mean(gray)

    mean_bgr = cv2.mean(tile_img)[:3]
    mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

    hsv = cv2.cvtColor(tile_img, cv2.COLOR_BGR2HSV)
    mean_saturation = np.mean(hsv[:, :, 1])
    mean_value = np.mean(hsv[:, :, 2])

    # Check for dark pixels (mine indicator)
    dark_pixels = np.sum(gray < 50)
    dark_percentage = dark_pixels / gray.size

    # Edge density
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.count_nonzero(edges) / edges.size

    return {
        'variance': variance,
        'mean_brightness': mean_brightness,
        'mean_rgb': mean_rgb,
        'mean_saturation': mean_saturation,
        'mean_value': mean_value,
        'dark_percentage': dark_percentage,
        'edge_density': edge_density
    }

print("="*70)
print("VARIANCE AND TEXTURE ANALYSIS")
print("="*70)

results = {}

for tile_type, positions in sample_positions.items():
    features = []
    for row, col in positions:
        feature = analyze_tile(row, col)
        if feature:
            features.append(feature)

    if features:
        # Calculate statistics
        variances = [f['variance'] for f in features]
        dark_percentages = [f['dark_percentage'] for f in features]
        edge_densities = [f['edge_density'] for f in features]
        brightnesses = [f['mean_brightness'] for f in features]
        saturations = [f['mean_saturation'] for f in features]

        results[tile_type] = {
            'variance_mean': np.mean(variances),
            'variance_std': np.std(variances),
            'variance_min': np.min(variances),
            'variance_max': np.max(variances),
            'dark_pct_mean': np.mean(dark_percentages),
            'edge_density_mean': np.mean(edge_densities),
            'brightness_mean': np.mean(brightnesses),
            'saturation_mean': np.mean(saturations)
        }

        print(f"\n{tile_type.upper()}:")
        print(f"  Variance: {results[tile_type]['variance_mean']:.1f} (±{results[tile_type]['variance_std']:.1f})")
        print(f"  Variance range: {results[tile_type]['variance_min']:.1f} - {results[tile_type]['variance_max']:.1f}")
        print(f"  Dark pixel %: {results[tile_type]['dark_pct_mean']:.2%}")
        print(f"  Edge density: {results[tile_type]['edge_density_mean']:.2%}")
        print(f"  Brightness: {results[tile_type]['brightness_mean']:.1f}")
        print(f"  Saturation: {results[tile_type]['saturation_mean']:.1f}")

print("\n" + "="*70)
print("CLASSIFICATION RULES")
print("="*70)

print("\nBased on the analysis, here are recommended thresholds:")

if 'covered' in results and 'empty' in results:
    covered_var = results['covered']['variance_mean']
    empty_var = results['empty']['variance_mean']

    print(f"\nCovered vs Empty:")
    print(f"  Covered variance: {covered_var:.1f}")
    print(f"  Empty variance: {empty_var:.1f}")
    print(f"  Threshold: {(covered_var + empty_var) / 2:.1f}")

if 'empty' in results and 'number_1' in results:
    empty_var = results['empty']['variance_mean']
    number_var = results['number_1']['variance_mean']

    print(f"\nEmpty vs Numbers:")
    print(f"  Empty variance: {empty_var:.1f}")
    print(f"  Number 1 variance: {number_var:.1f}")
    print(f"  Threshold: {(empty_var + number_var) / 2:.1f}")

# Recommend classification logic
print("\n" + "="*70)
print("RECOMMENDED CLASSIFICATION LOGIC")
print("="*70)

if results:
    print("\n1. Check variance first:")
    if 'empty' in results and 'covered' in results:
        threshold = (results['empty']['variance_mean'] + results['covered']['variance_mean']) / 2
        print(f"   - If variance < {threshold:.0f}: Empty tile")
        print(f"   - If variance {threshold:.0f}-{results['covered']['variance_max']:.0f}: Covered tile")
        print(f"   - If variance > {results['covered']['variance_max']:.0f}: Number tile")

    print("\n2. For number tiles (high variance):")
    print("   - Use color analysis to distinguish 1, 2, 3, 4")

    print("\n3. Key insight:")
    print(f"   - Empty tiles have VERY low variance (<{results['empty']['variance_max']:.0f})")
    print(f"   - Covered tiles have moderate variance ({results['covered']['variance_min']:.0f}-{results['covered']['variance_max']:.0f})")
    if 'number_1' in results:
        print(f"   - Number tiles have high variance (>{results['number_1']['variance_min']:.0f})")
