"""
RGB Color Calibration System for Minesweeper Analyzer.

This module provides functionality to:
1. Extract reference RGB values from saved screenshots
2. Build color profiles for different tile types
3. Calibrate detection for specific Minesweeper versions
4. Store and load calibration profiles
"""

import cv2
import numpy as np
from PIL import Image
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import json
import logging
from collections import defaultdict


@dataclass
class ColorProfile:
    """RGB color profile for a tile type."""
    name: str
    mean_rgb: Tuple[int, int, int]
    std_rgb: Tuple[int, int, int]
    mean_hsv: Tuple[float, float, float]
    std_hsv: Tuple[float, float, float]
    sample_count: int
    confidence: float = 1.0

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> 'ColorProfile':
        """Create ColorProfile from dictionary."""
        return cls(**data)


@dataclass
class CalibrationData:
    """Complete calibration data for a Minesweeper version."""
    version_name: str
    tile_size: Tuple[int, int]
    profiles: Dict[str, ColorProfile]
    timestamp: str
    accuracy_score: float = 0.0

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            'version_name': self.version_name,
            'tile_size': self.tile_size,
            'profiles': {k: v.to_dict() for k, v in self.profiles.items()},
            'timestamp': self.timestamp,
            'accuracy_score': self.accuracy_score
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'CalibrationData':
        """Create CalibrationData from dictionary."""
        profiles = {k: ColorProfile.from_dict(v)
                   for k, v in data['profiles'].items()}
        return cls(
            version_name=data['version_name'],
            tile_size=tuple(data['tile_size']),
            profiles=profiles,
            timestamp=data['timestamp'],
            accuracy_score=data.get('accuracy_score', 0.0)
        )


