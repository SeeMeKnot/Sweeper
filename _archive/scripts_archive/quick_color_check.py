"""
Quick color analysis - sample specific tiles from the board.
"""

import cv2
import numpy as np

# Load the board
img = cv2.imread(r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\board_capture_20251013_200937\00_original.png")

print("Board shape:", img.shape)
print("="*80)

# Manually sample tiles by clicking approximate centers
# Based on visual inspection of the board
samples = {
    1: [(140, 20), (220, 40), (240, 40), (280, 40), (280, 80), (280, 140), (180, 180)],  # Blue 1s
    2: [(200, 40), (200, 80), (200, 120), (160, 140), (220, 140), (260, 180), (220, 200)],  # Green 2s
    3: [(260, 40), (180, 120), (180, 220), (20, 220), (20, 260), (320, 300)],  # Red 3s
}

def sample_tile_at(img, x, y, size=10):
    """Sample a small region around a point."""
    h, w = img.shape[:2]
    x1 = max(0, x - size//2)
    y1 = max(0, y - size//2)
    x2 = min(w, x + size//2)
    y2 = min(h, y + size//2)

    tile = img[y1:y2, x1:x2]

    if tile.size == 0:
        return None

    # Calculate features
    mean_bgr = cv2.mean(tile)[:3]
    mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])

    hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)
    mean_hsv = cv2.mean(hsv)[:3]

    gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
    variance = np.var(gray)

    return {
        'rgb': mean_rgb,
        'hsv': mean_hsv,
        'variance': variance
    }

# Analyze each number
for number, positions in samples.items():
    rgb_vals = []
    hsv_vals = []
    var_vals = []

    for x, y in positions:
        result = sample_tile_at(img, x, y)
        if result:
            rgb_vals.append(result['rgb'])
            hsv_vals.append(result['hsv'])
            var_vals.append(result['variance'])

    if rgb_vals:
        rgb_array = np.array(rgb_vals)
        hsv_array = np.array(hsv_vals)

        rgb_mean = np.mean(rgb_array, axis=0)
        hsv_mean = np.mean(hsv_array, axis=0)
        hsv_min = np.min(hsv_array, axis=0)
        hsv_max = np.max(hsv_array, axis=0)
        var_mean = np.mean(var_vals)

        print(f"\nNUMBER {number} ({len(rgb_vals)} samples)")
        print(f"  RGB Mean:  [{rgb_mean[0]:.1f}, {rgb_mean[1]:.1f}, {rgb_mean[2]:.1f}]")
        print(f"  HSV Mean:  [H:{hsv_mean[0]:.1f}, S:{hsv_mean[1]:.1f}, V:{hsv_mean[2]:.1f}]")
        print(f"  HSV Range: [H:{hsv_min[0]:.1f}-{hsv_max[0]:.1f}, S:{hsv_min[1]:.1f}-{hsv_max[1]:.1f}, V:{hsv_min[2]:.1f}-{hsv_max[2]:.1f}]")
        print(f"  Variance:  {var_mean:.1f}")

        # Suggest a range with padding
        h_lower = max(0, hsv_min[0] - 15)
        h_upper = min(180, hsv_max[0] + 15)
        s_lower = max(0, hsv_min[1] - 30)
        s_upper = min(255, hsv_max[1] + 30)
        v_lower = max(0, hsv_min[2] - 30)
        v_upper = min(255, hsv_max[2] + 30)

        print(f"  SUGGESTED: ([{h_lower:.0f}, {s_lower:.0f}, {v_lower:.0f}], [{h_upper:.0f}, {s_upper:.0f}, {v_upper:.0f}], np.array([{rgb_mean[0]:.0f}, {rgb_mean[1]:.0f}, {rgb_mean[2]:.0f}]))")

print("\n" + "="*80)
print("CURRENT RANGES IN CODE:")
print("="*80)
current = {
    1: ([78, 56, 80], [115, 96, 150]),
    2: ([76, 48, 70], [111, 95, 145]),
    3: ([94, 46, 80], [154, 73, 140]),
    4: ([105, 46, 88], [105, 46, 88]),  # BROKEN!
}

for num, (lower, upper) in current.items():
    print(f"  {num}: [H:{lower[0]}-{upper[0]}, S:{lower[1]}-{upper[1]}, V:{lower[2]}-{upper[2]}]")

print("\n" + "="*80)
print("ISSUES IDENTIFIED:")
print("="*80)
print("1. Number 4 has ZERO range (lower == upper) - impossible to match!")
print("2. Variance threshold (>3000) may be too high for small tiles")
print("3. HSV ranges may not match actual tile colors")
print("4. Score threshold (>0.15) might need adjustment")
