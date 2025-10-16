"""
Debug script to analyze a single image in detail.
"""

from PIL import Image
import cv2
import numpy as np
from vision.board_detector import BoardDetector
import logging

logging.basicConfig(level=logging.DEBUG)

# Load image
img_path = "../screenshots/board_capture_20251013_200937.png"
image = Image.open(img_path)

# Convert to array
img_array = np.array(image)
img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

# Run detection
detector = BoardDetector()

# Call find_grid_lines to see raw detected lines
h_lines, v_lines = detector.find_grid_lines(img_bgr)

print(f"\n{'='*80}")
print(f"Raw detected lines AFTER clustering and fitting:")
print(f"{'='*80}")
print(f"Horizontal lines ({len(h_lines)}): {h_lines}")
print(f"Vertical lines ({len(v_lines)}): {v_lines}")

# Calculate spacings
if len(h_lines) > 1:
    h_gaps = np.diff(h_lines)
    print(f"\nHorizontal gaps: {h_gaps}")
    print(f"Mean: {np.mean(h_gaps):.2f}, Median: {np.median(h_gaps):.2f}, Std: {np.std(h_gaps):.2f}")

if len(v_lines) > 1:
    v_gaps = np.diff(v_lines)
    print(f"\nVertical gaps: {v_gaps}")
    print(f"Mean: {np.mean(v_gaps):.2f}, Median: {np.median(v_gaps):.2f}, Std: {np.std(v_gaps):.2f}")

# Check image dimensions
print(f"\nImage dimensions: {img_bgr.shape[1]}w x {img_bgr.shape[0]}h")
print(f"First H line: {h_lines[0]}, Last H line: {h_lines[-1]}")
print(f"First V line: {v_lines[0]}, Last V line: {v_lines[-1]}")

# Expected for 16x16
expected_h_lines = 17
expected_v_lines = 17
print(f"\nExpected for 16x16: {expected_h_lines} horizontal, {expected_v_lines} vertical")
print(f"Missing: {expected_h_lines - len(h_lines)} horizontal, {expected_v_lines - len(v_lines)} vertical")
