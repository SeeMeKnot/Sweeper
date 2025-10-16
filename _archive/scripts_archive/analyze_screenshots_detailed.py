"""
Detailed screenshot analysis with manual tile sampling for accuracy.
"""

import cv2
import numpy as np
from pathlib import Path
import json


def sample_specific_tiles(image_path, tile_coords):
    """
    Sample specific tiles from an image.

    Args:
        image_path: Path to image
        tile_coords: List of (x, y, width, height, label) tuples
    """
    img = cv2.imread(str(image_path))
    if img is None:
        return None

    samples = {}

    for x, y, w, h, label in tile_coords:
        # Sample center region
        margin = 3
        x1 = x + margin
        y1 = y + margin
        x2 = x + w - margin
        y2 = y + h - margin

        region = img[y1:y2, x1:x2]

        if region.size == 0:
            continue

        # Get BGR mean
        mean_bgr = cv2.mean(region)[:3]
        rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

        # Get HSV
        region_hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
        mean_hsv = cv2.mean(region_hsv)[:3]

        # Get variance
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        variance = np.var(gray)

        if label not in samples:
            samples[label] = []

        samples[label].append({
            'rgb': rgb,
            'bgr': mean_bgr,
            'hsv': mean_hsv,
            'variance': float(variance)
        })

    return samples


def auto_detect_tiles():
    """Automatically detect and classify tiles from screenshots."""
    screenshot_dir = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots")
    screenshots = sorted(screenshot_dir.glob("*.png"))

    all_samples = {}

    for img_path in screenshots:
        print(f"\nProcessing: {img_path.name}")
        img = cv2.imread(str(img_path))

        if img is None:
            continue

        h, w = img.shape[:2]
        tile_size = 16

        # Sample tiles across the grid
        for row in range(0, h - tile_size, tile_size):
            for col in range(0, w - tile_size, tile_size):
                tile = img[row:row+tile_size, col:col+tile_size]

                if tile.shape[0] < tile_size or tile.shape[1] < tile_size:
                    continue

                # Analyze tile
                label, confidence = classify_tile_detailed(tile)

                if confidence > 0.7 and label != 'unknown':
                    # Sample center
                    margin = 3
                    region = tile[margin:-margin, margin:-margin]

                    if region.size > 0:
                        mean_bgr = cv2.mean(region)[:3]
                        rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

                        region_hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
                        mean_hsv = cv2.mean(region_hsv)[:3]

                        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
                        variance = np.var(gray)

                        if label not in all_samples:
                            all_samples[label] = []

                        all_samples[label].append({
                            'rgb': rgb,
                            'hsv': tuple(mean_hsv),
                            'variance': float(variance)
                        })

    return all_samples


def classify_tile_detailed(tile):
    """Classify tile with confidence score."""
    if tile.size == 0:
        return 'unknown', 0.0

    gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)

    variance = np.var(gray)
    mean_brightness = np.mean(gray)
    mean_saturation = np.mean(hsv[:, :, 1])
    h_channel = hsv[:, :, 0]

    # Covered tile: 3D appearance, medium gray, moderate variance
    if 250 < variance < 1000 and 20 < mean_saturation < 60 and 90 < mean_brightness < 140:
        return 'covered', 0.9

    # Empty tile: dark, very low variance
    if variance < 100 and 50 < mean_brightness < 100 and mean_saturation < 25:
        return 'empty', 0.9

    # Number 1: Blue
    if 105 < h_channel.mean() < 125 and mean_saturation > 70 and variance > 500:
        return 'number_1', 0.85

    # Number 2: Green
    if 60 < h_channel.mean() < 90 and mean_saturation > 70 and variance > 300:
        return 'number_2', 0.85

    # Number 3: Red
    h_mean = h_channel.mean()
    if ((h_mean < 15 or h_mean > 160) and mean_saturation > 70 and variance > 300):
        return 'number_3', 0.85

    # Number 4: Dark Blue
    if 110 < h_channel.mean() < 125 and 30 < mean_saturation < 80 and mean_brightness < 100:
        return 'number_4', 0.75

    # Flag: Red present
    red_mask1 = cv2.inRange(hsv, np.array([0, 80, 80]), np.array([10, 255, 255]))
    red_mask2 = cv2.inRange(hsv, np.array([160, 80, 80]), np.array([180, 255, 255]))
    red_percent = (np.count_nonzero(red_mask1) + np.count_nonzero(red_mask2)) / tile.size
    if red_percent > 0.12:
        return 'flagged', 0.8

    # Mine: Very dark pixels, high edge density
    dark_pixels = np.sum(gray < 40)
    dark_percent = dark_pixels / gray.size

    edges = cv2.Canny(gray, 30, 100)
    edge_density = np.count_nonzero(edges) / edges.size

    if dark_percent > 0.15 and edge_density > 0.08:
        return 'mine', 0.8

    return 'unknown', 0.0


def compile_profiles(all_samples):
    """Compile samples into profiles."""
    profiles = {}

    for label, samples in all_samples.items():
        if len(samples) < 5:
            print(f"Warning: Only {len(samples)} samples for {label}")
            continue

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
            'sample_count': len(samples)
        }

        print(f"\n{label.upper()}:")
        print(f"  RGB: {mean_rgb} ± {std_rgb}")
        print(f"  Range: {min_rgb} to {max_rgb}")
        print(f"  HSV: ({mean_hsv[0]:.1f}, {mean_hsv[1]:.1f}, {mean_hsv[2]:.1f})")
        print(f"  Variance: {mean_variance:.1f} ± {std_variance:.1f}")
        print(f"  Samples: {len(samples)}")

    return profiles


def main():
    print("Detailed Screenshot Analysis")
    print("="*60)

    all_samples = auto_detect_tiles()

    print("\n" + "="*60)
    print("COLOR PROFILES")
    print("="*60)

    profiles = compile_profiles(all_samples)

    # Save
    output_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\color_profiles_detailed.json")
    with open(output_path, 'w') as f:
        json.dump(profiles, f, indent=2)

    print(f"\nProfiles saved to: {output_path}")

    return profiles


if __name__ == "__main__":
    main()
