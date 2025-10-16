"""
Script to analyze screenshots and extract RGB color values for tile types.
This will help calibrate the tile classifier with actual game colors.
"""

import cv2
import numpy as np
from pathlib import Path
from collections import defaultdict
import json


def extract_color_from_region(image, x, y, w, h, margin=2):
    """Extract mean color from a region, avoiding borders."""
    x1 = x + margin
    y1 = y + margin
    x2 = x + w - margin
    y2 = y + h - margin

    if x2 <= x1 or y2 <= y1:
        return None

    region = image[y1:y2, x1:x2]
    if region.size == 0:
        return None

    mean_bgr = cv2.mean(region)[:3]
    # Convert BGR to RGB
    rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

    # Also get HSV
    region_hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
    mean_hsv = cv2.mean(region_hsv)[:3]
    hsv = tuple(mean_hsv)

    return {'rgb': rgb, 'hsv': hsv, 'bgr': mean_bgr}


def analyze_screenshot(image_path):
    """Analyze a single screenshot to extract tile colors."""
    print(f"\nAnalyzing: {image_path}")

    img = cv2.imread(str(image_path))
    if img is None:
        print(f"Failed to load {image_path}")
        return None

    height, width = img.shape[:2]
    print(f"Image size: {width}x{height}")

    # Estimate tile size (assuming square grid)
    # From visual inspection, tiles appear to be ~16x16 pixels
    tile_size = 16

    # Manual tile identification (based on visual inspection)
    # Format: (row, col, type)
    tiles_to_sample = []

    # Screenshot analysis - adjust based on actual positions
    # For now, let's sample a grid pattern
    rows = height // tile_size
    cols = width // tile_size

    print(f"Estimated grid: {rows}x{cols} tiles of size {tile_size}x{tile_size}")

    samples = defaultdict(list)

    # Sample every tile in the grid
    for row in range(rows):
        for col in range(cols):
            x = col * tile_size
            y = row * tile_size

            # Extract tile
            tile = img[y:y+tile_size, x:x+tile_size]

            if tile.shape[0] < tile_size or tile.shape[1] < tile_size:
                continue

            # Classify tile by appearance
            tile_type = classify_tile_visual(tile)

            if tile_type != 'unknown':
                color = extract_color_from_region(img, x, y, tile_size, tile_size, margin=3)
                if color:
                    samples[tile_type].append(color)

    return samples


def classify_tile_visual(tile):
    """Classify tile by visual appearance."""
    if tile.size == 0:
        return 'unknown'

    # Calculate features
    gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)

    variance = np.var(gray)
    mean_brightness = np.mean(gray)
    mean_saturation = np.mean(hsv[:, :, 1])
    mean_value = np.mean(hsv[:, :, 2])

    # Check for specific patterns
    mean_bgr = cv2.mean(tile)[:3]
    b, g, r = mean_bgr

    # Covered tile: medium gray, 3D effect (variance between 200-800)
    if 200 < variance < 800 and mean_saturation < 40 and 90 < mean_brightness < 140:
        return 'covered'

    # Empty/uncovered: darker, more uniform
    if variance < 150 and 60 < mean_brightness < 100 and mean_saturation < 30:
        return 'empty'

    # Check for colored numbers by HSV
    # Blue (1): H~110-120
    if 100 < hsv[:, :, 0].mean() < 130 and mean_saturation > 80:
        return 'number_1'

    # Green (2): H~60-80
    if 50 < hsv[:, :, 0].mean() < 90 and mean_saturation > 80:
        return 'number_2'

    # Red (3): H~0-10 or 160-180
    h_mean = hsv[:, :, 0].mean()
    if (h_mean < 15 or h_mean > 160) and mean_saturation > 80:
        return 'number_3'

    # Check for flag (red marker)
    red_pixels = np.sum((hsv[:, :, 0] < 10) | (hsv[:, :, 0] > 160))
    if red_pixels / hsv[:, :, 0].size > 0.15:
        return 'flagged'

    # Check for mine (dark pixels)
    dark_pixels = np.sum(gray < 40)
    if dark_pixels / gray.size > 0.20:
        return 'mine'

    return 'unknown'


def compile_color_profiles(all_samples):
    """Compile samples into color profiles with statistics."""
    profiles = {}

    for tile_type, samples in all_samples.items():
        if len(samples) < 3:
            print(f"Skipping {tile_type}: only {len(samples)} samples")
            continue

        # Extract RGB values
        rgb_values = np.array([s['rgb'] for s in samples])
        hsv_values = np.array([s['hsv'] for s in samples])

        # Calculate statistics
        mean_rgb = tuple(np.mean(rgb_values, axis=0).astype(int).tolist())
        std_rgb = tuple(np.std(rgb_values, axis=0).astype(int).tolist())
        min_rgb = tuple(np.min(rgb_values, axis=0).astype(int).tolist())
        max_rgb = tuple(np.max(rgb_values, axis=0).astype(int).tolist())

        mean_hsv = tuple(np.mean(hsv_values, axis=0).tolist())
        std_hsv = tuple(np.std(hsv_values, axis=0).tolist())

        profiles[tile_type] = {
            'mean_rgb': mean_rgb,
            'std_rgb': std_rgb,
            'min_rgb': min_rgb,
            'max_rgb': max_rgb,
            'mean_hsv': mean_hsv,
            'std_hsv': std_hsv,
            'sample_count': len(samples)
        }

        print(f"\n{tile_type.upper()}:")
        print(f"  Mean RGB: {mean_rgb}")
        print(f"  Std RGB:  {std_rgb}")
        print(f"  Range: {min_rgb} to {max_rgb}")
        print(f"  Mean HSV: ({mean_hsv[0]:.1f}, {mean_hsv[1]:.1f}, {mean_hsv[2]:.1f})")
        print(f"  Samples: {len(samples)}")

    return profiles


def main():
    """Main analysis function."""
    screenshot_dir = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots")

    screenshots = list(screenshot_dir.glob("*.png"))
    print(f"Found {len(screenshots)} screenshots")

    all_samples = defaultdict(list)

    for screenshot in screenshots:
        samples = analyze_screenshot(screenshot)
        if samples:
            for tile_type, colors in samples.items():
                all_samples[tile_type].extend(colors)

    print("\n" + "="*60)
    print("COMPILED COLOR PROFILES")
    print("="*60)

    profiles = compile_color_profiles(all_samples)

    # Save to JSON
    output_path = screenshot_dir.parent / "data" / "color_profiles_extracted.json"
    with open(output_path, 'w') as f:
        json.dump(profiles, f, indent=2)

    print(f"\nColor profiles saved to: {output_path}")

    return profiles


if __name__ == "__main__":
    main()
