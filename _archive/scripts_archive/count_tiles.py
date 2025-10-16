"""
Script to help manually verify tile count in screenshots.
"""

from PIL import Image
import sys

img_path = sys.argv[1] if len(sys.argv) > 1 else "../screenshots/board_capture_20251013_200937.png"
img = Image.open(img_path)

print(f"Image: {img_path}")
print(f"Size: {img.size[0]}w x {img.size[1]}h")

# Assuming roughly 24 pixel tiles
estimated_cols = img.size[0] / 24
estimated_rows = img.size[1] / 24

print(f"\nEstimated grid (assuming 24px tiles):")
print(f"Columns: {estimated_cols:.1f} (~{round(estimated_cols)})")
print(f"Rows: {estimated_rows:.1f} (~{round(estimated_rows)})")

# Check if 16x16
if round(estimated_cols) == 16 and round(estimated_rows) == 16:
    print("\nLikely 16x16 grid")
    actual_tile_w = img.size[0] / 16
    actual_tile_h = img.size[1] / 16
    print(f"Actual tile size would be: {actual_tile_w:.2f}w x {actual_tile_h:.2f}h")
