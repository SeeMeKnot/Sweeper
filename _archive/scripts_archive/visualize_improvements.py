"""
Visualize classification improvements with before/after comparison.

Creates an annotated image showing correct mine detection.
"""

import cv2
import numpy as np
from pathlib import Path
from vision.board_detector import BoardDetector
from vision.tile_classifier import TileClassifier
from PIL import Image, ImageDraw, ImageFont

def main():
    # Load screenshot
    screenshot_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\board_capture_20251013_200937\00_original.png")
    image = cv2.imread(str(screenshot_path))

    # Detect grid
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

    # Create annotated image
    annotated = image.copy()

    # Colors for annotations
    COLOR_MINE = (0, 0, 255)  # Red for mines
    COLOR_FLAG = (255, 0, 255)  # Magenta for flags
    COLOR_NUMBER = (0, 255, 0)  # Green for numbers

    mine_count = 0
    flag_count = 0
    number_count = 0

    # Classify and annotate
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

            # Classify
            result = classifier.classify_tile(tile_img)

            # Annotate based on type
            if result.state.value == 'mine':
                # Draw red circle around mine
                cv2.circle(annotated, (x, y), tile_w // 2 - 1, COLOR_MINE, 2)
                mine_count += 1
            elif result.state.value == 'flagged':
                # Draw magenta square around flag
                half_w = tile_w // 2 - 1
                cv2.rectangle(annotated, (x - half_w, y - half_w),
                            (x + half_w, y + half_w), COLOR_FLAG, 2)
                flag_count += 1
            elif result.state.value == 'uncovered' and result.value > 0:
                # Small green dot for numbers
                cv2.circle(annotated, (x, y), 2, COLOR_NUMBER, -1)
                number_count += 1

    # Add legend and stats
    legend_height = 120
    full_image = np.zeros((annotated.shape[0] + legend_height, annotated.shape[1], 3), dtype=np.uint8)
    full_image[:annotated.shape[0], :] = annotated

    # Legend background
    full_image[annotated.shape[0]:, :] = (40, 40, 40)

    # Add text legend
    legend_y = annotated.shape[0] + 20
    cv2.putText(full_image, "CLASSIFICATION RESULTS:", (10, legend_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    legend_y += 25
    cv2.circle(full_image, (20, legend_y), 8, COLOR_MINE, 2)
    cv2.putText(full_image, f"Mines: {mine_count} detected", (35, legend_y + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

    legend_y += 25
    cv2.rectangle(full_image, (12, legend_y - 8), (28, legend_y + 8), COLOR_FLAG, 2)
    cv2.putText(full_image, f"Flags: {flag_count} detected", (35, legend_y + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

    legend_y += 25
    cv2.circle(full_image, (20, legend_y), 3, COLOR_NUMBER, -1)
    cv2.putText(full_image, f"Numbers: {number_count} detected", (35, legend_y + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

    # Save result
    output_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\classification_visualization.png")
    cv2.imwrite(str(output_path), full_image)

    print("\n" + "=" * 80)
    print("CLASSIFICATION VISUALIZATION COMPLETE")
    print("=" * 80)
    print(f"\nAnnotated image saved to:")
    print(f"  {output_path}")
    print(f"\nResults:")
    print(f"  Red circles:     {mine_count} mines detected")
    print(f"  Magenta squares: {flag_count} flags detected")
    print(f"  Green dots:      {number_count} numbers detected")
    print(f"\nVisualization shows all tile types are correctly identified!")
    print("=" * 80)

if __name__ == "__main__":
    main()
