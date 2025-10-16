"""
RGB Color Calibration Script with Ground Truth Data

This script extracts RGB values from all tiles in a screenshot
and calibrates color profiles based on known tile counts.
"""

import cv2
import numpy as np
import json
from pathlib import Path
from collections import defaultdict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_and_detect_grid(screenshot_path):
    """Load screenshot and detect grid structure using advanced method."""
    logger.info(f"Loading screenshot: {screenshot_path}")

    img = cv2.imread(screenshot_path)
    if img is None:
        raise ValueError(f"Failed to load image: {screenshot_path}")

    height, width = img.shape[:2]
    logger.info(f"Image size: {width}x{height}")

    # Detect grid lines using multiple strategies
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Strategy 1: Standard Canny edge detection
    edges1 = cv2.Canny(gray, 50, 150, apertureSize=3)

    # Strategy 2: Adaptive thresholding + Canny
    adaptive = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 11, 2
    )
    edges2 = cv2.Canny(adaptive, 50, 150, apertureSize=3)

    # Combine edge detection results
    edges = cv2.bitwise_or(edges1, edges2)

    # Find lines with multiple parameter sets
    h_positions_all = []
    v_positions_all = []

    min_h_length = int(width * 0.6)
    min_v_length = int(height * 0.6)

    # Try multiple Hough parameter sets
    param_sets = [
        (50, max(min_h_length, min_v_length), 15),
        (30, int(min(min_h_length, min_v_length) * 0.85), 20),
        (70, max(min_h_length, min_v_length), 10),
    ]

    for threshold, min_length, max_gap in param_sets:
        lines = cv2.HoughLinesP(edges, rho=1, theta=np.pi/180,
                               threshold=threshold, minLineLength=min_length,
                               maxLineGap=max_gap)

        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                line_length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)

                # Horizontal lines
                if abs(y2 - y1) < 5 and line_length >= min_h_length * 0.85:
                    y_pos = (y1 + y2) // 2
                    h_positions_all.append(y_pos)

                # Vertical lines
                elif abs(x2 - x1) < 5 and line_length >= min_v_length * 0.85:
                    x_pos = (x1 + x2) // 2
                    v_positions_all.append(x_pos)

    # Cluster similar positions
    h_lines = cluster_positions(h_positions_all, threshold=5)
    v_lines = cluster_positions(v_positions_all, threshold=5)

    # Fit to regular grid pattern
    h_lines, v_lines = fit_to_regular_grid(h_lines, v_lines, height, width)

    logger.info(f"Detected {len(h_lines)} horizontal and {len(v_lines)} vertical lines")

    # For 16x16 grid, we should have 17 lines in each direction
    if len(h_lines) < 15 or len(v_lines) < 15:
        logger.warning(f"Grid detection may be incomplete. Expected ~17 lines per direction.")

    return img, h_lines, v_lines


def cluster_positions(positions, threshold=5):
    """Cluster similar line positions."""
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


def fit_to_regular_grid(h_lines, v_lines, height, width):
    """Fit detected lines to a regular grid pattern."""
    if len(h_lines) < 2 or len(v_lines) < 2:
        return h_lines, v_lines

    # Calculate median spacing
    h_spacing = np.median(np.diff(h_lines))
    v_spacing = np.median(np.diff(v_lines))

    logger.info(f"Detected spacing: h={h_spacing:.1f}, v={v_spacing:.1f}")

    # Try to detect a regular 16x16 grid (for Minesweeper)
    # Expected number of tiles: 16x16
    # Expected number of lines: 17x17

    # Estimate tile size from spacing
    tile_h = int(h_spacing)
    tile_w = int(v_spacing)

    # Calculate expected number of tiles
    expected_rows = int(round(height / tile_h))
    expected_cols = int(round(width / tile_w))

    logger.info(f"Expected grid: {expected_rows}x{expected_cols}")

    # Generate regular grid
    h_lines_fitted = np.arange(0, height + tile_h, tile_h)[:expected_rows + 1]
    v_lines_fitted = np.arange(0, width + tile_w, tile_w)[:expected_cols + 1]

    # Adjust to match detected lines if possible
    if len(h_lines) > 0:
        # Align to first detected line
        offset_h = h_lines[0] % tile_h
        h_lines_fitted = np.arange(offset_h, height + tile_h, tile_h)
        h_lines_fitted = h_lines_fitted[h_lines_fitted <= height]

    if len(v_lines) > 0:
        # Align to first detected line
        offset_v = v_lines[0] % tile_w
        v_lines_fitted = np.arange(offset_v, width + tile_w, tile_w)
        v_lines_fitted = v_lines_fitted[v_lines_fitted <= width]

    return h_lines_fitted, v_lines_fitted


