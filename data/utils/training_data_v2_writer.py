"""
Training Data v2.0 Writer - Enhanced format with board state capture.

This module extends the v1.0 unified training format to include full board states
for learning engines (Pattern Engine, Constraint Engine).

v2.0 Format Extensions:
- Board state snapshots (revealed tiles, covered tiles, flagged tiles)
- Before/after move tracking
- Ground truth annotations (revealed mines after moves)
- Backward compatible with v1.0

Schema Version: 2.0
Author: Training Data Enhancement Phase 4
Date: 2025-10-14
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import numpy as np

logger = logging.getLogger(__name__)


class BoardStateSnapshot:
    """Represents a complete board state at a specific point in time."""

    def __init__(
        self,
        rows: int,
        cols: int,
        timestamp: Optional[str] = None
    ):
        """
        Initialize board state snapshot.

        Args:
            rows: Number of rows
            cols: Number of columns
            timestamp: Optional timestamp for this snapshot
        """
        self.rows = rows
        self.cols = cols
        self.timestamp = timestamp or datetime.now().isoformat()

        # Tile states: -1=unknown, 0-8=revealed number, 9=flagged, 10=covered
        self.tiles: Dict[str, int] = {}  # Format: "r,c" -> state

        # Optional ground truth (revealed after move)
        self.ground_truth: Dict[str, bool] = {}  # Format: "r,c" -> is_mine

    def set_tile(self, row: int, col: int, state: int) -> None:
        """
        Set tile state.

        Args:
            row: Row position
            col: Column position
            state: Tile state (-1=unknown, 0-8=number, 9=flag, 10=covered)
        """
        key = f"{row},{col}"
        self.tiles[key] = state

    def set_ground_truth(self, row: int, col: int, is_mine: bool) -> None:
        """
        Set ground truth for a tile (revealed after move).

        Args:
            row: Row position
            col: Column position
            is_mine: True if tile is a mine
        """
        key = f"{row},{col}"
        self.ground_truth[key] = is_mine

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary for JSON serialization.

        Returns:
            Dictionary representation
        """
        return {
            "rows": self.rows,
            "cols": self.cols,
            "timestamp": self.timestamp,
            "tiles": self.tiles,
            "ground_truth": self.ground_truth if self.ground_truth else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BoardStateSnapshot':
        """
        Create from dictionary.

        Args:
            data: Dictionary with board state data

        Returns:
            BoardStateSnapshot instance
        """
        snapshot = cls(
            rows=data["rows"],
            cols=data["cols"],
            timestamp=data.get("timestamp")
        )
        snapshot.tiles = data.get("tiles", {})
        snapshot.ground_truth = data.get("ground_truth") or {}
        return snapshot


class MoveRecord:
    """Records a move and its outcome for learning."""

    def __init__(
        self,
        move_type: str,
        position: Tuple[int, int],
        before_state: Optional[BoardStateSnapshot] = None,
        after_state: Optional[BoardStateSnapshot] = None,
        outcome: Optional[str] = None
    ):
        """
        Initialize move record.

        Args:
            move_type: Type of move ("reveal", "flag", "unflag", "chord")
            position: (row, col) position of move
            before_state: Board state before move
            after_state: Board state after move
            outcome: Outcome of move ("safe", "mine", "numbers_revealed", etc.)
        """
        self.move_type = move_type
        self.position = position
        self.before_state = before_state
        self.after_state = after_state
        self.outcome = outcome
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "move_type": self.move_type,
            "position": list(self.position),
            "timestamp": self.timestamp,
            "before_state": self.before_state.to_dict() if self.before_state else None,
            "after_state": self.after_state.to_dict() if self.after_state else None,
            "outcome": self.outcome
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MoveRecord':
        """Create from dictionary."""
        return cls(
            move_type=data["move_type"],
            position=tuple(data["position"]),
            before_state=BoardStateSnapshot.from_dict(data["before_state"]) if data.get("before_state") else None,
            after_state=BoardStateSnapshot.from_dict(data["after_state"]) if data.get("after_state") else None,
            outcome=data.get("outcome")
        )


class TrainingDataV2Writer:
    """
    Writer for training data v2.0 format with board state capture.

    Features:
    - Full board state snapshots
    - Move tracking with before/after states
    - Ground truth annotations
    - Backward compatible with v1.0
    - Automatic schema versioning
    """

    def __init__(self, output_dir: str = "training_data"):
        """
        Initialize v2.0 writer.

        Args:
            output_dir: Directory to save training data files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.logger = logging.getLogger(__name__)

    def create_training_data(
        self,
        grid_config: Dict[str, Any],
        tile_labels: Dict[str, Any],
        board_states: Optional[List[BoardStateSnapshot]] = None,
        move_records: Optional[List[MoveRecord]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create v2.0 training data structure.

        Args:
            grid_config: Grid configuration (from v1.0)
            tile_labels: Tile labels with color data (from v1.0)
            board_states: List of board state snapshots
            move_records: List of move records
            metadata: Optional additional metadata

        Returns:
            Complete training data dictionary
        """
        training_data = {
            "schema_version": "2.0",
            "timestamp": datetime.now().isoformat(),
            "grid_config": grid_config,
            "tile_labels": tile_labels
        }

        # Add v2.0 extensions
        if board_states:
            training_data["board_states"] = [
                state.to_dict() for state in board_states
            ]

        if move_records:
            training_data["move_records"] = [
                record.to_dict() for record in move_records
            ]

        # Add metadata
        if metadata:
            training_data["metadata"] = metadata
        else:
            training_data["metadata"] = {
                "format_version": "2.0",
                "description": "Enhanced training data with board state capture",
                "features": [
                    "board_state_snapshots",
                    "move_tracking",
                    "ground_truth_annotations",
                    "backward_compatible_v1.0"
                ]
            }

        return training_data

    def save_training_data(
        self,
        training_data: Dict[str, Any],
        filename_prefix: str = "unified_training"
    ) -> Path:
        """
        Save training data to JSON file.

        Args:
            training_data: Training data dictionary
            filename_prefix: Prefix for filename

        Returns:
            Path to saved file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}_v2.json"
        filepath = self.output_dir / filename

        with open(filepath, 'w') as f:
            json.dump(training_data, f, indent=2)

        self.logger.info(f"Saved training data v2.0 to {filepath}")
        return filepath

    def create_summary(self, training_data: Dict[str, Any]) -> str:
        """
        Create human-readable summary of training data.

        Args:
            training_data: Training data dictionary

        Returns:
            Summary string
        """
        lines = [
            "Training Data v2.0 Summary",
            "=" * 70,
            f"Schema Version: {training_data.get('schema_version', 'unknown')}",
            f"Timestamp: {training_data.get('timestamp', 'unknown')}",
            "",
            "GRID CONFIGURATION:",
            f"  Size: {training_data['grid_config']['rows']}x{training_data['grid_config']['cols']}",
            f"  Horizontal lines: {len(training_data['grid_config']['h_lines'])}",
            f"  Vertical lines: {len(training_data['grid_config']['v_lines'])}",
            "",
            "TILE LABELS:",
            f"  Total labeled tiles: {training_data['tile_labels']['total_tiles']}",
            f"  Label types: {', '.join(training_data['tile_labels']['labels'].keys())}",
            ""
        ]

        # Add v2.0 specific information
        if "board_states" in training_data and training_data["board_states"]:
            lines.extend([
                "BOARD STATES (v2.0):",
                f"  Total snapshots: {len(training_data['board_states'])}",
                ""
            ])

            # Show state details
            for i, state in enumerate(training_data["board_states"][:3]):  # First 3
                lines.append(f"  Snapshot {i+1}:")
                lines.append(f"    Grid: {state['rows']}x{state['cols']}")
                lines.append(f"    Tiles tracked: {len(state['tiles'])}")
                if state.get('ground_truth'):
                    lines.append(f"    Ground truth: {len(state['ground_truth'])} tiles")

            if len(training_data["board_states"]) > 3:
                lines.append(f"  ... and {len(training_data['board_states']) - 3} more snapshots")
            lines.append("")

        if "move_records" in training_data and training_data["move_records"]:
            lines.extend([
                "MOVE RECORDS (v2.0):",
                f"  Total moves: {len(training_data['move_records'])}",
                ""
            ])

            # Count move types
            move_types = {}
            for move in training_data["move_records"]:
                mt = move["move_type"]
                move_types[mt] = move_types.get(mt, 0) + 1

            lines.append("  Move types:")
            for mt, count in sorted(move_types.items()):
                lines.append(f"    {mt}: {count}")
            lines.append("")

        return "\n".join(lines)

    def save_summary(
        self,
        training_data: Dict[str, Any],
        filename_prefix: str = "unified_training"
    ) -> Path:
        """
        Save summary to text file.

        Args:
            training_data: Training data dictionary
            filename_prefix: Prefix for filename

        Returns:
            Path to saved summary file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}_v2_summary.txt"
        filepath = self.output_dir / filename

        summary = self.create_summary(training_data)

        with open(filepath, 'w') as f:
            f.write(summary)

        self.logger.info(f"Saved summary to {filepath}")
        return filepath


