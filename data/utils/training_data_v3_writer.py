"""
Training Data Writer v3.0 - Enhanced with Shape Features

Extends v2.0 to include shape-based features alongside RGB data.
This allows the classifier to use BOTH color and shape for more accurate classification.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import numpy as np

from utils.training_data_v2_writer import TrainingDataV2Writer


def convert_to_json_serializable(obj: Any) -> Any:
    """
    Convert numpy types and other non-JSON-serializable types to JSON-serializable Python types.

    Args:
        obj: Object to convert (can be dict, list, numpy type, slice, etc.)

    Returns:
        JSON-serializable version of the object
    """
    if obj is None:
        return None
    elif isinstance(obj, (bool, str, int, float)):
        return obj
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, slice):
        # Skip slice objects - they shouldn't be in shape features
        return None
    elif isinstance(obj, dict):
        # Filter out slice objects and convert values
        return {str(key): convert_to_json_serializable(value)
                for key, value in obj.items()
                if not isinstance(value, slice)}
    elif isinstance(obj, (list, tuple)):
        # Filter out slice objects from lists
        return [convert_to_json_serializable(item)
                for item in obj
                if not isinstance(item, slice)]
    else:
        # For any other object type, try to convert to string or skip
        try:
            # Don't include complex objects that can't be serialized
            if hasattr(obj, '__dict__'):
                return None
            return str(obj)
        except:
            return None


class TrainingDataV3Writer(TrainingDataV2Writer):
    """
    Enhanced training data writer that includes shape features.

    Schema v3.0 includes:
    - RGB features (mean, std, samples) - from v2.0
    - Shape features (aspect_ratio, solidity, circularity, holes, etc.) - NEW
    - Combined samples with both RGB and shape - NEW
    """

    def __init__(self, output_dir: Optional[Path] = None):
        """
        Initialize v3.0 writer.

        Args:
            output_dir: Directory to save training data files
        """
        super().__init__(output_dir)
        self.logger = logging.getLogger(__name__)
        self.schema_version = "3.0"

    def create_training_data(
        self,
        grid_config: Dict,
        tile_features: Dict[str, List[Dict]],  # Changed from tile_labels
        board_states: Optional[List[Dict]] = None,
        move_records: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Create v3.0 training data with RGB + shape features.

        Args:
            grid_config: Grid configuration (h_lines, v_lines, etc.)
            tile_features: Dict[label, List[{'rgb': [r,g,b], 'shape': {...}}]]
            board_states: Optional list of board state snapshots
            move_records: Optional list of move sequences

        Returns:
            Dictionary with v3.0 training data structure
        """
        self.logger.info(f"Creating training data v{self.schema_version}")

        # Start with base structure
        data = {
            'schema_version': self.schema_version,
            'timestamp': datetime.now().isoformat(),
            'grid_config': grid_config,
            'tile_labels': {
                'total_tiles': 0,
                'labels': {}
            }
        }

        # Process each label's features
        total_tiles = 0
        for label, features_list in tile_features.items():
            if not features_list:
                continue

            # Extract RGB and shape data
            rgb_samples = [f['rgb'] for f in features_list]
            shape_samples = [f['shape'] for f in features_list if 'shape' in f]

            # Calculate RGB statistics (v2.0 compatibility)
            rgb_array = np.array(rgb_samples)
            mean_rgb = np.mean(rgb_array, axis=0).tolist()
            std_rgb = np.std(rgb_array, axis=0).tolist()

            # NEW: Calculate shape statistics
            shape_stats = self._calculate_shape_statistics(shape_samples)

            # Store label data with both RGB and shape (convert numpy types to JSON-serializable)
            data['tile_labels']['labels'][label] = {
                'count': len(features_list),
                'rgb_features': {
                    'mean_rgb': mean_rgb,
                    'std_rgb': std_rgb,
                    'samples': rgb_samples[:20]  # Keep first 20 for reference
                },
                'shape_features': convert_to_json_serializable(shape_stats),
                'combined_samples': convert_to_json_serializable(features_list[:20])  # Store combined RGB+shape samples
            }

            total_tiles += len(features_list)
            self.logger.info(
                f"Label '{label}': {len(features_list)} samples "
                f"(RGB mean={mean_rgb}, Shape: AR={shape_stats.get('mean_aspect_ratio', 'N/A'):.2f})"
            )

        data['tile_labels']['total_tiles'] = total_tiles

        # Add board states if provided (v2.0 compatibility)
        if board_states:
            # Convert BoardStateSnapshot objects to JSON-serializable dicts
            snapshots_as_dicts = []
            for snapshot in board_states:
                if hasattr(snapshot, '__dict__'):
                    # Convert BoardStateSnapshot object to dict
                    snapshot_dict = {
                        'rows': snapshot.rows,
                        'cols': snapshot.cols,
                        'tiles': {str(k): v for k, v in snapshot.tiles.items()},
                        'ground_truth': {str(k): v for k, v in snapshot.ground_truth.items()}
                    }
                    snapshots_as_dicts.append(convert_to_json_serializable(snapshot_dict))
                else:
                    # Already a dict
                    snapshots_as_dicts.append(convert_to_json_serializable(snapshot))

            # Keep v2.0 format (list, not dict) for backward compatibility
            data['board_states'] = snapshots_as_dicts

        # Add move records if provided (v2.0 compatibility)
        if move_records:
            # Keep v2.0 format (list, not dict) for backward compatibility
            data['move_records'] = move_records

        self.logger.info(
            f"Created v3.0 training data: {total_tiles} tiles, "
            f"{len(tile_features)} label types"
        )

        return data

    def _calculate_shape_statistics(self, shape_samples: List[Dict]) -> Dict:
        """
        Calculate mean and standard deviation for shape features.

        Args:
            shape_samples: List of shape feature dictionaries

        Returns:
            Dictionary with shape statistics
        """
        if not shape_samples:
            return {
                'sample_count': 0,
                'note': 'No shape data available (v2.0 compatibility)'
            }

        # Extract individual shape features
        aspect_ratios = [s.get('aspect_ratio', 0) for s in shape_samples]
        solidities = [s.get('solidity', 0) for s in shape_samples]
        circularities = [s.get('circularity', 0) for s in shape_samples]
        extents = [s.get('extent', 0) for s in shape_samples]
        holes = [s.get('num_holes', 0) for s in shape_samples]
        areas = [s.get('area', 0) for s in shape_samples]

        # Calculate statistics
        stats = {
            'sample_count': len(shape_samples),
            'mean_aspect_ratio': float(np.mean(aspect_ratios)) if aspect_ratios else 0.0,
            'std_aspect_ratio': float(np.std(aspect_ratios)) if aspect_ratios else 0.0,
            'mean_solidity': float(np.mean(solidities)) if solidities else 0.0,
            'std_solidity': float(np.std(solidities)) if solidities else 0.0,
            'mean_circularity': float(np.mean(circularities)) if circularities else 0.0,
            'std_circularity': float(np.std(circularities)) if circularities else 0.0,
            'mean_extent': float(np.mean(extents)) if extents else 0.0,
            'mean_num_holes': float(np.mean(holes)) if holes else 0.0,
            'mean_area': float(np.mean(areas)) if areas else 0.0,
        }

        # Add shape profile hints for better classification
        if stats['mean_num_holes'] >= 1.5:
            stats['likely_has_holes'] = True  # Numbers like 4, 6, 8
        if stats['mean_aspect_ratio'] < 0.4:
            stats['is_tall_thin'] = True  # Number 1
        if 0.8 <= stats['mean_aspect_ratio'] <= 1.2:
            stats['is_square_like'] = True  # Numbers like 8

        return stats

    def create_summary(self, training_data: Dict) -> str:
        """
        Create human-readable summary of v3.0 training data.

        Args:
            training_data: Training data dictionary

        Returns:
            Formatted summary string
        """
        # Start with v2.0 summary
        summary = super().create_summary(training_data)

        # Add v3.0 shape feature information
        summary += "\n\nSHAPE FEATURES (v3.0):\n"
        summary += "=" * 70 + "\n\n"

        labels = training_data.get('tile_labels', {}).get('labels', {})
        for label, data in sorted(labels.items()):
            shape_features = data.get('shape_features', {})

            if shape_features.get('sample_count', 0) > 0:
                summary += f"  Label '{label}':\n"
                summary += f"    Samples: {shape_features['sample_count']}\n"
                summary += f"    Aspect Ratio: {shape_features['mean_aspect_ratio']:.3f} (±{shape_features['std_aspect_ratio']:.3f})\n"
                summary += f"    Solidity: {shape_features['mean_solidity']:.3f} (±{shape_features['std_solidity']:.3f})\n"
                summary += f"    Circularity: {shape_features['mean_circularity']:.3f}\n"
                summary += f"    Holes: {shape_features['mean_num_holes']:.2f}\n"

                # Add special characteristics
                hints = []
                if shape_features.get('is_tall_thin'):
                    hints.append("tall & thin")
                if shape_features.get('is_square_like'):
                    hints.append("square-like")
                if shape_features.get('likely_has_holes'):
                    hints.append("has holes")
                if hints:
                    summary += f"    Characteristics: {', '.join(hints)}\n"
                summary += "\n"

        return summary