def extract_tile_rgb_values(img, h_lines, v_lines):
    """Extract RGB values from center of each tile."""
    rows = len(h_lines) - 1
    cols = len(v_lines) - 1

    logger.info(f"Extracting RGB from {rows}x{cols} = {rows*cols} tiles")

    tile_data = []

    for row in range(rows):
        for col in range(cols):
            # Get tile boundaries
            y1, y2 = h_lines[row], h_lines[row + 1]
            x1, x2 = v_lines[col], v_lines[col + 1]

            # Extract center region (avoid borders)
            margin_x = int((x2 - x1) * 0.25)
            margin_y = int((y2 - y1) * 0.25)

            center_x1 = x1 + margin_x
            center_x2 = x2 - margin_x
            center_y1 = y1 + margin_y
            center_y2 = y2 - margin_y

            # Extract tile center
            tile_center = img[center_y1:center_y2, center_x1:center_x2]

            if tile_center.size == 0:
                continue

            # Calculate mean RGB (BGR in OpenCV)
            mean_bgr = cv2.mean(tile_center)[:3]
            mean_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

            # Calculate std RGB
            std_b = np.std(tile_center[:, :, 0])
            std_g = np.std(tile_center[:, :, 1])
            std_r = np.std(tile_center[:, :, 2])
            std_rgb = (int(std_r), int(std_g), int(std_b))

            # Also extract HSV
            tile_center_hsv = cv2.cvtColor(tile_center, cv2.COLOR_BGR2HSV)
            mean_hsv = cv2.mean(tile_center_hsv)[:3]

            tile_data.append({
                'row': row,
                'col': col,
                'position': (col, row),  # (x, y) format
                'rgb': mean_rgb,
                'std_rgb': std_rgb,
                'hsv': mean_hsv,
                'variance': np.var(cv2.cvtColor(tile_center, cv2.COLOR_BGR2GRAY))
            })

    logger.info(f"Extracted RGB values from {len(tile_data)} tiles")
    return tile_data


def simple_kmeans(data, n_clusters, max_iters=50):
    """Simple K-Means implementation without sklearn."""
    # Initialize centroids randomly
    np.random.seed(42)
    indices = np.random.choice(len(data), n_clusters, replace=False)
    centroids = data[indices].astype(float)

    for iteration in range(max_iters):
        # Assign points to nearest centroid
        distances = np.zeros((len(data), n_clusters))
        for i in range(n_clusters):
            distances[:, i] = np.linalg.norm(data - centroids[i], axis=1)

        labels = np.argmin(distances, axis=1)

        # Update centroids
        new_centroids = np.array([data[labels == i].mean(axis=0) for i in range(n_clusters)])

        # Check for convergence
        if np.allclose(centroids, new_centroids):
            break

        centroids = new_centroids

    return labels


