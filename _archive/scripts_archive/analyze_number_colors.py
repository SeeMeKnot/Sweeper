"""
Diagnostic script to analyze RGB/HSV values of each number type.
This will help us understand why only "2" is being recognized.
"""

import cv2
import numpy as np
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def analyze_tile_colors(image_path: str):
    """Analyze color values of all visible numbers in the board."""

    # Load the board image
    img = cv2.imread(image_path)
    if img is None:
        logger.error(f"Failed to load image: {image_path}")
        return

    logger.info(f"Analyzing board: {image_path}")
    logger.info(f"Image size: {img.shape}")

    # Manually define regions for each number type
    # These are approximate - you'll need to adjust based on actual tile positions
    # Format: (x, y, width, height, expected_number)

    # Based on the board screenshots, let's sample some tiles
    # You can click on the tiles in the image to get exact coordinates

    sample_regions = {
        # Number 1 samples (blue)
        1: [(60, 130, 20, 20), (30, 170, 20, 20), (30, 210, 20, 20)],
        # Number 2 samples (green)
        2: [(30, 130, 20, 20), (70, 130, 20, 20), (100, 130, 20, 20)],
        # Number 3 samples (red/purple)
        3: [(10, 130, 20, 20), (10, 170, 20, 20), (10, 210, 20, 20)],
        # Number 4 samples (dark blue)
        4: [(150, 150, 20, 20)],  # If you have a 4 visible
    }

    results = {}

    for number, regions in sample_regions.items():
        rgb_values = []
        hsv_values = []
        gray_values = []
        variance_values = []

        for x, y, w, h in regions:
            # Extract tile region
            if y + h > img.shape[0] or x + w > img.shape[1]:
                continue

            tile = img[y:y+h, x:x+w]

            if tile.size == 0:
                continue

            # Calculate RGB (mean)
            mean_bgr = cv2.mean(tile)[:3]
            mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])
            rgb_values.append(mean_rgb)

            # Calculate HSV (mean)
            hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)
            mean_hsv = cv2.mean(hsv)[:3]
            hsv_values.append(mean_hsv)

            # Calculate gray and variance
            gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
            mean_gray = np.mean(gray)
            variance = np.var(gray)
            gray_values.append(mean_gray)
            variance_values.append(variance)

        if rgb_values:
            # Calculate statistics
            rgb_array = np.array(rgb_values)
            hsv_array = np.array(hsv_values)

            results[number] = {
                'rgb_mean': np.mean(rgb_array, axis=0),
                'rgb_std': np.std(rgb_array, axis=0),
                'rgb_min': np.min(rgb_array, axis=0),
                'rgb_max': np.max(rgb_array, axis=0),
                'hsv_mean': np.mean(hsv_array, axis=0),
                'hsv_std': np.std(hsv_array, axis=0),
                'hsv_min': np.min(hsv_array, axis=0),
                'hsv_max': np.max(hsv_array, axis=0),
                'gray_mean': np.mean(gray_values),
                'variance_mean': np.mean(variance_values),
                'sample_count': len(rgb_values)
            }

    # Print results
    print("\n" + "="*80)
    print("NUMBER COLOR ANALYSIS")
    print("="*80)

    for number in sorted(results.keys()):
        data = results[number]
        print(f"\n{'='*40}")
        print(f"NUMBER {number} ({data['sample_count']} samples)")
        print(f"{'='*40}")
        print(f"RGB Mean:     [{data['rgb_mean'][0]:.1f}, {data['rgb_mean'][1]:.1f}, {data['rgb_mean'][2]:.1f}]")
        print(f"RGB Std:      [{data['rgb_std'][0]:.1f}, {data['rgb_std'][1]:.1f}, {data['rgb_std'][2]:.1f}]")
        print(f"RGB Range:    [{data['rgb_min'][0]:.0f}-{data['rgb_max'][0]:.0f}, "
              f"{data['rgb_min'][1]:.0f}-{data['rgb_max'][1]:.0f}, "
              f"{data['rgb_min'][2]:.0f}-{data['rgb_max'][2]:.0f}]")
        print(f"\nHSV Mean:     [H:{data['hsv_mean'][0]:.1f}, S:{data['hsv_mean'][1]:.1f}, V:{data['hsv_mean'][2]:.1f}]")
        print(f"HSV Std:      [H:{data['hsv_std'][0]:.1f}, S:{data['hsv_std'][1]:.1f}, V:{data['hsv_std'][2]:.1f}]")
        print(f"HSV Range:    [H:{data['hsv_min'][0]:.0f}-{data['hsv_max'][0]:.0f}, "
              f"S:{data['hsv_min'][1]:.0f}-{data['hsv_max'][1]:.0f}, "
              f"V:{data['hsv_min'][2]:.0f}-{data['hsv_max'][2]:.0f}]")
        print(f"\nGray Mean:    {data['gray_mean']:.1f}")
        print(f"Variance:     {data['variance_mean']:.1f}")

        # Generate suggested HSV range (mean ± 2*std with padding)
        h_min = max(0, data['hsv_mean'][0] - 2*data['hsv_std'][0] - 10)
        h_max = min(180, data['hsv_mean'][0] + 2*data['hsv_std'][0] + 10)
        s_min = max(0, data['hsv_mean'][1] - 2*data['hsv_std'][1] - 20)
        s_max = min(255, data['hsv_mean'][1] + 2*data['hsv_std'][1] + 20)
        v_min = max(0, data['hsv_mean'][2] - 2*data['hsv_std'][2] - 20)
        v_max = min(255, data['hsv_mean'][2] + 2*data['hsv_std'][2] + 20)

        print(f"\nSUGGESTED HSV RANGE (with padding):")
        print(f"  {number}: ([{h_min:.0f}, {s_min:.0f}, {v_min:.0f}], "
              f"[{h_max:.0f}, {s_max:.0f}, {v_max:.0f}], "
              f"np.array([{data['rgb_mean'][0]:.0f}, {data['rgb_mean'][1]:.0f}, {data['rgb_mean'][2]:.0f}]))")

    print("\n" + "="*80)
    print("CURRENT RANGES IN CODE (for comparison):")
    print("="*80)
    current_ranges = {
        1: ([78, 56, 80], [115, 96, 150], [81, 108, 107]),
        2: ([76, 48, 70], [111, 95, 145], [74, 101, 94]),
        3: ([94, 46, 80], [154, 73, 140], [91, 91, 100]),
        4: ([105, 46, 88], [105, 46, 88], [72, 80, 88]),  # BROKEN!
    }

    for num, (lower, upper, rgb) in current_ranges.items():
        print(f"{num}: HSV[{lower[0]}-{upper[0]}, {lower[1]}-{upper[1]}, {lower[2]}-{upper[2]}]  RGB{rgb}")

    print("\n" + "="*80)


if __name__ == "__main__":
    # Find most recent screenshot
    screenshots_dir = Path("C:/Users/tanea/Desktop/1m/Sweeper/screenshots")

    if screenshots_dir.exists():
        screenshots = sorted(screenshots_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
        if screenshots:
            latest = str(screenshots[0])
            logger.info(f"Analyzing: {latest}")
            analyze_tile_colors(latest)
        else:
            logger.error("No screenshots found")
    else:
        logger.error(f"Screenshots directory not found: {screenshots_dir}")
