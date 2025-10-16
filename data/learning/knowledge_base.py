"""
Knowledge base for learned minesweeper patterns and statistics.

Centralized storage and retrieval for all learned knowledge including
patterns, constraint weights, and probability adjustments.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class LearnedPattern:
    """Represents a learned minesweeper pattern."""
    pattern_id: str
    canonical_form: str
    orientation: str  # horizontal, vertical, diagonal, learned, etc.
    occurrences: int
    success_rate: float
    safe_tiles_relative: List[Dict[str, int]]  # Relative positions: [{"dr": -1, "dc": 0}, ...]
    mine_tiles_relative: List[Dict[str, int]]
    confidence: float
    last_updated: str


@dataclass
class ConstraintWeights:
    """Weights for different constraint types."""
    constraint_type: str
    weight: float
    sample_count: int
    success_rate: float
    last_updated: str


@dataclass
class LearningStatistics:
    """Overall learning system statistics."""
    total_training_sessions: int
    total_board_snapshots: int
    total_patterns_learned: int
    total_moves_analyzed: int
    overall_accuracy: float
    last_training_date: str
    schema_version: str


class KnowledgeBase:
    """
    Centralized storage for all learned knowledge.

    Manages:
    - Learned patterns
    - Constraint weights
    - Probability adjustments
    - Learning statistics

    Features:
    - Persistent JSON storage
    - Versioned backups
    - Query and retrieval methods
    - Pattern pruning
    """

    def __init__(self, storage_dir: str = "learning_data"):
        """
        Initialize knowledge base.

        Args:
            storage_dir: Directory for persistent storage
        """
        self.logger = logging.getLogger(__name__)
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # In-memory storage
        self.patterns: Dict[str, LearnedPattern] = {}
        self.constraint_weights: Dict[str, ConstraintWeights] = {}
        self.probability_adjustments: Dict[str, float] = {}
        self.statistics: Optional[LearningStatistics] = None

        # File paths
        self.patterns_file = self.storage_dir / "patterns.json"
        self.constraints_file = self.storage_dir / "constraints.json"
        self.probabilities_file = self.storage_dir / "probabilities.json"
        self.statistics_file = self.storage_dir / "statistics.json"

        # Create archives directory
        self.archives_dir = self.storage_dir / "archives"
        self.archives_dir.mkdir(exist_ok=True)

        self.logger.info(f"KnowledgeBase initialized at {self.storage_dir}")

    def load_from_disk(self) -> bool:
        """
        Load all knowledge from disk.

        Returns:
            True if successful, False otherwise
        """
        try:
            # Load patterns
            if self.patterns_file.exists():
                with open(self.patterns_file, 'r') as f:
                    patterns_data = json.load(f)
                    self.patterns = {
                        k: LearnedPattern(**v)
                        for k, v in patterns_data.items()
                    }
                self.logger.info(f"Loaded {len(self.patterns)} patterns")
            else:
                self.logger.info("No patterns file found, starting fresh")

            # Load constraint weights
            if self.constraints_file.exists():
                with open(self.constraints_file, 'r') as f:
                    constraints_data = json.load(f)
                    self.constraint_weights = {
                        k: ConstraintWeights(**v)
                        for k, v in constraints_data.items()
                    }
                self.logger.info(f"Loaded {len(self.constraint_weights)} constraint weights")

            # Load probability adjustments
            if self.probabilities_file.exists():
                with open(self.probabilities_file, 'r') as f:
                    self.probability_adjustments = json.load(f)
                self.logger.info(f"Loaded {len(self.probability_adjustments)} probability adjustments")

            # Load statistics
            if self.statistics_file.exists():
                with open(self.statistics_file, 'r') as f:
                    stats_data = json.load(f)
                    self.statistics = LearningStatistics(**stats_data)
                self.logger.info("Loaded learning statistics")
            else:
                # Initialize default statistics
                self.statistics = LearningStatistics(
                    total_training_sessions=0,
                    total_board_snapshots=0,
                    total_patterns_learned=0,
                    total_moves_analyzed=0,
                    overall_accuracy=0.0,
                    last_training_date=datetime.now().isoformat(),
                    schema_version="2.0"
                )

            return True

        except Exception as e:
            self.logger.error(f"Failed to load knowledge base: {e}", exc_info=True)
            return False

    def save_to_disk(self, create_backup: bool = True) -> bool:
        """
        Save all knowledge to disk.

        Args:
            create_backup: Whether to create timestamped backup

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create backup if requested
            if create_backup and any([
                self.patterns_file.exists(),
                self.constraints_file.exists(),
                self.probabilities_file.exists(),
                self.statistics_file.exists()
            ]):
                self._create_backup()

            # Save patterns
            patterns_data = {
                k: asdict(v) for k, v in self.patterns.items()
            }
            with open(self.patterns_file, 'w') as f:
                json.dump(patterns_data, f, indent=2)

            # Save constraint weights
            constraints_data = {
                k: asdict(v) for k, v in self.constraint_weights.items()
            }
            with open(self.constraints_file, 'w') as f:
                json.dump(constraints_data, f, indent=2)

            # Save probability adjustments
            with open(self.probabilities_file, 'w') as f:
                json.dump(self.probability_adjustments, f, indent=2)

            # Save statistics
            if self.statistics:
                with open(self.statistics_file, 'w') as f:
                    json.dump(asdict(self.statistics), f, indent=2)

            self.logger.info("Knowledge base saved successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to save knowledge base: {e}", exc_info=True)
            return False

    def add_pattern(self, pattern: LearnedPattern) -> None:
        """
        Add or update a learned pattern.

        Args:
            pattern: Pattern to add
        """
        pattern.last_updated = datetime.now().isoformat()
        self.patterns[pattern.pattern_id] = pattern
        self.logger.debug(f"Added pattern: {pattern.pattern_id}")

    def get_pattern(self, pattern_id: str) -> Optional[LearnedPattern]:
        """
        Get a pattern by ID.

        Args:
            pattern_id: Pattern identifier

        Returns:
            Pattern or None if not found
        """
        return self.patterns.get(pattern_id)

    def get_all_patterns(self) -> List[LearnedPattern]:
        """
        Get all learned patterns.

        Returns:
            List of all patterns
        """
        return list(self.patterns.values())

    def get_high_confidence_patterns(self, min_confidence: float = 0.8) -> List[LearnedPattern]:
        """
        Get patterns with confidence above threshold.

        Args:
            min_confidence: Minimum confidence threshold

        Returns:
            List of high-confidence patterns
        """
        return [
            p for p in self.patterns.values()
            if p.confidence >= min_confidence
        ]

    def update_constraint_weight(
        self,
        constraint_type: str,
        weight: float,
        success_rate: float,
        sample_count: int
    ) -> None:
        """
        Update weight for a constraint type.

        Args:
            constraint_type: Type of constraint
            weight: New weight value
            success_rate: Success rate for this constraint
            sample_count: Number of samples
        """
        self.constraint_weights[constraint_type] = ConstraintWeights(
            constraint_type=constraint_type,
            weight=weight,
            sample_count=sample_count,
            success_rate=success_rate,
            last_updated=datetime.now().isoformat()
        )
        self.logger.debug(f"Updated constraint weight: {constraint_type} = {weight:.3f}")

    def get_constraint_weight(self, constraint_type: str) -> float:
        """
        Get weight for a constraint type.

        Args:
            constraint_type: Type of constraint

        Returns:
            Weight value (default 1.0)
        """
        if constraint_type in self.constraint_weights:
            return self.constraint_weights[constraint_type].weight
        return 1.0

    def add_probability_adjustment(self, context: str, adjustment: float) -> None:
        """
        Add probability adjustment for a context.

        Args:
            context: Context identifier
            adjustment: Adjustment value (can be negative)
        """
        self.probability_adjustments[context] = adjustment
        self.logger.debug(f"Added probability adjustment: {context} = {adjustment:+.3f}")

    def get_probability_adjustment(self, context: str) -> float:
        """
        Get probability adjustment for context.

        Args:
            context: Context identifier

        Returns:
            Adjustment value (default 0.0)
        """
        return self.probability_adjustments.get(context, 0.0)

    def update_statistics(self, updates: Dict[str, Any]) -> None:
        """
        Update learning statistics.

        Args:
            updates: Dictionary of fields to update
        """
        if self.statistics is None:
            self.statistics = LearningStatistics(
                total_training_sessions=0,
                total_board_snapshots=0,
                total_patterns_learned=0,
                total_moves_analyzed=0,
                overall_accuracy=0.0,
                last_training_date=datetime.now().isoformat(),
                schema_version="2.0"
            )

        # Update fields
        for key, value in updates.items():
            if hasattr(self.statistics, key):
                setattr(self.statistics, key, value)

        self.statistics.last_training_date = datetime.now().isoformat()
        self.logger.debug(f"Updated statistics: {updates}")

    def get_statistics(self) -> Optional[LearningStatistics]:
        """
        Get current learning statistics.

        Returns:
            Statistics or None
        """
        return self.statistics

    def _create_backup(self) -> None:
        """Create timestamped backup of current knowledge."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Backup each file if it exists
        for file_path in [self.patterns_file, self.constraints_file,
                         self.probabilities_file, self.statistics_file]:
            if file_path.exists():
                backup_path = self.archives_dir / f"{file_path.stem}_{timestamp}.json"
                try:
                    with open(file_path, 'r') as src:
                        with open(backup_path, 'w') as dst:
                            dst.write(src.read())
                except Exception as e:
                    self.logger.warning(f"Failed to backup {file_path.name}: {e}")

        self.logger.info(f"Created backup: {timestamp}")

    def prune_low_confidence_patterns(self, min_confidence: float = 0.5) -> int:
        """
        Remove patterns with low confidence.

        Args:
            min_confidence: Minimum confidence threshold

        Returns:
            Number of patterns removed
        """
        before_count = len(self.patterns)
        self.patterns = {
            k: v for k, v in self.patterns.items()
            if v.confidence >= min_confidence
        }
        removed_count = before_count - len(self.patterns)

        if removed_count > 0:
            self.logger.info(f"Pruned {removed_count} low-confidence patterns")

        return removed_count

    def prune_old_patterns(self, days_old: int = 30) -> int:
        """
        Remove patterns that haven't been updated recently.

        Args:
            days_old: Number of days since last update

        Returns:
            Number of patterns removed
        """
        from datetime import timedelta

        cutoff_date = datetime.now() - timedelta(days=days_old)
        before_count = len(self.patterns)

        self.patterns = {
            k: v for k, v in self.patterns.items()
            if datetime.fromisoformat(v.last_updated) > cutoff_date
        }

        removed_count = before_count - len(self.patterns)
        if removed_count > 0:
            self.logger.info(f"Pruned {removed_count} old patterns (>{days_old} days)")

        return removed_count

    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary of knowledge base contents.

        Returns:
            Dictionary with summary statistics
        """
        summary = {
            "patterns_count": len(self.patterns),
            "constraint_weights_count": len(self.constraint_weights),
            "probability_adjustments_count": len(self.probability_adjustments),
            "statistics": asdict(self.statistics) if self.statistics else None,
            "high_confidence_patterns": sum(
                1 for p in self.patterns.values() if p.confidence >= 0.8
            ),
            "avg_pattern_confidence": (
                sum(p.confidence for p in self.patterns.values()) / len(self.patterns)
                if self.patterns else 0.0
            ),
            "avg_pattern_occurrences": (
                sum(p.occurrences for p in self.patterns.values()) / len(self.patterns)
                if self.patterns else 0
            )
        }

        return summary

    def export_patterns(self, output_file: Path) -> bool:
        """
        Export patterns to a file for sharing.

        Args:
            output_file: Path to output file

        Returns:
            True if successful
        """
        try:
            patterns_data = {
                k: asdict(v) for k, v in self.patterns.items()
            }

            export_data = {
                "schema_version": "2.0",
                "export_date": datetime.now().isoformat(),
                "patterns": patterns_data,
                "total_patterns": len(patterns_data)
            }

            with open(output_file, 'w') as f:
                json.dump(export_data, f, indent=2)

            self.logger.info(f"Exported {len(patterns_data)} patterns to {output_file}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export patterns: {e}", exc_info=True)
            return False

    def import_patterns(self, input_file: Path, merge: bool = True) -> int:
        """
        Import patterns from a file.

        Args:
            input_file: Path to input file
            merge: If True, merge with existing; if False, replace

        Returns:
            Number of patterns imported
        """
        try:
            with open(input_file, 'r') as f:
                import_data = json.load(f)

            if not merge:
                self.patterns.clear()

            patterns_data = import_data.get("patterns", {})
            imported_count = 0

            for pattern_id, pattern_dict in patterns_data.items():
                pattern = LearnedPattern(**pattern_dict)
                self.patterns[pattern_id] = pattern
                imported_count += 1

            self.logger.info(f"Imported {imported_count} patterns from {input_file}")
            return imported_count

        except Exception as e:
            self.logger.error(f"Failed to import patterns: {e}", exc_info=True)
            return 0