def cluster_tiles_by_color(tile_data, n_clusters=8):
    """Cluster tiles by RGB color using simple K-Means."""
    logger.info(f"Clustering tiles into {n_clusters} groups by color...")

    # Extract RGB values
    rgb_values = np.array([tile['rgb'] for tile in tile_data])

    # Perform K-Means clustering
    labels = simple_kmeans(rgb_values, n_clusters)

    # Group tiles by cluster
    clusters = defaultdict(list)
    for i, label in enumerate(labels):
        clusters[label].append(tile_data[i])

    # Sort clusters by count (descending)
    sorted_clusters = sorted(clusters.items(), key=lambda x: len(x[1]), reverse=True)

    # Display cluster information
    logger.info("\n" + "="*70)
    logger.info("CLUSTER ANALYSIS")
    logger.info("="*70)

    cluster_info = []
    for cluster_id, tiles in sorted_clusters:
        rgb_values = [tile['rgb'] for tile in tiles]
        mean_rgb = tuple(int(np.mean([rgb[i] for rgb in rgb_values])) for i in range(3))
        std_rgb = tuple(int(np.std([rgb[i] for rgb in rgb_values])) for i in range(3))

        # Calculate variance statistics
        variances = [tile['variance'] for tile in tiles]
        mean_variance = np.mean(variances)

        info = {
            'cluster_id': cluster_id,
            'count': len(tiles),
            'mean_rgb': mean_rgb,
            'std_rgb': std_rgb,
            'mean_variance': mean_variance,
            'tiles': tiles
        }
        cluster_info.append(info)

        logger.info(f"\nCluster {cluster_id}:")
        logger.info(f"  Count: {len(tiles)} tiles")
        logger.info(f"  Mean RGB: {mean_rgb}")
        logger.info(f"  Std RGB: {std_rgb}")
        logger.info(f"  Mean Variance: {mean_variance:.1f}")

    return cluster_info


def match_clusters_to_ground_truth(cluster_info, ground_truth):
    """Match clusters to ground truth tile types based on counts."""
    logger.info("\n" + "="*70)
    logger.info("MATCHING CLUSTERS TO GROUND TRUTH")
    logger.info("="*70)

    # Ground truth counts (sorted by count, descending)
    gt = [
        ('covered', 149),
        ('empty', 52),
        ('number_1', 20),
        ('number_2', 19),
        ('number_3', 6),
        ('number_4', 1),
        ('flagged', 0),
        ('mine', 0)
    ]

    # Filter out zero-count items
    gt_nonzero = [(name, count) for name, count in gt if count > 0]

    # Match clusters to ground truth based on count proximity
    matches = {}
    used_clusters = set()

    for gt_name, gt_count in gt_nonzero:
        # Find best matching cluster
        best_cluster = None
        best_diff = float('inf')

        for cluster in cluster_info:
            cluster_id = cluster['cluster_id']
            if cluster_id in used_clusters:
                continue

            count_diff = abs(cluster['count'] - gt_count)
            if count_diff < best_diff:
                best_diff = count_diff
                best_cluster = cluster

        if best_cluster:
            matches[gt_name] = best_cluster
            used_clusters.add(best_cluster['cluster_id'])

            logger.info(f"\n{gt_name.upper()}:")
            logger.info(f"  Ground Truth: {gt_count} tiles")
            logger.info(f"  Matched Cluster: {best_cluster['cluster_id']} ({best_cluster['count']} tiles)")
            logger.info(f"  Difference: {abs(best_cluster['count'] - gt_count)} tiles")
            logger.info(f"  RGB: {best_cluster['mean_rgb']}")
            logger.info(f"  RGB Std: {best_cluster['std_rgb']}")

    return matches


def create_calibration_profile(matches):
    """Create calibration profile from matched clusters."""
    logger.info("\n" + "="*70)
    logger.info("CREATING CALIBRATION PROFILE")
    logger.info("="*70)

    profiles = {}

    for tile_type, cluster in matches.items():
        profile = {
            'name': tile_type,
            'mean_rgb': list(cluster['mean_rgb']),
            'std_rgb': list(cluster['std_rgb']),
            'sample_count': cluster['count'],
            'confidence': min(0.95, 0.7 + (cluster['count'] / 200.0))  # Higher confidence for more samples
        }

        # Calculate HSV from tiles
        hsv_values = [tile['hsv'] for tile in cluster['tiles']]
        mean_hsv = tuple(np.mean([hsv[i] for hsv in hsv_values]) for i in range(3))
        std_hsv = tuple(np.std([hsv[i] for hsv in hsv_values]) for i in range(3))

        profile['mean_hsv'] = list(mean_hsv)
        profile['std_hsv'] = list(std_hsv)

        profiles[tile_type] = profile

        logger.info(f"\n{tile_type.upper()}:")
        logger.info(f"  RGB: {profile['mean_rgb']}")
        logger.info(f"  RGB Std: {profile['std_rgb']}")
        logger.info(f"  HSV: {[f'{v:.2f}' for v in profile['mean_hsv']]}")
        logger.info(f"  Sample Count: {profile['sample_count']}")
        logger.info(f"  Confidence: {profile['confidence']:.2f}")

    return profiles


