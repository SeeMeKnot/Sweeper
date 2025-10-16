"""
Training Data Loader - Loads and aggregates user training data.

This module loads all training data files and provides cumulative learning:
- More training sessions = better accuracy
- Aggregates grid spacing, tile color data, and shape features
- Used by BoardDetector and TileClassifier for improved recognition

Version Support:
- v1.0: Basic grid config and tile labels (RGB only)
- v2.0: Enhanced with board states, move records, and ground truth (RGB only)
- v3.0: RGB + shape features (aspect ratio, solidity, holes, etc.)
- Backward compatible with v1.0 and v2.0 files
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
import numpy as np

logger = logging.getLogger(__name__)


class TrainingDataLoader:
    """
    Loads and aggregates training data for improved recognition.

    Features:
    - Backward compatible with v1.0, v2.0, and v3.0 formats
    - Aggregates grid spacing, color data, and shape features
    - Extracts board states for pattern/constraint learning
    - Automatic schema version detection
    """

    def __init__(self, training_dir: str = "training_data"):
        """Initialize the training data loader.

        Args:
            training_dir: Directory containing training data files
        """
        self.training_dir = Path(training_dir)
        self.training_files = []
        self.aggregated_data = None

        # v2.0 specific data
        self.board_states = []  # All board state snapshots
        self.move_records = []  # All move records

        # v3.0 specific data
        self.shape_profiles = {}  # Label -> shape statistics

        self.schema_versions = {}  # Track which files are v1.0 vs v2.0 vs v3.0

        if self.training_dir.exists():
            self._load_training_files()
        else:
            logger.info(f"Training directory {training_dir} does not exist yet")

    def _load_training_files(self):
        """Load all training data files (v1.0 and v2.0)."""
        self.training_files = list(self.training_dir.glob("unified_training_*.json"))
        logger.info(f"Found {len(self.training_files)} training data files")

        if self.training_files:
            self.aggregated_data = self._aggregate_training_data()
            self._log_version_summary()

    def _aggregate_training_data(self) -> Dict:
        """Aggregate all training data into cumulative statistics (v1.0 and v2.0).

        Returns:
            Dictionary with aggregated grid and color data
        """
        # Aggregate grid spacing data
        tile_widths = []
        tile_heights = []

        # Aggregate color data by label
        color_samples = {}  # label -> list of RGB tuples

        # Clear v2.0 specific data
        self.board_states = []
        self.move_records = []
        self.schema_versions = {}

        for file_path in self.training_files:
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)

                # Detect schema version (v1.0 or v2.0)
                schema_version = data.get('schema_version', '1.0')
                self.schema_versions[file_path.name] = schema_version

                # Extract grid spacing (same for v1.0 and v2.0)
                grid_config = data.get('grid_config', {})
                h_lines = grid_config.get('h_lines', [])
                v_lines = grid_config.get('v_lines', [])

                if len(h_lines) >= 2:
                    heights = np.diff(h_lines)
                    tile_heights.extend(heights)

                if len(v_lines) >= 2:
                    widths = np.diff(v_lines)
                    tile_widths.extend(widths)

                # Extract color data (v1.0, v2.0, v3.0)
                tile_labels = data.get('tile_labels', {}).get('labels', {})
                for label, label_data in tile_labels.items():
                    # v3.0: Load shape features if available
                    if schema_version == '3.0' and 'shape_features' in label_data:
                        shape_features = label_data['shape_features']
                        if label not in self.shape_profiles:
                            self.shape_profiles[label] = shape_features
                        logger.debug(f"Loaded shape features for label '{label}' from {file_path.name}")

                    # Load RGB samples (all versions)
                    # v3.0: RGB is in rgb_features.samples
                    # v1.0/v2.0: RGB is directly in samples
                    if schema_version == '3.0' and 'rgb_features' in label_data:
                        samples = label_data['rgb_features'].get('samples', [])
                    else:
                        samples = label_data.get('samples', [])

                    if label not in color_samples:
                        color_samples[label] = []
                    color_samples[label].extend([tuple(rgb) for rgb in samples])

                # v2.0 specific: Extract board states
                if schema_version == '2.0' and 'board_states' in data:
                    for state_dict in data['board_states']:
                        self.board_states.append(state_dict)
                    logger.debug(f"Loaded {len(data['board_states'])} board states from {file_path.name}")

                # v2.0 specific: Extract move records
                if schema_version == '2.0' and 'move_records' in data:
                    for move_dict in data['move_records']:
                        self.move_records.append(move_dict)
                    logger.debug(f"Loaded {len(data['move_records'])} move records from {file_path.name}")

            except Exception as e:
                logger.warning(f"Failed to load {file_path}: {e}")
                continue

        # Calculate aggregated statistics
        aggregated = {
            'grid_spacing': {},
            'color_profiles': {},
            'shape_profiles': self.shape_profiles,  # v3.0: Add shape features
            'total_training_files': len(self.training_files)
        }

        # Grid spacing statistics
        if tile_widths:
            aggregated['grid_spacing']['mean_tile_width'] = float(np.mean(tile_widths))
            aggregated['grid_spacing']['std_tile_width'] = float(np.std(tile_widths))
            aggregated['grid_spacing']['tile_width_samples'] = len(tile_widths)

        if tile_heights:
            aggregated['grid_spacing']['mean_tile_height'] = float(np.mean(tile_heights))
            aggregated['grid_spacing']['std_tile_height'] = float(np.std(tile_heights))
            aggregated['grid_spacing']['tile_height_samples'] = len(tile_heights)

        # Color profile statistics
        for label, rgb_samples in color_samples.items():
            if rgb_samples:
                rgb_array = np.array(rgb_samples)
                aggregated['color_profiles'][label] = {
                    'mean_rgb': tuple(rgb_array.mean(axis=0).astype(int)),
                    'std_rgb': tuple(rgb_array.std(axis=0).astype(int)),
                    'sample_count': len(rgb_samples),
                    'min_rgb': tuple(rgb_array.min(axis=0).astype(int)),
                    'max_rgb': tuple(rgb_array.max(axis=0).astype(int))
                }

        logger.info(f"Aggregated training data from {len(self.training_files)} files")
        logger.info(f"  Grid samples: {len(tile_widths)} widths, {len(tile_heights)} heights")
        logger.info(f"  Color profiles: {len(aggregated['color_profiles'])} labels")
        for label, profile in aggregated['color_profiles'].items():
            logger.info(f"    {label}: {profile['sample_count']} samples, RGB={profile['mean_rgb']}")
        if self.shape_profiles:
            logger.info(f"  Shape profiles (v3.0): {len(self.shape_profiles)} labels")
            for label in self.shape_profiles.keys():
                logger.info(f"    {label}: Has shape features")

        return aggregated

    def get_learned_tile_spacing(self) -> Optional[Tuple[float, float]]:
        """Get learned average tile spacing from training data.

        Returns:
            Tuple of (mean_width, mean_height) or None if no data
        """
        if not self.aggregated_data or 'grid_spacing' not in self.aggregated_data:
            return None

        spacing = self.aggregated_data['grid_spacing']
        width = spacing.get('mean_tile_width')
        height = spacing.get('mean_tile_height')

        if width and height:
            return (width, height)
        return None

    def get_color_profile(self, label: str) -> Optional[Dict]:
        """Get learned color profile for a label.

        Args:
            label: Label to get profile for (e.g., '1', '2', 'covered')

        Returns:
            Dictionary with mean_rgb, std_rgb, etc. or None if no data
        """
        if not self.aggregated_data or 'color_profiles' not in self.aggregated_data:
            return None

        return self.aggregated_data['color_profiles'].get(label)

    def get_all_color_profiles(self) -> Dict[str, Dict]:
        """Get all learned color profiles.

        Returns:
            Dictionary mapping labels to their color profiles
        """
        if not self.aggregated_data or 'color_profiles' not in self.aggregated_data:
            return {}

        return self.aggregated_data['color_profiles']

    def match_color_to_label(self, rgb: Tuple[int, int, int]) -> Tuple[Optional[str], float]:
        """Match an RGB color to the best learned label.

        Args:
            rgb: RGB tuple to match

        Returns:
            Tuple of (best_label, confidence) or (None, 0.0) if no match
        """
        if not self.aggregated_data or 'color_profiles' not in self.aggregated_data:
            return None, 0.0

        profiles = self.aggregated_data['color_profiles']
        best_label = None
        best_score = 0.0

        for label, profile in profiles.items():
            mean_rgb = profile['mean_rgb']
            std_rgb = profile['std_rgb']

            # Calculate Euclidean distance in RGB space
            distance = np.sqrt(sum((a - b) ** 2 for a, b in zip(rgb, mean_rgb)))

            # Calculate expected distance based on std dev
            expected_distance = np.sqrt(sum(s ** 2 for s in std_rgb)) * 3

            # Convert to similarity score (0-1)
            if expected_distance > 0:
                similarity = max(0.0, 1.0 - distance / (expected_distance + 30))
            else:
                # Perfect match if std is 0
                similarity = 1.0 if distance < 10 else max(0.0, 1.0 - distance / 50)

            # Boost confidence for samples with more training data
            sample_boost = min(1.0, profile['sample_count'] / 50)
            score = similarity * (0.7 + 0.3 * sample_boost)

            if score > best_score:
                best_score = score
                best_label = label

        return best_label, best_score

    def has_training_data(self) -> bool:
        """Check if any training data is available.

        Returns:
            True if training data exists
        """
        return self.aggregated_data is not None and len(self.aggregated_data.get('color_profiles', {})) > 0

    def get_training_summary(self) -> str:
        """Get a human-readable summary of training data (v1.0 and v2.0).

        Returns:
            Summary string
        """
        if not self.has_training_data():
            return "No training data loaded"

        lines = [
            f"Training Data Summary:",
            f"  Files: {self.aggregated_data['total_training_files']}",
            ""
        ]

        # Version breakdown
        v1_count = sum(1 for v in self.schema_versions.values() if v == '1.0')
        v2_count = sum(1 for v in self.schema_versions.values() if v == '2.0')
        v3_count = sum(1 for v in self.schema_versions.values() if v == '3.0')
        lines.append("Schema Versions:")
        lines.append(f"  v1.0 files: {v1_count} (RGB only)")
        lines.append(f"  v2.0 files: {v2_count} (RGB + board states)")
        lines.append(f"  v3.0 files: {v3_count} (RGB + shape features)")
        lines.append("")

        # Grid spacing
        if 'grid_spacing' in self.aggregated_data:
            spacing = self.aggregated_data['grid_spacing']
            lines.append("Grid Spacing:")
            if 'mean_tile_width' in spacing:
                lines.append(f"  Tile width: {spacing['mean_tile_width']:.1f}px (±{spacing['std_tile_width']:.1f})")
            if 'mean_tile_height' in spacing:
                lines.append(f"  Tile height: {spacing['mean_tile_height']:.1f}px (±{spacing['std_tile_height']:.1f})")
            lines.append("")

        # Color profiles
        if 'color_profiles' in self.aggregated_data:
            lines.append("Color Profiles:")
            profiles = self.aggregated_data['color_profiles']
            for label in sorted(profiles.keys()):
                profile = profiles[label]
                lines.append(f"  {label}: {profile['sample_count']} samples, RGB={profile['mean_rgb']}")
            lines.append("")

        # v2.0 specific data
        if self.board_states:
            lines.append(f"Board States (v2.0): {len(self.board_states)} snapshots")
        if self.move_records:
            lines.append(f"Move Records (v2.0): {len(self.move_records)} moves")

        return "\n".join(lines)

    # ==================== v2.0 Specific Methods ====================

    def get_all_board_states(self) -> List[Dict[str, Any]]:
        """
        Get all board state snapshots from v2.0 training data.

        Returns:
            List of board state dictionaries
        """
        return self.board_states

    def get_all_move_records(self) -> List[Dict[str, Any]]:
        """
        Get all move records from v2.0 training data.

        Returns:
            List of move record dictionaries
        """
        return self.move_records

    def get_board_states_for_learning(self) -> List[Tuple[Dict, Dict]]:
        """
        Get board states formatted for pattern/constraint learning.

        Returns:
            List of (board_state, ground_truth) tuples
        """
        learning_data = []

        for state in self.board_states:
            # Extract tiles dictionary
            tiles = state.get('tiles', {})
            ground_truth = state.get('ground_truth', {})

            if tiles:
                learning_data.append((tiles, ground_truth))

        return learning_data

    def has_v2_data(self) -> bool:
        """
        Check if any v2.0 training data is available.

        Returns:
            True if v2.0 data exists
        """
        return len(self.board_states) > 0 or len(self.move_records) > 0

    # ==================== v3.0 Specific Methods ====================

    def get_shape_profile(self, label: str) -> Optional[Dict]:
        """
        Get shape feature profile for a label (v3.0).

        Args:
            label: Label to get shape profile for (e.g., '1', '2', 'flag')

        Returns:
            Dictionary with shape statistics or None if no v3.0 data
        """
        return self.shape_profiles.get(label)

    def has_v3_data(self) -> bool:
        """
        Check if any v3.0 training data (shape features) is available.

        Returns:
            True if v3.0 data exists
        """
        return len(self.shape_profiles) > 0

    def _log_version_summary(self) -> None:
        """Log summary of schema versions found."""
        v1_count = sum(1 for v in self.schema_versions.values() if v == '1.0')
        v2_count = sum(1 for v in self.schema_versions.values() if v == '2.0')
        v3_count = sum(1 for v in self.schema_versions.values() if v == '3.0')

        logger.info(f"Schema version summary: v1.0={v1_count}, v2.0={v2_count}, v3.0={v3_count}")

        if self.board_states:
            logger.info(f"Loaded {len(self.board_states)} board state snapshots")
        if self.move_records:
            logger.info(f"Loaded {len(self.move_records)} move records")


# Global instance for easy access
_global_loader = None


def get_training_loader() -> TrainingDataLoader:
    """Get the global training data loader instance.

    Returns:
        TrainingDataLoader instance
    """
    global _global_loader
    if _global_loader is None:
        _global_loader = TrainingDataLoader()
    return _global_loader


def reload_training_data():
    """Reload training data from disk (call after new training data is saved)."""
    global _global_loader
    _global_loader = TrainingDataLoader()
    logger.info("Training data reloaded")