# Inline tests
if __name__ == "__main__":
    import tempfile
    import shutil

    # Configure logging
    logging.basicConfig(level=logging.INFO)

    print("KnowledgeBase - Basic Tests")
    print("=" * 50)

    # Create temporary directory for testing
    temp_dir = tempfile.mkdtemp()
    print(f"\nUsing temporary directory: {temp_dir}")

    try:
        # Test 1: Initialization
        print("\nTest 1: Initialization")
        kb = KnowledgeBase(temp_dir)
        print(f"Knowledge base created at {kb.storage_dir}")

        # Test 2: Add patterns
        print("\nTest 2: Add Patterns")
        pattern1 = LearnedPattern(
            pattern_id="test_121_h",
            canonical_form="[1,2,1]_h",
            orientation="horizontal",
            occurrences=10,
            success_rate=0.95,
            safe_tiles_relative=[{"dr": -1, "dc": -1}],
            mine_tiles_relative=[{"dr": -1, "dc": 0}],
            confidence=0.90,
            last_updated=datetime.now().isoformat()
        )
        kb.add_pattern(pattern1)
        print(f"Added pattern: {pattern1.pattern_id}")

        # Test 3: Retrieve pattern
        print("\nTest 3: Retrieve Pattern")
        retrieved = kb.get_pattern("test_121_h")
        print(f"Retrieved pattern: {retrieved.pattern_id if retrieved else 'None'}")
        assert retrieved is not None
        assert retrieved.confidence == 0.90

        # Test 4: Update statistics
        print("\nTest 4: Update Statistics")
        kb.update_statistics({
            "total_training_sessions": 5,
            "total_patterns_learned": 1,
            "overall_accuracy": 0.85
        })
        stats = kb.get_statistics()
        print(f"Statistics: {stats.total_training_sessions} sessions, {stats.overall_accuracy:.2%} accuracy")

        # Test 5: Save and load
        print("\nTest 5: Save and Load")
        save_success = kb.save_to_disk(create_backup=False)
        print(f"Save successful: {save_success}")

        # Create new KB and load
        kb2 = KnowledgeBase(temp_dir)
        load_success = kb2.load_from_disk()
        print(f"Load successful: {load_success}")
        print(f"Loaded {len(kb2.patterns)} patterns")

        # Test 6: Summary
        print("\nTest 6: Get Summary")
        summary = kb2.get_summary()
        print(f"Patterns: {summary['patterns_count']}")
        print(f"Avg confidence: {summary['avg_pattern_confidence']:.2f}")

        # Test 7: Pruning
        print("\nTest 7: Pattern Pruning")
        pattern2 = LearnedPattern(
            pattern_id="test_low_conf",
            canonical_form="[1,1]",
            orientation="any",
            occurrences=2,
            success_rate=0.3,
            safe_tiles_relative=[],
            mine_tiles_relative=[],
            confidence=0.3,
            last_updated=datetime.now().isoformat()
        )
        kb2.add_pattern(pattern2)
        print(f"Patterns before pruning: {len(kb2.patterns)}")

        pruned = kb2.prune_low_confidence_patterns(min_confidence=0.5)
        print(f"Pruned {pruned} patterns")
        print(f"Patterns after pruning: {len(kb2.patterns)}")

        print("\nAll tests passed successfully!")

    finally:
        # Cleanup
        shutil.rmtree(temp_dir)
        print(f"\nCleaned up temporary directory")
