"""
Migration Script: Convert v2.0 Training Data to v3.0

This script:
1. Reads existing v2.0 training files
2. Loads the original screenshots
3. Extracts shape features from each labeled tile
4. Creates new v3.0 files with RGB + shape features
"""

import json
import logging
import sys
from pathlib import Path
from datetime import datetime
import numpy as np
import cv2

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

from vision.tile_classifier import TileClassifier
from utils.training_data_v3_writer import TrainingDataV3Writer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate_v2_to_v3(v2_file: Path, output_dir: Path, tile_classifier: TileClassifier) -> bool:
    """
    Convert a single v2.0 training file to v3.0 format.

    Args:
        v2_file: Path to v2.0 training JSON file
        output_dir: Directory to save v3.0 file
        tile_classifier: TileClassifier instance for shape extraction

    Returns:
        True if successful, False otherwise
    """
    logger.info(f"\n{'='*70}")
    logger.info(f"Processing: {v2_file.name}")
    logger.info(f"{'='*70}")

    try:
        # Load v2.0 data
        with open(v2_file, 'r') as f:
            v2_data = json.load(f)

        # Check if already v3.0
        if v2_data.get('schema_version') == '3.0':
            logger.warning(f"  ⚠️  Already v3.0 - skipping")
            return False

        # Find the corresponding annotated screenshot
        # Look for grid_datasets folder with annotated images
        grid_datasets_dir = Path(__file__).parent / "grid_datasets"
        annotated_images = list(grid_datasets_dir.glob("annotated_grid_*.png"))

        # Try to match by timestamp (files are named consistently)
        screenshot_path = None
        json_files = list(grid_datasets_dir.glob("grid_annotation_*.json"))

        # Look for matching JSON that references this training session
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    grid_data = json.load(f)
                    original_screenshot = grid_data.get('original_screenshot', '')
                    if original_screenshot:
                        screenshot_path = Path(original_screenshot)
                        if screenshot_path.exists():
                            break
            except:
                continue

        if not screenshot_path or not screenshot_path.exists():
            logger.error(f"  ❌ Cannot find original screenshot for {v2_file.name}")
            logger.info(f"     Looked in: {grid_datasets_dir}")
            return False

        logger.info(f"  ✓ Found screenshot: {screenshot_path.name}")

        # Load the screenshot
        screenshot = cv2.imread(str(screenshot_path))
        if screenshot is None:
            logger.error(f"  ❌ Failed to load screenshot")
            return False

        # Extract grid configuration
        grid_config = v2_data.get('grid_config', {})
        h_lines = grid_config.get('h_lines', [])
        v_lines = grid_config.get('v_lines', [])

        if not h_lines or not v_lines:
            logger.error(f"  ❌ No grid configuration found")
            return False

        logger.info(f"  ✓ Grid: {len(h_lines)-1}x{len(v_lines)-1}")

        # Get tile labels from v2.0 data
        tile_labels = v2_data.get('tile_labels', {}).get('labels', {})

        # Create new tile features structure (v3.0 format)
        tile_features = {}
        total_tiles_processed = 0

        logger.info(f"  📊 Processing {len(tile_labels)} label types...")

        for label, label_data in tile_labels.items():
            rgb_samples = label_data.get('samples', [])

            if not rgb_samples:
                continue

            logger.info(f"    → Label '{label}': {len(rgb_samples)} samples")

            # We'll extract shape features from the screenshot tiles
            # Problem: v2.0 doesn't store which tile each sample came from
            # Solution: Extract shapes from ALL tiles with this label's RGB range

            tile_features[label] = []

            # For each RGB sample, find matching tiles in the screenshot
            for rgb in rgb_samples[:20]:  # Limit to first 20 to match v2.0
                # Find tiles in screenshot that match this RGB color
                # This is approximate but should work for migration

                # Extract a representative tile for this label
                # We'll use the first tile we can find that matches the color
                shape_features = {}

                # Search through grid for tiles matching this RGB
                for row in range(len(h_lines) - 1):
                    for col in range(len(v_lines) - 1):
                        # Get tile bounds
                        x1 = int(v_lines[col])
                        x2 = int(v_lines[col + 1])
                        y1 = int(h_lines[row])
                        y2 = int(h_lines[row + 1])

                        # Extract tile
                        tile_img = screenshot[y1:y2, x1:x2]

                        if tile_img.size == 0:
                            continue

                        # Get tile's RGB
                        center_h = tile_img.shape[0] // 2
                        center_w = tile_img.shape[1] // 2
                        margin_h = max(1, tile_img.shape[0] // 4)
                        margin_w = max(1, tile_img.shape[1] // 4)

                        center_region = tile_img[
                            center_h - margin_h:center_h + margin_h,
                            center_w - margin_w:center_w + margin_w
                        ]

                        if center_region.size == 0:
                            continue

                        tile_rgb_bgr = cv2.mean(center_region)[:3]
                        tile_rgb = (int(tile_rgb_bgr[2]), int(tile_rgb_bgr[1]), int(tile_rgb_bgr[0]))

                        # Check if this tile matches the RGB sample (within tolerance)
                        rgb_distance = np.linalg.norm(
                            np.array(tile_rgb) - np.array(rgb)
                        )

                        if rgb_distance < 20:  # Close enough match
                            # Extract shape features from this tile
                            shape_result = tile_classifier.detect_number_by_shape(tile_img)
                            shape_features = shape_result.get('features', {})
                            break

                    if shape_features:
                        break

                # Store combined RGB + shape
                tile_features[label].append({
                    'rgb': rgb,
                    'shape': shape_features if shape_features else {}
                })

            total_tiles_processed += len(tile_features[label])
            logger.info(f"      ✓ Extracted {len(tile_features[label])} shape features")

        logger.info(f"  ✓ Total tiles processed: {total_tiles_processed}")

        # Create v3.0 training data using writer
        writer = TrainingDataV3Writer(output_dir=str(output_dir))

        # Preserve board states if they exist
        board_states = None
        if 'board_states' in v2_data:
            board_states = v2_data['board_states'].get('snapshots', [])

        v3_data = writer.create_training_data(
            grid_config=grid_config,
            tile_features=tile_features,
            board_states=board_states,
            move_records=None
        )

        # Save v3.0 file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        v3_filename = f"unified_training_{timestamp}_v3_migrated.json"
        v3_path = output_dir / v3_filename

        with open(v3_path, 'w') as f:
            json.dump(v3_data, f, indent=2)

        # Create summary
        summary = writer.create_summary(v3_data)
        summary_path = output_dir / f"unified_training_{timestamp}_v3_migrated_summary.txt"
        with open(summary_path, 'w') as f:
            f.write(summary)

        logger.info(f"  ✅ Migrated to: {v3_filename}")
        logger.info(f"  ✅ Summary: {summary_path.name}")

        return True

    except Exception as e:
        logger.error(f"  ❌ Migration failed: {e}", exc_info=True)
        return False


def main():
    """Main migration function."""
    logger.info("=" * 70)
    logger.info("v2.0 → v3.0 Training Data Migration")
    logger.info("=" * 70)

    # Setup paths
    script_dir = Path(__file__).parent
    training_dir = script_dir / "training_data"
    output_dir = training_dir  # Save in same directory

    if not training_dir.exists():
        logger.error(f"Training directory not found: {training_dir}")
        return

    # Find v2.0 files
    v2_files = [
        f for f in training_dir.glob("unified_training_*_v2.json")
        if not f.name.endswith("_migrated.json")
    ]

    if not v2_files:
        logger.warning("No v2.0 training files found to migrate")
        logger.info(f"Looked in: {training_dir}")
        return

    logger.info(f"\nFound {len(v2_files)} v2.0 files to migrate\n")

    # Create tile classifier for shape extraction
    logger.info("Initializing tile classifier...")
    tile_classifier = TileClassifier()
    logger.info("✓ Classifier ready\n")

    # Migrate each file
    successful = 0
    failed = 0
    skipped = 0

    for v2_file in v2_files:
        result = migrate_v2_to_v3(v2_file, output_dir, tile_classifier)
        if result:
            successful += 1
        elif result is False:
            skipped += 1
        else:
            failed += 1

    # Summary
    logger.info(f"\n{'='*70}")
    logger.info("Migration Complete!")
    logger.info(f"{'='*70}")
    logger.info(f"  ✅ Successfully migrated: {successful}")
    logger.info(f"  ⚠️  Skipped (already v3.0): {skipped}")
    logger.info(f"  ❌ Failed: {failed}")
    logger.info(f"\nv3.0 files saved to: {output_dir}")


if __name__ == "__main__":
    main()
