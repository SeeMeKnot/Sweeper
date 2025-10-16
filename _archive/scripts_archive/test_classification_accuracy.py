"""
Test tile classification accuracy on the latest screenshot.

This script:
1. Loads the most recent screenshot
2. Detects the grid
3. Classifies all tiles with detailed logging
4. Shows which classifications are wrong
5. Identifies patterns in errors
"""

import cv2
import numpy as np
from pathlib import Path
import logging
from vision.board_detector import BoardDetector
from vision.tile_classifier import TileClassifier, TileState

# Setup logging to see debug info
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    # Load the latest screenshot from debug_output
    screenshot_path = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\board_capture_20251013_200937\00_original.png")

    if not screenshot_path.exists():
        print(f"Screenshot not found: {screenshot_path}")
        return

    print(f"\nTesting classification on: {screenshot_path.name}")
    print("=" * 80)

    # Load image
    image = cv2.imread(str(screenshot_path))
    if image is None:
        print("Failed to load image")
        return

    print(f"Image size: {image.shape[1]}x{image.shape[0]}")

    # Detect grid
    from PIL import Image
    pil_image = Image.open(screenshot_path)
    detector = BoardDetector()
    grid_info = detector.detect_grid(pil_image)

    if grid_info is None:
        print("Grid detection failed!")
        return

    print(f"\nGrid: {grid_info.rows}x{grid_info.cols}")
    print(f"Tile size: {grid_info.tile_size[0]}x{grid_info.tile_size[1]} pixels")
    print()

    # Initialize classifier with OCR enabled and prefer_ocr=True
    print("Initializing classifier with OCR enabled (preferred)...")
    classifier = TileClassifier(
        use_ocr=True,
        prefer_ocr=True,
        ocr_confidence_threshold=0.4,  # Lower threshold to accept more OCR results
        use_color_calibration=True
    )

    # Classify all tiles
    print("\nClassifying tiles...\n")

    results = {}
    state_counts = {}
    method_counts = {}

    # Track tiles by visual inspection (we'll manually verify a few)
    sample_tiles = []

    for row in range(grid_info.rows):
        for col in range(grid_info.cols):
            x, y = grid_info.tile_positions[row, col]
            tile_w, tile_h = grid_info.tile_size

            # Extract tile (with small margin to avoid borders)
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

            # Store result
            key = f"({row},{col})"
            results[key] = result

            # Count by state
            state_key = result.state.value
            state_counts[state_key] = state_counts.get(state_key, 0) + 1

            # Count by method
            method_counts[result.method] = method_counts.get(result.method, 0) + 1

            # Print non-covered tiles and mines
            if result.state != TileState.COVERED:
                state_str = result.state.value
                value_str = str(result.value) if result.value >= 0 else ''

                print(f"{key}: {state_str:12s} value={value_str:1s} "
                      f"conf={result.confidence:.2f} method={result.method}")

                # Save first few samples for visual inspection
                if len(sample_tiles) < 10:
                    sample_tiles.append({
                        'pos': (row, col),
                        'image': tile_img.copy(),
                        'result': result
                    })

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)

    print("\nTile States:")
    for state, count in sorted(state_counts.items()):
        percentage = count / (grid_info.rows * grid_info.cols) * 100
        print(f"  {state:12s}: {count:3d} ({percentage:5.1f}%)")

    print("\nDetection Methods:")
    for method, count in sorted(method_counts.items()):
        percentage = count / (grid_info.rows * grid_info.cols) * 100
        print(f"  {method:12s}: {count:3d} ({percentage:5.1f}%)")

    # Analyze number distribution
    print("\nNumber Distribution:")
    for num in range(9):
        count = sum(1 for r in results.values()
                   if r.state == TileState.UNCOVERED and r.value == num)
        if count > 0:
            print(f"  Number {num}: {count}")

    # Count mines
    mine_count = sum(1 for r in results.values() if r.state == TileState.MINE)
    print(f"\nMines detected: {mine_count}")

    # Save sample tiles for visual inspection
    print("\n" + "=" * 80)
    print("SAMPLE TILES (visual inspection)")
    print("=" * 80)

    output_dir = Path(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\classification_samples")
    output_dir.mkdir(exist_ok=True)

    for i, sample in enumerate(sample_tiles):
        pos = sample['pos']
        tile_img = sample['image']
        result = sample['result']

        # Save tile image
        filename = f"tile_{pos[0]}_{pos[1]}_{result.state.value}_{result.value}.png"
        cv2.imwrite(str(output_dir / filename), tile_img)

        print(f"\nSample {i+1}: Position {pos}")
        print(f"  State: {result.state.value}, Value: {result.value}")
        print(f"  Confidence: {result.confidence:.2f}, Method: {result.method}")
        print(f"  Saved: {filename}")

        # Calculate features for debugging
        gray = cv2.cvtColor(tile_img, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(tile_img, cv2.COLOR_BGR2HSV)
        mean_bgr = cv2.mean(tile_img)[:3]
        mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))
        mean_sat = np.mean(hsv[:, :, 1])
        variance = np.var(gray)

        print(f"  RGB: {mean_rgb}")
        print(f"  Saturation: {mean_sat:.1f}")
        print(f"  Variance: {variance:.0f}")

    print(f"\nSample tiles saved to: {output_dir}")

    # Visual comparison report
    print("\n" + "=" * 80)
    print("VISUAL VERIFICATION GUIDE")
    print("=" * 80)
    print("""
Based on the screenshot, we should see:
- Many gray covered tiles (RGB ~71, 82, 87)
- Blue "1" tiles (RGB ~81, 108, 107)
- Green "2" tiles (RGB ~74, 101, 94)
- Red "3" tiles (RGB ~91, 91, 100)
- Black mine symbols (star/bomb icons)
- Some empty uncovered tiles

Check if the classification matches these expectations!
""")

if __name__ == "__main__":
    main()
