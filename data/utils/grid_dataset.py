"""
Grid dataset utilities for exporting and importing annotated grid data.

Handles saving/loading of manually annotated grid lines as training datasets.
"""

import json
import numpy as np
from PIL import Image
import cv2
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, Tuple, List
import logging


class GridDatasetManager:
    """Manager for grid annotation datasets."""

    def __init__(self, dataset_dir: Optional[str] = None):
        """
        Initialize dataset manager.

        Args:
            dataset_dir: Directory to store datasets (default: data/grid_datasets)
        """
        self.logger = logging.getLogger(__name__)

        if dataset_dir is None:
            # Use default directory
            self.dataset_dir = Path(__file__).parent.parent / "grid_datasets"
        else:
            self.dataset_dir = Path(dataset_dir)

        # Create directory if it doesn't exist
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        self.logger.info(f"Dataset directory: {self.dataset_dir}")

    def export_dataset(
        self,
        image: Image.Image,
        h_lines: np.ndarray,
        v_lines: np.ndarray,
        screenshot_path: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Export annotated grid as dataset with JSON metadata.

        Args:
            image: PIL Image
            h_lines: Horizontal line positions
            v_lines: Vertical line positions
            screenshot_path: Optional path to original screenshot
            metadata: Optional additional metadata

        Returns:
            Path to exported JSON file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Calculate grid properties
        rows = len(h_lines) - 1
        cols = len(v_lines) - 1

        # Calculate average tile size
        tile_width = 0
        tile_height = 0
        if len(v_lines) > 1:
            tile_width = int(np.mean(np.diff(sorted(v_lines))))
        if len(h_lines) > 1:
            tile_height = int(np.mean(np.diff(sorted(h_lines))))

        # Save image
        image_filename = f"grid_annotation_{timestamp}.png"
        image_path = self.dataset_dir / image_filename
        image.save(image_path)
        self.logger.info(f"Saved image: {image_path}")

        # Create JSON metadata
        dataset = {
            "image_path": str(image_path),
            "original_screenshot": str(screenshot_path) if screenshot_path else None,
            "grid_type": "manual",
            "horizontal_lines": h_lines.tolist(),
            "vertical_lines": v_lines.tolist(),
            "grid_size": {
                "rows": rows,
                "cols": cols
            },
            "tile_size": {
                "width": tile_width,
                "height": tile_height
            },
            "image_dimensions": {
                "width": image.width,
                "height": image.height
            },
            "timestamp": datetime.now().isoformat(),
            "annotator": "manual"
        }

        # Add any additional metadata
        if metadata:
            dataset["metadata"] = metadata

        # Save JSON
        json_filename = f"grid_annotation_{timestamp}.json"
        json_path = self.dataset_dir / json_filename
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, indent=2)

        self.logger.info(f"Exported dataset: {json_path}")
        return str(json_path)

    def load_dataset(self, json_path: str) -> Dict:
        """
        Load dataset from JSON file.

        Args:
            json_path: Path to JSON file

        Returns:
            Dataset dictionary
        """
        with open(json_path, 'r', encoding='utf-8') as f:
            dataset = json.load(f)

        # Convert lists back to numpy arrays
        if 'horizontal_lines' in dataset:
            dataset['horizontal_lines'] = np.array(dataset['horizontal_lines'])
        if 'vertical_lines' in dataset:
            dataset['vertical_lines'] = np.array(dataset['vertical_lines'])

        self.logger.info(f"Loaded dataset: {json_path}")
        return dataset

    def save_annotated_image(
        self,
        image: Image.Image,
        h_lines: np.ndarray,
        v_lines: np.ndarray,
        line_thickness: int = 2,
        user_line_color: Tuple[int, int, int] = (0, 255, 0),
        auto_line_color: Optional[Tuple[int, int, int]] = None,
        auto_h_lines: Optional[np.ndarray] = None,
        auto_v_lines: Optional[np.ndarray] = None
    ) -> str:
        """
        Save image with annotated grid lines drawn.

        Args:
            image: PIL Image
            h_lines: Horizontal line positions
            v_lines: Vertical line positions
            line_thickness: Thickness of grid lines
            user_line_color: BGR color for user-drawn lines (default: green)
            auto_line_color: Optional BGR color for auto-detected lines
            auto_h_lines: Optional auto-detected horizontal lines
            auto_v_lines: Optional auto-detected vertical lines

        Returns:
            Path to saved image
        """
        # Convert PIL to OpenCV format
        img_array = np.array(image)
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        # Draw auto-detected lines first (if provided)
        if auto_line_color and auto_h_lines is not None:
            for y in auto_h_lines:
                cv2.line(
                    img_bgr,
                    (0, int(y)),
                    (img_bgr.shape[1] - 1, int(y)),
                    auto_line_color,
                    1,
                    cv2.LINE_AA
                )

        if auto_line_color and auto_v_lines is not None:
            for x in auto_v_lines:
                cv2.line(
                    img_bgr,
                    (int(x), 0),
                    (int(x), img_bgr.shape[0] - 1),
                    auto_line_color,
                    1,
                    cv2.LINE_AA
                )

        # Draw user lines
        for y in h_lines:
            cv2.line(
                img_bgr,
                (0, int(y)),
                (img_bgr.shape[1] - 1, int(y)),
                user_line_color,
                line_thickness,
                cv2.LINE_AA
            )

        for x in v_lines:
            cv2.line(
                img_bgr,
                (int(x), 0),
                (int(x), img_bgr.shape[0] - 1),
                user_line_color,
                line_thickness,
                cv2.LINE_AA
            )

        # Save image
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"annotated_grid_{timestamp}.png"
        output_path = self.dataset_dir / filename

        cv2.imwrite(str(output_path), img_bgr)
        self.logger.info(f"Saved annotated image: {output_path}")

        return str(output_path)

    def list_datasets(self) -> List[str]:
        """
        List all dataset JSON files in the dataset directory.

        Returns:
            List of JSON file paths
        """
        json_files = list(self.dataset_dir.glob("*.json"))
        return [str(f) for f in sorted(json_files, reverse=True)]

    def get_dataset_summary(self, json_path: str) -> Dict:
        """
        Get summary information from a dataset.

        Args:
            json_path: Path to JSON file

        Returns:
            Summary dictionary
        """
        dataset = self.load_dataset(json_path)

        summary = {
            "filename": Path(json_path).name,
            "timestamp": dataset.get("timestamp", "Unknown"),
            "grid_size": f"{dataset['grid_size']['rows']}x{dataset['grid_size']['cols']}",
            "tile_size": f"{dataset['tile_size']['width']}x{dataset['tile_size']['height']}",
            "image_dimensions": f"{dataset['image_dimensions']['width']}x{dataset['image_dimensions']['height']}",
            "grid_type": dataset.get("grid_type", "unknown"),
            "annotator": dataset.get("annotator", "unknown")
        }

        return summary

    def create_training_batch(
        self,
        json_paths: List[str],
        output_file: str
    ) -> str:
        """
        Combine multiple datasets into a training batch.

        Args:
            json_paths: List of dataset JSON file paths
            output_file: Output file path for combined batch

        Returns:
            Path to batch file
        """
        batch = {
            "version": "1.0",
            "created": datetime.now().isoformat(),
            "dataset_count": len(json_paths),
            "datasets": []
        }

        for json_path in json_paths:
            dataset = self.load_dataset(json_path)
            batch["datasets"].append({
                "path": json_path,
                "grid_size": dataset["grid_size"],
                "tile_size": dataset["tile_size"],
                "timestamp": dataset.get("timestamp", "Unknown")
            })

        # Save batch file
        output_path = Path(output_file)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(batch, f, indent=2)

        self.logger.info(f"Created training batch: {output_path}")
        return str(output_path)

    def validate_dataset(self, json_path: str) -> Tuple[bool, List[str]]:
        """
        Validate dataset integrity.

        Args:
            json_path: Path to JSON file

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        try:
            dataset = self.load_dataset(json_path)

            # Check required fields
            required_fields = [
                "image_path", "grid_type", "horizontal_lines", "vertical_lines",
                "grid_size", "tile_size", "timestamp"
            ]

            for field in required_fields:
                if field not in dataset:
                    errors.append(f"Missing required field: {field}")

            # Check if image exists
            if "image_path" in dataset:
                image_path = Path(dataset["image_path"])
                if not image_path.exists():
                    errors.append(f"Image file not found: {image_path}")

            # Check grid consistency
            if "horizontal_lines" in dataset and "vertical_lines" in dataset:
                h_lines = dataset["horizontal_lines"]
                v_lines = dataset["vertical_lines"]

                if len(h_lines) < 2:
                    errors.append("Must have at least 2 horizontal lines")
                if len(v_lines) < 2:
                    errors.append("Must have at least 2 vertical lines")

                # Check if lines are sorted
                if not np.all(np.diff(h_lines) > 0):
                    errors.append("Horizontal lines not properly sorted")
                if not np.all(np.diff(v_lines) > 0):
                    errors.append("Vertical lines not properly sorted")

            # Check grid size matches
            if "grid_size" in dataset:
                expected_rows = len(dataset.get("horizontal_lines", [])) - 1
                expected_cols = len(dataset.get("vertical_lines", [])) - 1

                if dataset["grid_size"]["rows"] != expected_rows:
                    errors.append(f"Grid rows mismatch: {dataset['grid_size']['rows']} vs {expected_rows}")
                if dataset["grid_size"]["cols"] != expected_cols:
                    errors.append(f"Grid cols mismatch: {dataset['grid_size']['cols']} vs {expected_cols}")

        except Exception as e:
            errors.append(f"Error loading dataset: {str(e)}")

        is_valid = len(errors) == 0
        return is_valid, errors

    def export_to_csv(self, json_paths: List[str], output_csv: str):
        """
        Export multiple datasets to CSV format for analysis.

        Args:
            json_paths: List of dataset JSON file paths
            output_csv: Output CSV file path
        """
        import csv

        with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'filename', 'timestamp', 'rows', 'cols', 'tile_width', 'tile_height',
                'image_width', 'image_height', 'grid_type', 'annotator'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for json_path in json_paths:
                try:
                    dataset = self.load_dataset(json_path)
                    row = {
                        'filename': Path(json_path).name,
                        'timestamp': dataset.get('timestamp', ''),
                        'rows': dataset['grid_size']['rows'],
                        'cols': dataset['grid_size']['cols'],
                        'tile_width': dataset['tile_size']['width'],
                        'tile_height': dataset['tile_size']['height'],
                        'image_width': dataset['image_dimensions']['width'],
                        'image_height': dataset['image_dimensions']['height'],
                        'grid_type': dataset.get('grid_type', ''),
                        'annotator': dataset.get('annotator', '')
                    }
                    writer.writerow(row)
                except Exception as e:
                    self.logger.error(f"Error processing {json_path}: {e}")

        self.logger.info(f"Exported to CSV: {output_csv}")
