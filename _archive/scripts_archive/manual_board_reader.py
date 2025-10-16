"""
Manual board reader - extract 16x30 grid from screenshot.
"""
import cv2
import numpy as np
from PIL import Image
import sys

def classify_tile_detailed(tile_img):
    """Classify tile with detailed RGB analysis."""
    # Get mean BGR color
    mean_bgr = cv2.mean(tile_img)[:3]
    mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])
    r, g, b = mean_rgb

    # Convert to grayscale
    gray = cv2.cvtColor(tile_img, cv2.COLOR_BGR2GRAY)
    mean_gray = np.mean(gray)
    variance = np.var(gray)

    # Covered tile: RGB ~(76, 84, 92), low variance
    if 72 < r < 82 and 80 < g < 95 and 88 < b < 105:
        if variance < 150:
            return '#'

    # Empty tile: RGB ~(56, 64, 72)
    if 50 < r < 62 and 60 < g < 70 and 68 < b < 78:
        return '.'

    # Very dark (mine): mean_gray < 60
    if mean_gray < 60:
        return 'M'

    # Textured tiles (numbers)
    if variance > 50:
        # Number 1 (blue): R [80-87], G [114-124], B [140-154]
        if 78 <= r <= 90 and 110 <= g <= 130 and 135 <= b <= 160:
            return '1'

        # Number 2 (green): R [78-82], G [126-139], B [86-89]
        if 76 <= r <= 84 and 124 <= g <= 145 and 84 <= b <= 92:
            return '2'

        # Number 3 (red): R [128-155], G [83-91], B [95-103]
        if 125 <= r <= 160 and 80 <= g <= 95 and 92 <= b <= 108:
            return '3'

        # Number 4 (purple/pink): R [146-171], G [99-109], B [162-188]
        if 140 <= r <= 175 and 95 <= g <= 115 and 155 <= b <= 195:
            return '4'

        # Number 5 (brown/dark red): Check various ranges
        if 85 <= r <= 110 and 50 <= g <= 75 and 40 <= b <= 75:
            return '5'

        # Number 6 (cyan): R [60-80], G [100-120], B [100-120]
        if 60 <= r <= 80 and 100 <= g <= 120 and 100 <= b <= 120:
            return '6'

        # Number 7 (dark): R [60-75], G [70-85], B [75-90]
        if 60 <= r <= 75 and 70 <= g <= 85 and 75 <= b <= 90:
            return '7'

        # Number 8 (gray): R [60-70], G [70-80], B [78-88]
        if 60 <= r <= 70 and 70 <= g <= 80 and 78 <= b <= 88:
            return '8'

    # Unknown
    return f'?'


def main():
    img_path = r'C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251016_032123.png'

    # Read image
    img = Image.open(img_path)
    img_array = np.array(img)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

    height, width = img_bgr.shape[:2]

    # Grid dimensions
    rows = 16
    cols = 30

    # Calculate tile size
    tile_height = height // rows
    tile_width = width // cols

    print(f"Image: {width}x{height}")
    print(f"Grid: {rows}x{cols}")
    print(f"Tile size: {tile_width}x{tile_height}")
    print()
    print("Board Layout (16 rows x 30 cols):")
    print()

    # Header
    header = "     "
    for i in range(1, cols + 1):
        header += f"{i%10}"
    print(header)
    print("    " + "-" * (cols + 2))

    # Scan grid
    board = []
    for row in range(rows):
        row_data = []
        row_str = f"{row+1:2d} | "

        for col in range(cols):
            # Calculate tile boundaries with small margin
            margin = 2
            x1 = col * tile_width + margin
            y1 = row * tile_height + margin
            x2 = (col + 1) * tile_width - margin
            y2 = (row + 1) * tile_height - margin

            # Ensure within bounds
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(width, x2)
            y2 = min(height, y2)

            # Extract tile
            tile = img_bgr[y1:y2, x1:x2]

            # Classify
            result = classify_tile_detailed(tile)
            row_data.append(result)
            row_str += result

        board.append(row_data)
        print(row_str)

    print()

    # Statistics
    tile_counts = {}
    for row in board:
        for tile in row:
            tile_counts[tile] = tile_counts.get(tile, 0) + 1

    print("Tile Counts:")
    for tile in sorted(tile_counts.keys()):
        count = tile_counts[tile]
        label = {
            '1': 'Number 1 (blue)',
            '2': 'Number 2 (green)',
            '3': 'Number 3 (red)',
            '4': 'Number 4 (purple)',
            '5': 'Number 5 (brown)',
            '#': 'Covered',
            '.': 'Empty',
            '?': 'Unknown'
        }.get(tile, tile)
        print(f"  {tile}: {count:3d} - {label}")


if __name__ == "__main__":
    main()
