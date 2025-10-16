"""
Quick Migration: Convert v2.0 to v3.0 (without shape extraction)

This creates v3.0 files from existing v2.0 data:
- Preserves all RGB training data
- Marks shape features as "pending" (needs retraining)
- Allows immediate use of v3.0 system
- Shape features will be filled in during next training sessions
"""

import json
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def quick_migrate(v2_file: Path, output_dir: Path) -> bool:
    """Quick migrate v2.0 to v3.0 without shape extraction."""

    try:
        # Load v2.0 data
        with open(v2_file, 'r') as f:
            v2_data = json.load(f)

        # Check version
        schema_version = v2_data.get('schema_version', '1.0')
        if schema_version == '3.0':
            logger.info(f"  ⚠️  {v2_file.name} - already v3.0, skipping")
            return False

        logger.info(f"  📄 {v2_file.name}")

        # Create v3.0 structure
        v3_data = {
            'schema_version': '3.0',
            'timestamp': datetime.now().isoformat(),
            'grid_config': v2_data.get('grid_config', {}),
            'tile_labels': {
                'total_tiles': 0,
                'labels': {}
            },
            'migration_note': 'Migrated from v2.0 - shape features pending (retrain to fill)'
        }

        # Convert tile labels
        v2_labels = v2_data.get('tile_labels', {}).get('labels', {})
        total_tiles = 0

        for label, label_data in v2_labels.items():
            count = label_data.get('count', 0)
            total_tiles += count

            # Create v3.0 label structure
            v3_data['tile_labels']['labels'][label] = {
                'count': count,
                'rgb_features': {
                    'mean_rgb': label_data.get('mean_rgb', [0, 0, 0]),
                    'std_rgb': label_data.get('std_rgb', [0, 0, 0]),
                    'samples': label_data.get('samples', [])
                },
                'shape_features': {
                    'sample_count': 0,
                    'note': 'Shape features not extracted - will be added during next training session'
                },
                'combined_samples': [
                    {'rgb': rgb, 'shape': {}}
                    for rgb in label_data.get('samples', [])[:20]
                ]
            }

        v3_data['tile_labels']['total_tiles'] = total_tiles

        # Preserve board states if present
        if 'board_states' in v2_data:
            v3_data['board_states'] = v2_data['board_states']

        # Save v3.0 file
        timestamp = v2_file.stem.replace('unified_training_', '').replace('_v2', '')
        v3_filename = f"unified_training_{timestamp}_v3_quick_migrated.json"
        v3_path = output_dir / v3_filename

        with open(v3_path, 'w') as f:
            json.dump(v3_data, f, indent=2)

        logger.info(f"     ✅ → {v3_filename} ({total_tiles} tiles, {len(v2_labels)} labels)")
        return True

    except Exception as e:
        logger.error(f"     ❌ Failed: {e}")
        return False


def main():
    """Main quick migration function."""
    logger.info("=" * 70)
    logger.info("Quick v2.0 → v3.0 Migration (RGB Only)")
    logger.info("=" * 70)
    logger.info("This migration preserves RGB data without extracting shapes.")
    logger.info("Shape features will be added during your next training session.\n")

    # Setup paths
    script_dir = Path(__file__).parent
    training_dir = script_dir / "training_data"
    output_dir = training_dir

    if not training_dir.exists():
        logger.error(f"Training directory not found: {training_dir}")
        return

    # Find v2.0 files (exclude already migrated ones)
    v2_files = [
        f for f in training_dir.glob("unified_training_*_v2.json")
        if not f.name.endswith("_migrated.json")
    ]

    if not v2_files:
        logger.warning("No v2.0 files found to migrate")
        return

    logger.info(f"Found {len(v2_files)} v2.0 files\n")

    # Migrate each file
    successful = 0
    skipped = 0

    for v2_file in v2_files:
        result = quick_migrate(v2_file, output_dir)
        if result:
            successful += 1
        else:
            skipped += 1

    # Summary
    logger.info(f"\n{'='*70}")
    logger.info("Quick Migration Complete!")
    logger.info(f"{'='*70}")
    logger.info(f"  ✅ Migrated: {successful} files")
    logger.info(f"  ⚠️  Skipped: {skipped} files")
    logger.info(f"\n📁 v3.0 files saved to: {output_dir}")
    logger.info(f"\n💡 Next Steps:")
    logger.info(f"   1. Your RGB training data is preserved")
    logger.info(f"   2. Shape features will be extracted during next training")
    logger.info(f"   3. Just use 'Manual Adjust' normally - it auto-saves v3.0")
    logger.info(f"   4. The more you train, the better the shape profiles become!")


if __name__ == "__main__":
    main()