# Convenience function for quick saves
def save_enhanced_training_data(
    grid_config: Dict[str, Any],
    tile_labels: Dict[str, Any],
    board_states: Optional[List[BoardStateSnapshot]] = None,
    move_records: Optional[List[MoveRecord]] = None,
    output_dir: str = "training_data"
) -> Tuple[Path, Path]:
    """
    Quick save function for enhanced training data.

    Args:
        grid_config: Grid configuration
        tile_labels: Tile labels
        board_states: Optional board state snapshots
        move_records: Optional move records
        output_dir: Output directory

    Returns:
        Tuple of (data_file_path, summary_file_path)
    """
    writer = TrainingDataV2Writer(output_dir)

    training_data = writer.create_training_data(
        grid_config=grid_config,
        tile_labels=tile_labels,
        board_states=board_states,
        move_records=move_records
    )

    data_path = writer.save_training_data(training_data)
    summary_path = writer.save_summary(training_data)

    return data_path, summary_path


# Example usage and inline tests
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Training Data v2.0 Writer - Tests")
    print("=" * 70)

    # Test 1: Create board state snapshot
    print("\nTest 1: Board State Snapshot")
    snapshot = BoardStateSnapshot(rows=16, cols=16)
    snapshot.set_tile(0, 0, 1)  # Revealed number 1
    snapshot.set_tile(0, 1, 10)  # Covered
    snapshot.set_tile(0, 2, 9)  # Flagged
    snapshot.set_ground_truth(0, 1, False)  # Not a mine

    snapshot_dict = snapshot.to_dict()
    print(f"Snapshot created: {snapshot.rows}x{snapshot.cols}")
    print(f"Tiles tracked: {len(snapshot.tiles)}")
    print(f"Ground truth: {len(snapshot.ground_truth)}")

    # Test 2: Create move record
    print("\nTest 2: Move Record")
    move = MoveRecord(
        move_type="reveal",
        position=(5, 5),
        before_state=snapshot,
        outcome="safe"
    )
    print(f"Move recorded: {move.move_type} at {move.position}")
    print(f"Outcome: {move.outcome}")

    # Test 3: Create and save v2.0 training data
    print("\nTest 3: Create v2.0 Training Data")

    grid_config = {
        "h_lines": [0.0, 24.0, 48.0, 72.0],
        "v_lines": [0.0, 24.0, 48.0, 72.0],
        "rows": 3,
        "cols": 3,
        "line_thickness": 2
    }

    tile_labels = {
        "total_tiles": 2,
        "labels": {
            "1": {
                "count": 1,
                "mean_rgb": [100, 140, 150],
                "std_rgb": [2.0, 3.0, 3.0],
                "samples": [[100, 140, 150]]
            },
            "covered": {
                "count": 1,
                "mean_rgb": [80, 80, 80],
                "std_rgb": [1.0, 1.0, 1.0],
                "samples": [[80, 80, 80]]
            }
        }
    }

    # Create board states
    board_states = [snapshot]

    # Create move records
    move_records = [move]

    writer = TrainingDataV2Writer(output_dir="test_output")
    training_data = writer.create_training_data(
        grid_config=grid_config,
        tile_labels=tile_labels,
        board_states=board_states,
        move_records=move_records
    )

    print(f"Schema version: {training_data['schema_version']}")
    print(f"Board states: {len(training_data.get('board_states', []))}")
    print(f"Move records: {len(training_data.get('move_records', []))}")

    # Test 4: Summary generation
    print("\nTest 4: Summary Generation")
    summary = writer.create_summary(training_data)
    print(summary)

    print("\nAll tests completed successfully!")