class ColorCalibrator:
    """
    Calibrates color detection for Minesweeper tiles.

    This class extracts RGB color profiles from screenshots and uses them
    to improve tile classification accuracy.
    """

    def __init__(
        self,
        calibration_dir: Optional[str] = None,
        auto_load: bool = True
    ):
        """
        Initialize color calibrator.

        Args:
            calibration_dir: Directory to store calibration files
            auto_load: Automatically load existing calibration on init
        """
        self.logger = logging.getLogger(__name__)

        # Setup calibration directory
        if calibration_dir is None:
            calibration_dir = Path(__file__).parent.parent.parent / "calibration"
        self.calibration_dir = Path(calibration_dir)
        self.calibration_dir.mkdir(parents=True, exist_ok=True)

        self.current_calibration: Optional[CalibrationData] = None

        if auto_load:
            self._load_default_calibration()

    def analyze_screenshot(
        self,
        screenshot_path: str,
        tile_annotations: Optional[Dict[Tuple[int, int], str]] = None
    ) -> Dict[str, List[np.ndarray]]:
        """
        Analyze a screenshot to extract tile color samples.

        Args:
            screenshot_path: Path to screenshot image
            tile_annotations: Optional dict mapping (row, col) to tile type
                            e.g., {(0, 0): 'covered', (1, 1): 'number_1'}

        Returns:
            Dictionary mapping tile types to lists of RGB samples
        """
        self.logger.info(f"Analyzing screenshot: {screenshot_path}")

        # Load image
        image = cv2.imread(str(screenshot_path))
        if image is None:
            raise ValueError(f"Failed to load image: {screenshot_path}")

        # Detect grid structure
        from vision.board_detector import BoardDetector
        from PIL import Image as PILImage

        pil_image = PILImage.open(screenshot_path)
        detector = BoardDetector()
        grid_info = detector.detect_grid(pil_image)

        if grid_info is None:
            raise ValueError("Failed to detect grid in screenshot")

        self.logger.info(
            f"Detected grid: {grid_info.rows}x{grid_info.cols}, "
            f"tile size: {grid_info.tile_size}"
        )

        # Extract tiles and classify by appearance
        samples = defaultdict(list)

        for row in range(grid_info.rows):
            for col in range(grid_info.cols):
                x, y = grid_info.tile_positions[row, col]
                w, h = grid_info.tile_size

                # Extract tile with margin
                margin = 2
                x1 = max(0, x - w // 2 + margin)
                y1 = max(0, y - h // 2 + margin)
                x2 = min(image.shape[1], x + w // 2 - margin)
                y2 = min(image.shape[0], y + h // 2 - margin)

                tile = image[y1:y2, x1:x2]

                # Determine tile type
                if tile_annotations and (row, col) in tile_annotations:
                    tile_type = tile_annotations[(row, col)]
                else:
                    tile_type = self._classify_tile_appearance(tile)

                if tile_type:
                    samples[tile_type].append(tile)

        self.logger.info(
            f"Extracted {sum(len(v) for v in samples.values())} tiles "
            f"across {len(samples)} types"
        )

        return samples

    def _classify_tile_appearance(self, tile: np.ndarray) -> Optional[str]:
        """
        Classify tile by visual appearance (basic heuristics).

        Args:
            tile: Tile image in BGR format

        Returns:
            Tile type string or None if uncertain
        """
        if tile.size == 0:
            return None

        # Calculate basic features
        gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
        variance = np.var(gray)
        mean_brightness = np.mean(gray)

        hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)
        mean_saturation = np.mean(hsv[:, :, 1])

        # Covered tile: uniform, grayish, medium brightness
        if variance < 300 and mean_saturation < 50 and 100 < mean_brightness < 200:
            return 'covered'

        # Empty (uncovered): very uniform, light
        if variance < 80 and mean_brightness > 180:
            return 'empty'

        # Flagged: contains red
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])

        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_percentage = (np.count_nonzero(mask1) + np.count_nonzero(mask2)) / tile.size * 3

        if red_percentage > 0.08:
            return 'flagged'

        # Try to detect number by color
        number = self._detect_number_by_color(tile)
        if number > 0:
            return f'number_{number}'

        # Mine: dark pixels, complex edges
        dark_pixels = np.sum(gray < 50)
        dark_percentage = dark_pixels / gray.size

        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.count_nonzero(edges) / edges.size

        if 0.05 < dark_percentage < 0.40 and edge_density > 0.10:
            return 'mine'

        return 'unknown'

    def _detect_number_by_color(self, tile: np.ndarray) -> int:
        """
        Detect number (1-8) by dominant color.

        Args:
            tile: Tile image in BGR format

        Returns:
            Number (1-8) or 0 if not detected
        """
        hsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)

        # Enhanced color ranges for each number
        color_ranges = {
            1: ([100, 120, 80], [130, 255, 255]),    # Blue
            2: ([35, 80, 80], [85, 255, 255]),       # Green
            3: ([0, 120, 120], [15, 255, 255]),      # Red
            4: ([110, 80, 40], [130, 255, 150]),     # Dark Blue
            5: ([0, 80, 40], [15, 255, 150]),        # Dark Red
            6: ([80, 80, 80], [100, 255, 255]),      # Cyan
            7: ([0, 0, 0], [180, 30, 50]),           # Black
            8: ([0, 0, 80], [180, 30, 180])          # Gray
        }

        best_match = 0
        best_percentage = 0.03  # Minimum threshold

        for number, (lower, upper) in color_ranges.items():
            mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
            percentage = np.count_nonzero(mask) / mask.size

            if percentage > best_percentage:
                best_percentage = percentage
                best_match = number

        return best_match

    def build_color_profiles(
        self,
        samples: Dict[str, List[np.ndarray]],
        min_samples: int = 3
    ) -> Dict[str, ColorProfile]:
        """
        Build color profiles from tile samples.

        Args:
            samples: Dictionary mapping tile types to tile images
            min_samples: Minimum number of samples required

        Returns:
            Dictionary of ColorProfile objects
        """
        profiles = {}

        for tile_type, tiles in samples.items():
            if len(tiles) < min_samples:
                self.logger.warning(
                    f"Insufficient samples for {tile_type}: "
                    f"{len(tiles)} < {min_samples}"
                )
                continue

            # Extract color values from all samples
            rgb_values = []
            hsv_values = []

            for tile in tiles:
                # Sample center region of tile (avoid borders)
                h, w = tile.shape[:2]
                center_tile = tile[h//4:3*h//4, w//4:3*w//4]

                if center_tile.size == 0:
                    continue

                # Get mean color
                mean_bgr = cv2.mean(center_tile)[:3]
                rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))
                rgb_values.append(rgb)

                # Convert to HSV
                hsv_tile = cv2.cvtColor(center_tile, cv2.COLOR_BGR2HSV)
                mean_hsv = cv2.mean(hsv_tile)[:3]
                hsv_values.append(mean_hsv)

            if not rgb_values:
                continue

            # Calculate statistics
            rgb_array = np.array(rgb_values)
            hsv_array = np.array(hsv_values)

            mean_rgb = tuple(int(x) for x in np.mean(rgb_array, axis=0).astype(int))
            std_rgb = tuple(int(x) for x in np.std(rgb_array, axis=0).astype(int))
            mean_hsv = tuple(float(x) for x in np.mean(hsv_array, axis=0))
            std_hsv = tuple(float(x) for x in np.std(hsv_array, axis=0))

            # Calculate confidence based on consistency
            avg_std = np.mean(std_rgb)
            confidence = max(0.5, min(1.0, 1.0 - avg_std / 100))

            profile = ColorProfile(
                name=tile_type,
                mean_rgb=mean_rgb,
                std_rgb=std_rgb,
                mean_hsv=mean_hsv,
                std_hsv=std_hsv,
                sample_count=len(tiles),
                confidence=confidence
            )

            profiles[tile_type] = profile

            self.logger.info(
                f"Built profile for {tile_type}: "
                f"RGB={mean_rgb}, samples={len(tiles)}, "
                f"confidence={confidence:.2f}"
            )

        return profiles

    def calibrate_from_screenshots(
        self,
        screenshot_paths: List[str],
        version_name: str = "default",
        tile_annotations: Optional[Dict[str, Dict[Tuple[int, int], str]]] = None
    ) -> CalibrationData:
        """
        Create calibration from multiple screenshots.

        Args:
            screenshot_paths: List of paths to screenshot images
            version_name: Name for this calibration profile
            tile_annotations: Optional annotations per screenshot

        Returns:
            CalibrationData object
        """
        self.logger.info(
            f"Starting calibration '{version_name}' "
            f"from {len(screenshot_paths)} screenshots"
        )

        all_samples = defaultdict(list)
        tile_size = None

        for i, path in enumerate(screenshot_paths):
            try:
                annotations = None
                if tile_annotations and path in tile_annotations:
                    annotations = tile_annotations[path]

                samples = self.analyze_screenshot(path, annotations)

                # Merge samples
                for tile_type, tiles in samples.items():
                    all_samples[tile_type].extend(tiles)

                # Get tile size from first screenshot
                if tile_size is None and samples:
                    first_tile = next(iter(samples.values()))[0]
                    tile_size = (first_tile.shape[1], first_tile.shape[0])

            except Exception as e:
                self.logger.error(f"Failed to analyze {path}: {e}")
                continue

        if not all_samples:
            raise ValueError("No samples extracted from screenshots")

        # Build color profiles
        profiles = self.build_color_profiles(all_samples)

        if not profiles:
            raise ValueError("Failed to build any color profiles")

        # Create calibration data
        from datetime import datetime
        calibration = CalibrationData(
            version_name=version_name,
            tile_size=tile_size or (16, 16),
            profiles=profiles,
            timestamp=datetime.now().isoformat()
        )

        self.current_calibration = calibration
        self.logger.info(
            f"Calibration complete: {len(profiles)} profiles created"
        )

        return calibration

    def save_calibration(
        self,
        calibration: Optional[CalibrationData] = None,
        filename: Optional[str] = None
    ) -> Path:
        """
        Save calibration to file.

        Args:
            calibration: CalibrationData to save (default: current)
            filename: Output filename (default: version_name.json)

        Returns:
            Path to saved file
        """
        if calibration is None:
            calibration = self.current_calibration

        if calibration is None:
            raise ValueError("No calibration data to save")

        if filename is None:
            filename = f"{calibration.version_name}.json"

        filepath = self.calibration_dir / filename

        with open(filepath, 'w') as f:
            json.dump(calibration.to_dict(), f, indent=2)

        self.logger.info(f"Calibration saved to {filepath}")
        return filepath

    def load_calibration(self, filename: str) -> CalibrationData:
        """
        Load calibration from file.

        Args:
            filename: Calibration file name

        Returns:
            CalibrationData object
        """
        filepath = self.calibration_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(f"Calibration file not found: {filepath}")

        with open(filepath, 'r') as f:
            data = json.load(f)

        calibration = CalibrationData.from_dict(data)
        self.current_calibration = calibration

        self.logger.info(
            f"Loaded calibration '{calibration.version_name}' "
            f"with {len(calibration.profiles)} profiles"
        )

        return calibration

    def _load_default_calibration(self):
        """Load default calibration if available."""
        default_path = self.calibration_dir / "default.json"

        if default_path.exists():
            try:
                self.load_calibration("default.json")
            except Exception as e:
                self.logger.warning(f"Failed to load default calibration: {e}")

    def list_calibrations(self) -> List[str]:
        """
        List available calibration files.

        Returns:
            List of calibration filenames
        """
        return [f.name for f in self.calibration_dir.glob("*.json")]

    def match_color_to_profile(
        self,
        tile_rgb: Tuple[int, int, int],
        candidate_profiles: Optional[List[str]] = None
    ) -> Tuple[Optional[str], float]:
        """
        Match a tile color to the best profile.

        Args:
            tile_rgb: RGB color tuple
            candidate_profiles: List of profile names to consider (None = all)

        Returns:
            Tuple of (profile_name, confidence)
        """
        if self.current_calibration is None:
            return None, 0.0

        profiles = self.current_calibration.profiles

        if candidate_profiles:
            profiles = {k: v for k, v in profiles.items()
                       if k in candidate_profiles}

        if not profiles:
            return None, 0.0

        best_match = None
        best_score = 0.0

        for name, profile in profiles.items():
            # Calculate color distance (Euclidean in RGB space)
            distance = np.sqrt(sum(
                (a - b) ** 2
                for a, b in zip(tile_rgb, profile.mean_rgb)
            ))

            # Normalize by standard deviation
            max_distance = np.sqrt(sum(s ** 2 for s in profile.std_rgb)) * 3
            if max_distance == 0:
                max_distance = 1.0

            # Convert distance to similarity score
            similarity = max(0.0, 1.0 - distance / (max_distance + 50))

            # Weight by profile confidence
            score = similarity * profile.confidence

            if score > best_score:
                best_score = score
                best_match = name

        return best_match, best_score

    def get_profile(self, profile_name: str) -> Optional[ColorProfile]:
        """
        Get a specific color profile.

        Args:
            profile_name: Name of the profile

        Returns:
            ColorProfile or None if not found
        """
        if self.current_calibration is None:
            return None

        return self.current_calibration.profiles.get(profile_name)

    def export_profiles_report(self, output_path: Optional[str] = None) -> str:
        """
        Export human-readable calibration report.

        Args:
            output_path: Path to save report (default: prints to console)

        Returns:
            Report text
        """
        if self.current_calibration is None:
            return "No calibration loaded"

        cal = self.current_calibration
        lines = [
            f"Calibration Report: {cal.version_name}",
            f"Timestamp: {cal.timestamp}",
            f"Tile Size: {cal.tile_size[0]}x{cal.tile_size[1]}",
            f"Accuracy Score: {cal.accuracy_score:.2%}",
            "",
            "Color Profiles:",
            "-" * 60
        ]

        for name, profile in sorted(cal.profiles.items()):
            lines.extend([
                f"\n{name.upper()}",
                f"  Mean RGB: {profile.mean_rgb}",
                f"  Std RGB:  {profile.std_rgb}",
                f"  Mean HSV: ({profile.mean_hsv[0]:.1f}, "
                f"{profile.mean_hsv[1]:.1f}, {profile.mean_hsv[2]:.1f})",
                f"  Samples: {profile.sample_count}",
                f"  Confidence: {profile.confidence:.2%}"
            ])

        report = "\n".join(lines)

        if output_path:
            with open(output_path, 'w') as f:
                f.write(report)
            self.logger.info(f"Report saved to {output_path}")

        return report
