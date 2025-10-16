"""
Visual tile sampling tool with annotated output.
Creates marked screenshots showing sampled regions.
"""

import cv2
import numpy as np
from pathlib import Path


def create_grid_overlay(img_path, output_path):
    """Create an image with grid overlay and tile classification."""
    img = cv2.imread(str(img_path))
    if img is None:
        return

    h, w = img.shape[:2]
    tile_size = 16

    # Create copy for annotations
    annotated = img.copy()

    # Draw grid
    for x in range(0, w, tile_size):
        cv2.line(annotated, (x, 0), (x, h), (0, 255, 0), 1)
    for y in range(0, h, tile_size):
        cv2.line(annotated, (0, y), (w, y), (0, 255, 0), 1)

    # Sample and classify each tile
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.3
    font_thickness = 1

    for row in range(0, h - tile_size, tile_size):
        for col in range(0, w - tile_size, tile_size):
            tile = img[row:row+tile_size, col:col+tile_size]

            if tile.shape[0] < tile_size or tile.shape[1] < tile_size:
                continue

            # Get tile characteristics
            gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)

            variance = np.var(gray)
            mean_brightness = np.mean(gray)
            mean_saturation = np.mean(hsv[:, :, 1])

            # Sample center color
            center = tile[tile_size//2-2:tile_size//2+2, tile_size//2-2:tile_size//2+2]
            mean_bgr = cv2.mean(center)[:3]
            rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

            # Classify
            label = classify_visual(tile, variance, mean_brightness, mean_saturation)

            # Draw small dot at center
            center_x = col + tile_size // 2
            center_y = row + tile_size // 2

            # Color code by type
            color_map = {
                'covered': (200, 200, 200),  # Light gray
                'empty': (50, 50, 50),  # Dark gray
                'number_1': (255, 0, 0),  # Blue
                'number_2': (0, 255, 0),  # Green
                'number_3': (0, 0, 255),  # Red
                'mine': (0, 0, 0),  # Black
                'flagged': (255, 0, 255),  # Magenta
                'unknown': (128, 128, 128)  # Gray
            }

            color = color_map.get(label, (128, 128, 128))
            cv2.circle(annotated, (center_x, center_y), 2, color, -1)

    cv2.imwrite(str(output_path), annotated)
    print(f"Annotated image saved to: {output_path}")


def classify_visual(tile, variance, mean_brightness, mean_saturation):
    """Classify tile based on visual features."""
    gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)
    h_channel = hsv[:, :, 0]
    h_mean = h_channel.mean()

    # Covered: 3D look, medium variance, grayish
    if 400 < variance < 1200 and 20 < mean_saturation < 70 and 85 < mean_brightness < 130:
        return 'covered'

    # Empty: dark, low variance
    if variance < 150 and 50 < mean_brightness < 100 and mean_saturation < 35:
        return 'empty'

    # Number 1: Blue (H~110-120)
    if 105 < h_mean < 125 and mean_saturation > 75 and variance > 800:
        return 'number_1'

    # Number 2: Green (H~70-90)
    if 65 < h_mean < 95 and mean_saturation > 75 and variance > 500:
        return 'number_2'

    # Number 3: Red (H<15 or H>165)
    if ((h_mean < 15 or h_mean > 165) and mean_saturation > 75 and variance > 500):
        return 'number_3'

    # Mine: very dark pixels
    dark_percent = np.sum(gray < 40) / gray.size
    if dark_percent > 0.15:
        return 'mine'

    # Flagged: red present
    red_mask1 = cv2.inRange(hsv, np.array([0, 80, 80]), np.array([10, 255, 255]))
    red_mask2 = cv2.inRange(hsv, np.array([165, 80, 80]), np.array([180, 255, 255]))
    red_percent = (np.count_nonzero(red_mask1) + np.count_nonzero(red_mask2)) / tile.size
    if red_percent > 0.12:
        return 'flagged'

    return 'unknown'


def extract_detailed_samples():
    """Extract samples with visual verification."""
    screenshot_dir = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots")
    screenshots = sorted(screenshot_dir.glob("*.png"))

    all_samples = {}

    for img_path in screenshots[:2]:  # First two screenshots
        print(f"\nAnalyzing: {img_path.name}")

        # Create annotated version
        output_name = f"annotated_{img_path.name}"
        output_path = screenshot_dir / output_name
        create_grid_overlay(img_path, output_path)

        # Extract samples
        img = cv2.imread(str(img_path))
        h, w = img.shape[:2]
        tile_size = 16

        for row in range(0, h - tile_size, tile_size):
            for col in range(0, w - tile_size, tile_size):
                tile = img[row:row+tile_size, col:col+tile_size]

                if tile.shape[0] < tile_size or tile.shape[1] < tile_size:
                    continue

                gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
                hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)

                variance = np.var(gray)
                mean_brightness = np.mean(gray)
                mean_saturation = np.mean(hsv[:, :, 1])

                label = classify_visual(tile, variance, mean_brightness, mean_saturation)

                if label != 'unknown':
                    # Sample center
                    center = tile[6:10, 6:10]
                    if center.size > 0:
                        mean_bgr = cv2.mean(center)[:3]
                        rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

                        center_hsv = cv2.cvtColor(center, cv2.COLOR_BGR2HSV)
                        mean_hsv = tuple(cv2.mean(center_hsv)[:3])

                        if label not in all_samples:
                            all_samples[label] = []

                        all_samples[label].append({
                            'rgb': rgb,
                            'hsv': mean_hsv,
                            'variance': float(variance),
                            'saturation': float(mean_saturation),
                            'brightness': float(mean_brightness)
                        })

    # Print statistics
    print("\n" + "="*60)
    print("EXTRACTED SAMPLES")
    print("="*60)

    for label, samples in sorted(all_samples.items()):
        if len(samples) < 3:
            continue

        rgb_values = np.array([s['rgb'] for s in samples])
        mean_rgb = tuple(np.mean(rgb_values, axis=0).astype(int).tolist())
        std_rgb = tuple(np.std(rgb_values, axis=0).astype(int).tolist())

        # Show unique RGB values (first 10)
        unique_rgbs = list(set([s['rgb'] for s in samples]))[:10]

        variances = [s['variance'] for s in samples]
        mean_var = np.mean(variances)

        print(f"\n{label.upper()}:")
        print(f"  Samples: {len(samples)}")
        print(f"  Mean RGB: {mean_rgb} ± {std_rgb}")
        print(f"  Mean Variance: {mean_var:.1f}")
        print(f"  Sample RGBs: {unique_rgbs}")

    return all_samples


def main():
    extract_detailed_samples()


if __name__ == "__main__":
    main()
