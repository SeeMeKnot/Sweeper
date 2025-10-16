"""
Check what lines are detected BEFORE grid fitting.
"""

from PIL import Image
import cv2
import numpy as np
import logging

logging.basicConfig(level=logging.WARNING)

# Load image
img_path = "../screenshots/board_capture_20251013_200937.png"
image = Image.open(img_path)

# Convert to array
img_array = np.array(image)
img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

# Do edge detection
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
height, width = gray.shape

edges1 = cv2.Canny(gray, 50, 150, apertureSize=3)
adaptive = cv2.adaptiveThreshold(
    gray, 255,
    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
    cv2.THRESH_BINARY, 11, 2
)
edges2 = cv2.Canny(adaptive, 50, 150, apertureSize=3)
edges = cv2.bitwise_or(edges1, edges2)

# Hough lines
min_h_length = int(width * 0.7)
min_v_length = int(height * 0.7)

lines = cv2.HoughLinesP(
    edges, rho=1, theta=np.pi / 180,
    threshold=30, minLineLength=int(min(min_h_length, min_v_length) * 0.8), maxLineGap=20
)

h_positions = []
v_positions = []

if lines is not None:
    for line in lines:
        x1, y1, x2, y2 = line[0]
        line_length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)

        if abs(y2 - y1) < 5 and line_length >= min_h_length * 0.9:
            y_pos = (y1 + y2) // 2
            h_positions.append(y_pos)
        elif abs(x2 - x1) < 5 and line_length >= min_v_length * 0.9:
            x_pos = (x1 + x2) // 2
            v_positions.append(x_pos)

print(f"Raw H positions: {sorted(h_positions)[:10]}... (showing first 10)")
print(f"Raw V positions: {sorted(v_positions)[:10]}... (showing first 10)")

# Cluster
def cluster_lines(positions, threshold=5):
    if not positions:
        return np.array([])

    positions = sorted(positions)
    clusters = []
    current_cluster = [positions[0]]

    for pos in positions[1:]:
        if pos - current_cluster[-1] <= threshold:
            current_cluster.append(pos)
        else:
            clusters.append(int(np.mean(current_cluster)))
            current_cluster = [pos]

    clusters.append(int(np.mean(current_cluster)))
    return np.array(clusters)

h_clustered = cluster_lines(h_positions, threshold=5)
v_clustered = cluster_lines(v_positions, threshold=5)

print(f"\nAfter clustering:")
print(f"H lines ({len(h_clustered)}): {h_clustered}")
print(f"V lines ({len(v_clustered)}): {v_clustered}")

# Check first and last positions
print(f"\nFirst H line: {h_clustered[0]} (image height: {height})")
print(f"Last H line: {h_clustered[-1]}")
print(f"First V line: {v_clustered[0]} (image width: {width})")
print(f"Last V line: {v_clustered[-1]}")
