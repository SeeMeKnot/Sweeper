"""
learning/compatibility.py

Backward compatibility layer for learning system.
Handles schema migration and ensures existing training files still work.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from datetime import datetime


class LearningCompatibilityLayer:
    """
    Ensures learning system doesn't break existing functionality.

    Features:
    - Schema version detection
    - Migration from v1.0 to v2.0
    - Backward compatibility checking
    - Data structure conversion
    """

    SCHEMA_V1 = "1.0"
    SCHEMA_V2 = "2.0"

    def __init__(self):
        """Initialize compatibility layer."""
        self.logger = logging.getLogger(__name__)

    @staticmethod
    def detect_schema_version(data: Dict[str, Any]) -> str:
        """
        Detect schema version from training data.

        Args:
            data: Training data dictionary

        Returns:
            Schema version string ("1.0" or "2.0")
        """
        if "schema_version" in data:
            return data["schema_version"]

        # Check for v2.0 specific fields
        if "board_snapshots" in data or "pattern_annotations" in data:
            return LearningCompatibilityLayer.SCHEMA_V2

        # Default to v1.0 (legacy RGB training)
        return LearningCompatibilityLayer.SCHEMA_V1

    @staticmethod
    def is_learning_enabled_schema(data: Dict[str, Any]) -> bool:
        """
        Check if schema supports learning features.

        Args:
            data: Training data dictionary

        Returns:
            True if schema v2.0, False otherwise
        """
        version = LearningCompatibilityLayer.detect_schema_version(data)
        return version == LearningCompatibilityLayer.SCHEMA_V2

    def convert_v1_to_v2(self, legacy_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert old RGB-only training data to new format.

        Args:
            legacy_data: v1.0 training data

        Returns:
            v2.0 compatible training data
        """
        self.logger.info("Converting schema v1.0 to v2.0")

        converted = {
            "schema_version": self.SCHEMA_V2,
            "session_metadata": {
                "timestamp": datetime.now().isoformat(),
                "session_id": f"migrated_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "game_type": "unknown",
                "grid_size": self._extract_grid_size(legacy_data),
                "total_mines": -1,
                "migration_note": "Converted from schema v1.0"
            },
            "legacy_color_training": legacy_data,
            "board_snapshots": [],
            "pattern_annotations": [],
            "outcome_data": None,
            "statistics": {
                "total_moves": 0,
                "safe_moves": 0,
                "mine_hits": 0,
                "flags_placed": 0,
                "flags_correct": 0,
                "prediction_accuracy": 0.0
            }
        }

        self.logger.info("Schema conversion complete")
        return converted

    def _extract_grid_size(self, legacy_data: Dict[str, Any]) -> Dict[str, int]:
        """
        Extract grid size from legacy training data.

        Args:
            legacy_data: v1.0 training data

        Returns:
            Dictionary with rows and cols
        """
        # Try to extract from grid_config
        if "grid_config" in legacy_data:
            grid_config = legacy_data["grid_config"]
            if "rows" in grid_config and "cols" in grid_config:
                return {
                    "rows": grid_config["rows"],
                    "cols": grid_config["cols"]
                }

        # Try to infer from tile_labels
        if "tile_labels" in legacy_data:
            tiles = legacy_data["tile_labels"]
            if tiles:
                max_row = max(int(k.split('_')[0]) for k in tiles.keys()) + 1
                max_col = max(int(k.split('_')[1]) for k in tiles.keys()) + 1
                return {"rows": max_row, "cols": max_col}

        # Default to expert size if unknown
        return {"rows": 16, "cols": 30}

    def migrate_training_file(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        backup: bool = True
    ) -> Tuple[bool, str]:
        """
        Migrate a training file from v1.0 to v2.0.

        Args:
            input_path: Path to v1.0 training file
            output_path: Path for v2.0 file (None = overwrite)
            backup: Whether to create backup before migration

        Returns:
            Tuple of (success, message)
        """
        try:
            input_file = Path(input_path)
            if not input_file.exists():
                return False, f"Input file not found: {input_path}"

            # Load existing data
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Check version
            version = self.detect_schema_version(data)
            if version == self.SCHEMA_V2:
                return True, "File already at schema v2.0"

            # Create backup if requested
            if backup:
                backup_path = input_file.with_suffix('.v1.backup.json')
                with open(backup_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                self.logger.info(f"Created backup: {backup_path}")

            # Convert
            converted_data = self.convert_v1_to_v2(data)

            # Save
            output_file = Path(output_path) if output_path else input_file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(converted_data, f, indent=2, ensure_ascii=False)

            self.logger.info(f"Migrated file: {input_path} -> {output_file}")
            return True, f"Successfully migrated to {output_file}"

        except json.JSONDecodeError as e:
            error_msg = f"JSON decode error: {e}"
            self.logger.error(error_msg, exc_info=True)
            return False, error_msg
        except Exception as e:
            error_msg = f"Migration failed: {e}"
            self.logger.error(error_msg, exc_info=True)
            return False, error_msg

    def validate_v2_schema(self, data: Dict[str, Any]) -> Tuple[bool, list]:
        """
        Validate that data conforms to v2.0 schema.

        Args:
            data: Training data to validate

        Returns:
            Tuple of (is_valid, list of errors)
        """
        errors = []

        # Check required top-level fields
        required_fields = [
            "schema_version",
            "session_metadata",
            "board_snapshots"
        ]

        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")

        # Check schema version
        if "schema_version" in data and data["schema_version"] != self.SCHEMA_V2:
            errors.append(f"Invalid schema version: {data['schema_version']}")

        # Validate session_metadata
        if "session_metadata" in data:
            metadata = data["session_metadata"]
            metadata_fields = ["timestamp", "session_id", "game_type", "grid_size"]
            for field in metadata_fields:
                if field not in metadata:
                    errors.append(f"Missing metadata field: {field}")

        # Validate board_snapshots structure
        if "board_snapshots" in data:
            snapshots = data["board_snapshots"]
            if not isinstance(snapshots, list):
                errors.append("board_snapshots must be a list")
            else:
                for i, snapshot in enumerate(snapshots):
                    if not isinstance(snapshot, dict):
                        errors.append(f"Snapshot {i} is not a dictionary")
                        continue

                    snapshot_fields = ["snapshot_id", "timestamp", "snapshot_type"]
                    for field in snapshot_fields:
                        if field not in snapshot:
                            errors.append(f"Snapshot {i} missing field: {field}")

        is_valid = len(errors) == 0
        return is_valid, errors

    @staticmethod
    def is_learning_available() -> bool:
        """
        Check if learning modules can be used.

        Returns:
            True if learning modules are available
        """
        try:
            from learning.knowledge_base import KnowledgeBase
            return True
        except ImportError:
            return False

    @staticmethod
    def get_fallback_reason(exception: Optional[Exception] = None) -> str:
        """
        Generate fallback reason message.

        Args:
            exception: Exception that triggered fallback (optional)

        Returns:
            Human-readable reason string
        """
        if exception:
            return f"Learning system error: {str(exception)}"
        return "Learning system not available"

    def extract_legacy_color_data(self, v2_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extract legacy RGB color training from v2.0 data.

        Args:
            v2_data: v2.0 training data

        Returns:
            v1.0 color training data if available, None otherwise
        """
        if "legacy_color_training" in v2_data:
            return v2_data["legacy_color_training"]

        # Try to reconstruct from board snapshots
        self.logger.warning("No legacy color training found in v2.0 data")
        return None

    def check_backward_compatibility(self, v2_data: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Check if v2.0 data maintains backward compatibility.

        Args:
            v2_data: v2.0 training data

        Returns:
            Tuple of (is_compatible, message)
        """
        # Check if legacy color training is preserved
        if "legacy_color_training" not in v2_data:
            return False, "Missing legacy_color_training field"

        legacy_data = v2_data["legacy_color_training"]

        # Check for essential v1.0 fields
        if "tile_labels" not in legacy_data:
            return False, "Missing tile_labels in legacy data"

        return True, "Backward compatible"

    def get_migration_summary(
        self,
        before_data: Dict[str, Any],
        after_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate summary of migration changes.

        Args:
            before_data: Original v1.0 data
            after_data: Converted v2.0 data

        Returns:
            Summary dictionary
        """
        return {
            "original_schema": self.detect_schema_version(before_data),
            "new_schema": self.detect_schema_version(after_data),
            "original_size_bytes": len(json.dumps(before_data)),
            "new_size_bytes": len(json.dumps(after_data)),
            "legacy_data_preserved": "legacy_color_training" in after_data,
            "learning_enabled": self.is_learning_enabled_schema(after_data),
            "migration_timestamp": datetime.now().isoformat()
        }

    def __repr__(self) -> str:
        """String representation."""
        return f"LearningCompatibilityLayer(v1={self.SCHEMA_V1}, v2={self.SCHEMA_V2})"
