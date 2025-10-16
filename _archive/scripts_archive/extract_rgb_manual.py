"""
Manual RGB extraction with visual verification.
Samples specific pixel coordinates from screenshots.
"""

import cv2
import numpy as np
from pathlib import Path
import json


def sample_tile_at_position(img, x_center, y_center, size=16, sample_radius=4):
    """Sample a tile at specific position."""
    x1 = x_center - sample_radius
    y1 = y_center - sample_radius
    x2 = x_center + sample_radius
    y2 = y_center + sample_radius

    region = img[y1:y2, x1:x2]

    if region.size == 0:
        return None

    mean_bgr = cv2.mean(region)[:3]
    rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

    region_hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
    mean_hsv = tuple(cv2.mean(region_hsv)[:3])

    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    variance = float(np.var(gray))

    return {
        'rgb': rgb,
        'hsv': mean_hsv,
        'variance': variance
    }


def extract_from_first_screenshot():
    """Extract colors from first screenshot with known positions."""
    img_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_191535.png")
    img = cv2.imread(str(img_path))

    if img is None:
        print("Failed to load image")
        return None

    print(f"Image loaded: {img.shape}")

    # Manual sampling based on visual inspection of the screenshot
    # Tile size appears to be 16x16 pixels
    tile_size = 16

    samples = {}

    # Sample COVERED tiles (gray, 3D looking - top-left area has many)
    covered_positions = [
        (8, 8), (24, 8), (40, 8),  # First row
        (8, 24), (24, 24),  # Second row
        (8, 200), (24, 200), (40, 200)  # Bottom area
    ]

    samples['covered'] = []
    for x, y in covered_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['covered'].append(result)

    # Sample EMPTY tiles (darker, revealed tiles with no numbers)
    # These are visible in middle areas
    empty_positions = [
        (72, 56), (88, 56), (104, 56),  # Row with numbers
        (72, 120), (88, 120),  # Another area
    ]

    samples['empty'] = []
    for x, y in empty_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['empty'].append(result)

    # Sample NUMBER 1 (blue) - visible in multiple locations
    number1_positions = [
        (64, 8), (72, 40), (88, 40),  # Various locations
    ]

    samples['number_1'] = []
    for x, y in number1_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['number_1'].append(result)

    # Sample NUMBER 2 (green)
    number2_positions = [
        (40, 24), (40, 120), (56, 136)
    ]

    samples['number_2'] = []
    for x, y in number2_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['number_2'].append(result)

    # Sample NUMBER 3 (red)
    number3_positions = [
        (104, 120), (72, 136)
    ]

    samples['number_3'] = []
    for x, y in number3_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['number_3'].append(result)

    return samples


def extract_from_last_screenshot():
    """Extract from screenshot with flags and mines."""
    img_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_200937.png")
    img = cv2.imread(str(img_path))

    if img is None:
        print("Failed to load image")
        return None

    samples = {}

    # Sample MINE symbols (black star shapes)
    mine_positions = [
        (40, 8), (88, 8), (104, 8),  # Top row has several
        (40, 56), (88, 56)  # More mines
    ]

    samples['mine'] = []
    for x, y in mine_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['mine'].append(result)

    # Sample FLAGGED tiles (red X)
    flagged_positions = [
        (104, 24), (24, 152)  # Visible red marks
    ]

    samples['flagged'] = []
    for x, y in flagged_positions:
        result = sample_tile_at_position(img, x, y)
        if result:
            samples['flagged'].append(result)

    return samples


def compile_all_samples():
    """Compile all samples and compute statistics."""
    print("Extracting RGB values from screenshots...")
    print("="*60)

    all_samples = {}

    # Get samples from first screenshot
    samples1 = extract_from_first_screenshot()
    if samples1:
        for label, data in samples1.items():
            if label not in all_samples:
                all_samples[label] = []
            all_samples[label].extend(data)

    # Get samples from last screenshot
    samples2 = extract_from_last_screenshot()
    if samples2:
        for label, data in samples2.items():
            if label not in all_samples:
                all_samples[label] = []
            all_samples[label].extend(data)

    # Compute profiles
    profiles = {}

    for label, samples in all_samples.items():
        if len(samples) < 2:
            print(f"Warning: Only {len(samples)} samples for {label}")

        rgb_values = np.array([s['rgb'] for s in samples])
        hsv_values = np.array([s['hsv'] for s in samples])
        variances = [s['variance'] for s in samples]

        mean_rgb = tuple(np.mean(rgb_values, axis=0).astype(int).tolist())
        std_rgb = tuple(np.std(rgb_values, axis=0).astype(int).tolist())
        min_rgb = tuple(np.min(rgb_values, axis=0).astype(int).tolist())
        max_rgb = tuple(np.max(rgb_values, axis=0).astype(int).tolist())

        mean_hsv = tuple(np.mean(hsv_values, axis=0).tolist())
        std_hsv = tuple(np.std(hsv_values, axis=0).tolist())

        mean_variance = float(np.mean(variances))
        std_variance = float(np.std(variances))

        profiles[label] = {
            'mean_rgb': mean_rgb,
            'std_rgb': std_rgb,
            'min_rgb': min_rgb,
            'max_rgb': max_rgb,
            'mean_hsv': mean_hsv,
            'std_hsv': std_hsv,
            'mean_variance': mean_variance,
            'std_variance': std_variance,
            'sample_count': len(samples),
            'raw_samples': [s['rgb'] for s in samples]  # Keep raw data
        }

        print(f"\n{label.upper()}:")
        print(f"  Mean RGB: {mean_rgb}")
        print(f"  Std RGB:  {std_rgb}")
        print(f"  Range: {min_rgb} to {max_rgb}")
        print(f"  Mean HSV: ({mean_hsv[0]:.1f}, {mean_hsv[1]:.1f}, {mean_hsv[2]:.1f})")
        print(f"  Variance: {mean_variance:.1f} ± {std_variance:.1f}")
        print(f"  Samples: {len(samples)}")
        print(f"  Raw RGB values: {[s['rgb'] for s in samples[:5]]}")  # Show first 5

    return profiles


def main():
    profiles = compile_all_samples()

    # Save to JSON
    output_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\color_profiles_manual.json")
    with open(output_path, 'w') as f:
        json.dump(profiles, f, indent=2)

    print(f"\n{'='*60}")
    print(f"Manual color profiles saved to: {output_path}")
    print("="*60)

    return profiles


if __name__ == "__main__":
    main()