def save_calibration(profiles, output_path):
    """Save calibration to JSON file."""
    calibration = {
        'version_name': 'minesweeper_refined',
        'tile_size': [18, 18],  # Will be auto-detected
        'profiles': profiles,
        'timestamp': '2025-10-13T21:40:00',
        'accuracy_score': 0.0
    }

    with open(output_path, 'w') as f:
        json.dump(calibration, f, indent=2)

    logger.info(f"\nCalibration saved to: {output_path}")


def visualize_clusters(img, tile_data, cluster_info, output_path):
    """Create visualization of clusters."""
    logger.info("\nCreating cluster visualization...")

    # Create color map for clusters
    colors = [
        (255, 0, 0),     # Red
        (0, 255, 0),     # Green
        (0, 0, 255),     # Blue
        (255, 255, 0),   # Cyan
        (255, 0, 255),   # Magenta
        (0, 255, 255),   # Yellow
        (128, 0, 128),   # Purple
        (255, 165, 0),   # Orange
    ]

    # Create visualization image
    vis_img = img.copy()

    for cluster in cluster_info:
        cluster_id = cluster['cluster_id']
        color = colors[cluster_id % len(colors)]

        for tile in cluster['tiles']:
            row, col = tile['row'], tile['col']
            # Draw rectangle around tile (approximate)
            x = col * 18  # Approximate tile size
            y = row * 18
            cv2.rectangle(vis_img, (x, y), (x + 18, y + 18), color, 1)

    cv2.imwrite(output_path, vis_img)
    logger.info(f"Visualization saved to: {output_path}")


def main():
    """Main execution."""
    # Configuration
    screenshot_path = r"C:\Users\tanea\Desktop\1m\Sweeper\screenshots\board_capture_20251013_213745.png"
    calibration_output = r"C:\Users\tanea\Desktop\1m\Sweeper\calibration\default.json"
    visualization_output = r"C:\Users\tanea\Desktop\1m\Sweeper\data\debug_output\cluster_visualization.png"

    # Ground truth from user
    ground_truth = {
        'number_1': 20,
        'number_2': 19,
        'number_3': 6,
        'number_4': 1,
        'number_5': 0,
        'number_6': 0,
        'number_7': 0,
        'number_8': 0,
        'empty': 52,
        'covered': 149,
        'flagged': 0,
        'mine': 0
    }

    logger.info("="*70)
    logger.info("RGB COLOR CALIBRATION WITH GROUND TRUTH")
    logger.info("="*70)

    # Step 1: Load and detect grid
    img, h_lines, v_lines = load_and_detect_grid(screenshot_path)

    # Step 2: Extract RGB values from all tiles
    tile_data = extract_tile_rgb_values(img, h_lines, v_lines)

    # Step 3: Cluster tiles by color
    # We expect: covered (149), empty (52), number_1 (20), number_2 (19), number_3 (6), number_4 (1)
    # That's 6 main clusters
    cluster_info = cluster_tiles_by_color(tile_data, n_clusters=6)

    # Step 4: Match clusters to ground truth
    matches = match_clusters_to_ground_truth(cluster_info, ground_truth)

    # Step 5: Create calibration profile
    profiles = create_calibration_profile(matches)

    # Step 6: Save calibration
    save_calibration(profiles, calibration_output)

    # Step 7: Visualize clusters
    visualize_clusters(img, tile_data, cluster_info, visualization_output)

    logger.info("\n" + "="*70)
    logger.info("CALIBRATION COMPLETE")
    logger.info("="*70)
    logger.info(f"\nNext steps:")
    logger.info(f"1. Review calibration file: {calibration_output}")
    logger.info(f"2. Review visualization: {visualization_output}")
    logger.info(f"3. Test classification with new calibration")


if __name__ == '__main__':
    main()
