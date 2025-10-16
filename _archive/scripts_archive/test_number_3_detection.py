"""
Test detection of number 3 (red tiles).

Looking at the screenshot, there should be red "3" tiles that aren't being detected.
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

# Find tiles that look red (should be 3s)
print("Searching for red tiles (number 3)...\n")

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

        # Check if tile has red color (number 3)
        hsv = cv2.cvtColor(tile_img, cv2.COLOR_BGR2HSV)

        # Red color ranges
        lower_red1 = np.array([0, 80, 80])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 80, 80])
        upper_red2 = np.array([180, 255, 255])

        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(mask1, mask2)

        red_percentage = np.count_nonzero(red_mask) / red_mask.size

        # If tile has significant red pixels (but not a flag - flags have much more red)
        if 0.05 < red_percentage < 0.15:  # Number 3 has some red, but not as much as flags
            # Classify this tile
            result = classifier.classify_tile(tile_img)

            mean_bgr = cv2.mean(tile_img)[:3]
            mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

            print(f"Position ({row},{col}): Classified as {result.state.value} value={result.value}")
            print(f"  Red %: {red_percentage:.3f}")
            print(f"  RGB: {mean_rgb}")
            print(f"  Method: {result.method}, Confidence: {result.confidence:.2f}")

            # Save sample
            output_dir = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\red_tiles")
            output_dir.mkdir(exist_ok=True)
            cv2.imwrite(str(output_dir / f"tile_{row}_{col}_classified_as_{result.value}.png"), tile_img)
            print(f"  Saved to: red_tiles/tile_{row}_{col}_classified_as_{result.value}.png\n")

print("Done! Check the debug_output/red_tiles folder for samples.")
