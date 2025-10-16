"""
Training Data Migration Utility - Convert v1.0 to v2.0 format.

This utility migrates existing v1.0 training data files to the enhanced v2.0
format with board state structure (but without actual board states since
they weren't captured in v1.0).

Usage:
    python migrate_v1_to_v2.py [training_data_dir]

The migration process:
1. Detects v1.0 files (no schema_version field)
2. Adds schema_version="2.0" field
3. Adds empty board_states array (can be filled manually later)
4. Adds metadata field
5. Creates backup of original file

Author: Phase 4 - Enhanced Data Capture
Date: 2025-10-14
"""

import json
import logging
import argparse
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TrainingDataMigrator:
    """Migrates training data from v1.0 to v2.0 format."""

    def __init__(self, training_dir: str = "training_data", create_backup: bool = True):
        """
        Initialize migrator.

        Args:
            training_dir: Directory containing training data
            create_backup: Whether to create backup files
        """
        self.training_dir = Path(training_dir)
        self.create_backup = create_backup
        self.migrated_count = 0
        self.skipped_count = 0
        self.error_count = 0

    def detect_v1_files(self) -> List[Path]:
        """
        Detect v1.0 training data files.

        Returns:
            List of v1.0 file paths
        """
        v1_files = []

        for file_path in self.training_dir.glob("unified_training_*.json"):
            # Skip already-v2 files
            if "_v2.json" in file_path.name:
                continue

            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)

                # Check if v1.0 (no schema_version or explicitly "1.0")
                schema_version = data.get('schema_version')
                if schema_version is None or schema_version == '1.0':
                    v1_files.append(file_path)

            except Exception as e:
                logger.warning(f"Failed to read {file_path}: {e}")

        return v1_files

    def migrate_file(self, file_path: Path, in_place: bool = False) -> Optional[Path]:
        """
        Migrate a single v1.0 file to v2.0.

        Args:
            file_path: Path to v1.0 file
            in_place: If True, replace original file; if False, create new file

        Returns:
            Path to migrated file or None on error
        """
        try:
            logger.info(f"Migrating {file_path.name}...")

            # Load v1.0 data
            with open(file_path, 'r') as f:
                v1_data = json.load(f)

            # Create v2.0 structure
            v2_data = self._convert_to_v2(v1_data)

            # Create backup if needed
            if self.create_backup and in_place:
                backup_path = file_path.with_suffix('.json.backup')
                shutil.copy2(file_path, backup_path)
                logger.info(f"  Created backup: {backup_path.name}")

            # Determine output path
            if in_place:
                output_path = file_path
            else:
                # Create new file with _v2 suffix
                stem = file_path.stem  # e.g., "unified_training_20251014_012345"
                output_path = file_path.parent / f"{stem}_v2.json"

            # Save v2.0 data
            with open(output_path, 'w') as f:
                json.dump(v2_data, f, indent=2)

            logger.info(f"  Successfully migrated to {output_path.name}")
            self.migrated_count += 1
            return output_path

        except Exception as e:
            logger.error(f"  Failed to migrate {file_path}: {e}")
            self.error_count += 1
            return None

    def _convert_to_v2(self, v1_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert v1.0 data structure to v2.0.

        Args:
            v1_data: v1.0 data dictionary

        Returns:
            v2.0 data dictionary
        """
        # Start with v1.0 data
        v2_data = v1_data.copy()

        # Add schema version
        v2_data['schema_version'] = '2.0'

        # Add empty board_states array (can't reconstruct from v1.0)
        if 'board_states' not in v2_data:
            v2_data['board_states'] = []

        # Add empty move_records array
        if 'move_records' not in v2_data:
            v2_data['move_records'] = []

        # Add metadata if not present
        if 'metadata' not in v2_data:
            v2_data['metadata'] = {
                "format_version": "2.0",
                "migrated_from": "1.0",
                "migration_date": datetime.now().isoformat(),
                "description": "Migrated from v1.0 to v2.0 format",
                "note": "Board states and move records are empty (not captured in v1.0)"
            }

        return v2_data

    def migrate_all(self, in_place: bool = False) -> Dict[str, int]:
        """
        Migrate all v1.0 files in directory.

        Args:
            in_place: If True, replace original files; if False, create new files

        Returns:
            Dictionary with migration statistics
        """
        v1_files = self.detect_v1_files()
        total = len(v1_files)

        logger.info(f"Found {total} v1.0 files to migrate")

        if total == 0:
            logger.info("No v1.0 files found. Nothing to migrate.")
            return {
                'total': 0,
                'migrated': 0,
                'skipped': 0,
                'errors': 0
            }

        # Ask for confirmation if in_place
        if in_place:
            logger.warning("WARNING: This will modify original files (backups will be created)")
            logger.warning(f"Files to modify: {total}")
            # In production, would prompt user here

        for file_path in v1_files:
            self.migrate_file(file_path, in_place=in_place)

        stats = {
            'total': total,
            'migrated': self.migrated_count,
            'skipped': self.skipped_count,
            'errors': self.error_count
        }

        logger.info("\n" + "=" * 70)
        logger.info("Migration Summary:")
        logger.info(f"  Total files: {stats['total']}")
        logger.info(f"  Migrated: {stats['migrated']}")
        logger.info(f"  Skipped: {stats['skipped']}")
        logger.info(f"  Errors: {stats['errors']}")
        logger.info("=" * 70)

        return stats

    def validate_v2_file(self, file_path: Path) -> bool:
        """
        Validate that a file is properly formatted v2.0.

        Args:
            file_path: Path to file to validate

        Returns:
            True if valid v2.0 format
        """
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)

            # Check required fields
            required_fields = ['schema_version', 'grid_config', 'tile_labels']
            for field in required_fields:
                if field not in data:
                    logger.error(f"Missing required field: {field}")
                    return False

            # Check schema version
            if data['schema_version'] != '2.0':
                logger.error(f"Invalid schema_version: {data['schema_version']}")
                return False

            # Check v2.0 specific fields exist (even if empty)
            if 'board_states' not in data and 'move_records' not in data:
                logger.warning("No v2.0 specific fields (board_states, move_records)")

            logger.info(f"Validation passed: {file_path.name}")
            return True

        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return False


def main():
    """Main entry point for migration utility."""
    parser = argparse.ArgumentParser(
        description='Migrate training data from v1.0 to v2.0 format'
    )
    parser.add_argument(
        'training_dir',
        nargs='?',
        default='training_data',
        help='Directory containing training data files (default: training_data)'
    )
    parser.add_argument(
        '--in-place',
        action='store_true',
        help='Modify files in place (creates backups)'
    )
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Do not create backup files when using --in-place'
    )
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate files, do not migrate'
    )

    args = parser.parse_args()

    # Create migrator
    migrator = TrainingDataMigrator(
        training_dir=args.training_dir,
        create_backup=not args.no_backup
    )

    if args.validate_only:
        # Validation mode
        print("\n=== Validation Mode ===\n")
        v2_files = list(Path(args.training_dir).glob("*_v2.json"))
        if not v2_files:
            print("No v2.0 files found to validate")
            return

        for file_path in v2_files:
            migrator.validate_v2_file(file_path)
    else:
        # Migration mode
        print("\n=== Migration Mode ===\n")
        stats = migrator.migrate_all(in_place=args.in_place)

        if stats['migrated'] > 0:
            print(f"\nSuccessfully migrated {stats['migrated']} files")
            if not args.in_place:
                print("New v2.0 files created with '_v2' suffix")
                print("Original v1.0 files preserved")
            else:
                print("Files updated in place")
                if not args.no_backup:
                    print("Backups created with '.backup' extension")


if __name__ == "__main__":
    main()
