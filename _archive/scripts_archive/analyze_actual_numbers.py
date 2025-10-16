"""
Analyze what numbers are actually present in the screenshot.

We'll sample different colored tiles and see what they are.
"""

import cv2
import numpy as np
from pathlib import Path
from vision.board_detector import BoardDetector
from vision.tile_classifier import TileClassifier

# Load screenshot
screenshot_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\board_capture_20251013_200937\00_original.png")
image = cv2.imread(str(screenshot_path))

# Detect grid
from PIL import Image
pil_image = Image.open(screenshot_path)
detector = BoardDetector()
grid_info = detector.detect_grid(pil_image)

# Initialize classifier
classifier = TileClassifier(
    use_ocr=True,
    prefer_ocr=True,
    ocr_confidence_threshold=0.4,
    use_color_calibration=True
)

print("Analyzing colored number tiles...\n")

# Group tiles by color characteristics
color_groups = {}

for row in range(grid_info.rows):
    for col in range(grid_info.cols):
        x, y = grid_info.tile_positions[row, col]
        tile_w, tile_h = grid_info.tile_size

        # Extract tile
        margin = 2
        x1 = max(0, x - tile_w // 2 + margin)
        y1 = max(0, y - tile_h // 2 + margin)
        x2 = min(image.shape[1], x + tile_w // 2 - margin)
        y2 = min(image.shape[0], y + tile_h // 2 - margin)

        tile_img = image[y1:y2, x1:x2]

        if tile_img.size == 0:
            continue

        # Classify tile
        result = classifier.classify_tile(tile_img)

        # Skip mines, flags, and empty tiles
        if result.state.value != 'uncovered' or result.value <= 0:
            continue

        # Get color info
        mean_bgr = cv2.mean(tile_img)[:3]
        mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

        hsv = cv2.cvtColor(tile_img, cv2.COLOR_BGR2HSV)
        mean_hue = int(np.mean(hsv[:, :, 0]))
        mean_sat = int(np.mean(hsv[:, :, 1]))
        mean_val = int(np.mean(hsv[:, :, 2]))

        # Group by detected number
        if result.value not in color_groups:
            color_groups[result.value] = []

        color_groups[result.value].append({
            'pos': (row, col),
            'rgb': mean_rgb,
            'hsv': (mean_hue, mean_sat, mean_val),
            'image': tile_img.copy()
        })

# Print summary
print("=" * 80)
print("NUMBER TILES FOUND:")
print("=" * 80)

for number in sorted(color_groups.keys()):
    samples = color_groups[number]
    print(f"\nNumber {number}: {len(samples)} tiles found")

    # Calculate average color
    avg_rgb = np.mean([s['rgb'] for s in samples], axis=0).astype(int)
    avg_hsv = np.mean([s['hsv'] for s in samples], axis=0).astype(int)

    print(f"  Average RGB: ({avg_rgb[0]}, {avg_rgb[1]}, {avg_rgb[2]})")
    print(f"  Average HSV: ({avg_hsv[0]}, {avg_hsv[1]}, {avg_hsv[2]})")

    # Save a few samples
    output_dir = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\number_samples")
    output_dir.mkdir(exist_ok=True)

    for i, sample in enumerate(samples[:3]):  # Save first 3 samples
        filename = f"number_{number}_sample_{i}_pos_{sample['pos'][0]}_{sample['pos'][1]}.png"
        cv2.imwrite(str(output_dir / filename), sample['image'])

    print(f"  Samples saved: number_{number}_sample_*.png")

print("\n" + "=" * 80)
print("CONCLUSION:")
print("=" * 80)
print("""
Based on this Minesweeper variant, the numbers present are:
- 1 (Blue)
- 2 (Green)
- Maybe 3 or higher numbers?

Flags are the RED tiles (not numbers).
Mines are the BLACK star/bomb symbols.
""")
