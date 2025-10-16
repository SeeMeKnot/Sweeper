"""
Tile classification module.

Classifies individual minesweeper tiles using hybrid approach:
- Computer vision (color detection, pattern matching)
- OCR (EasyOCR for digit recognition)
- Fallback strategies for robustness
"""

import cv2
import numpy as np
from PIL import Image
from dataclasses import dataclass
from typing import Dict, Optional, Tuple
from enum import Enum
import logging
from pathlib import Path

# OCR imports (lazy loading for performance)
_EASYOCR_AVAILABLE = False
_EASYOCR_READER = None

try:
    import easyocr
    _EASYOCR_AVAILABLE = True
except ImportError:
    pass


class TileState(Enum):
    """Possible tile states."""
    COVERED = "covered"
    UNCOVERED = "uncovered"
    FLAGGED = "flagged"
    MINE = "mine"
    EXPLODED = "exploded"


@dataclass
class TileInfo:
    """Information about a classified tile."""
    state: TileState
    value: int  # 0-8 for numbers, -1 for mine, -2 for unknown
    confidence: float  # 0.0 to 1.0
    method: str = "cv"  # Detection method: 'cv', 'ocr', 'hybrid'


class TileClassifier:
    """Classifies minesweeper tiles using hybrid CV and OCR approach."""

    def __init__(
        self,
        template_dir: Optional[str] = None,
        use_ocr: bool = True,
        ocr_confidence_threshold: float = 0.5,
        prefer_ocr: bool = False,
        ocr_languages: Optional[list] = None,
        use_color_calibration: bool = True,
        calibration_dir: Optional[str] = None
    ):
        """
        Initialize tile classifier.

        Args:
            template_dir: Directory containing template images
            use_ocr: Whether to enable OCR for digit recognition
            ocr_confidence_threshold: Minimum confidence for OCR results (0.0-1.0)
            prefer_ocr: If True, try OCR before CV methods
            ocr_languages: List of language codes for OCR (default: ['en'])
            use_color_calibration: Use RGB color profiles for classification
            calibration_dir: Directory for calibration files
        """
        self.logger = logging.getLogger(__name__)
        self.templates: Dict[str, np.ndarray] = {}
        self.use_ocr = use_ocr and _EASYOCR_AVAILABLE
        self.ocr_confidence_threshold = ocr_confidence_threshold
        self.prefer_ocr = prefer_ocr
        self.ocr_languages = ocr_languages or ['en']

        # Color calibration
        self.use_color_calibration = use_color_calibration
        self._color_calibrator = None

        if self.use_color_calibration:
            try:
                from vision.color_calibrator import ColorCalibrator
                self._color_calibrator = ColorCalibrator(
                    calibration_dir=calibration_dir,
                    auto_load=True
                )
                self.logger.info("Color calibration enabled")
            except Exception as e:
                self.logger.warning(f"Failed to initialize color calibration: {e}")
                self.use_color_calibration = False

        # Training data loader - loads user-labeled training data
        self._training_loader = None
        try:
            from utils.training_data_loader import get_training_loader
            self._training_loader = get_training_loader()
            if self._training_loader.has_training_data():
                self.logger.info("Loaded user training data:")
                self.logger.info(self._training_loader.get_training_summary())
        except Exception as e:
            self.logger.warning(f"Failed to load training data: {e}")

        # Initialize OCR reader (lazy loading)
        self._ocr_reader = None

        if self.use_ocr:
            if _EASYOCR_AVAILABLE:
                self.logger.info("OCR enabled with EasyOCR")
            else:
                self.logger.warning(
                    "OCR requested but EasyOCR not available. "
                    "Install with: pip install easyocr"
                )
                self.use_ocr = False

        if template_dir:
            self._load_templates(template_dir)
        else:
            self.logger.warning("No template directory provided")

    def classify_tile(self, tile_image: np.ndarray, log_position: str = "") -> TileInfo:
        """
        Classify a single tile using hybrid CV, OCR, training data, and color calibration.

        Args:
            tile_image: Image of the tile (BGR format)
            log_position: Optional position string for debugging (e.g., "(3,5)")

        Returns:
            TileInfo with classification results
        """
        # Check if covered FIRST (unambiguous state)
        if self.is_covered(tile_image):
            return TileInfo(TileState.COVERED, -2, 0.9, method="cv")

        # Try template matching FIRST (highest accuracy: 95-100%)
        if self.templates:
            template_result = self._classify_by_template_matching(tile_image)
            if template_result and template_result.confidence >= 0.85:
                self.logger.debug(
                    f"Tile {log_position}: Template match: "
                    f"{template_result.state.value}={template_result.value} "
                    f"(conf={template_result.confidence:.2f})"
                )
                return template_result

        # Try user training data BEFORE CV flag check
        # This prevents number 3 (red) from being confused with flags (red emoji)
        # You have 137 flag samples and 126 number 3 samples - use them first!
        if self._training_loader and self._training_loader.has_training_data():
            training_result = self._classify_by_training_data(tile_image)
            if training_result:
                # Training data can distinguish flag vs 3 by RGB color
                if training_result.confidence < 0.75:
                    self.logger.debug(
                        f"Tile {log_position}: Training data result with LOW confidence: "
                        f"{training_result.state.value}={training_result.value} "
                        f"(conf={training_result.confidence:.2f})"
                    )
                return training_result

        # Check if flagged (now as fallback for untrained flags)
        # Improved to avoid confusion with red numbers
        if self.is_flagged(tile_image):
            return TileInfo(TileState.FLAGGED, -1, 0.9, method="cv")

        # Try color calibration if available
        if self.use_color_calibration and self._color_calibrator:
            color_result = self._classify_by_color_profile(tile_image)
            if color_result and color_result.confidence >= 0.8:
                return color_result

        # Check if mine (BEFORE number recognition to avoid mines being classified as number 7)
        # Mines have dark symbols and should be checked early
        if self.is_mine(tile_image):
            self.logger.debug(f"Tile {log_position} classified as MINE")
            return TileInfo(TileState.MINE, -1, 0.9, method="cv")

        # Try OCR first for number recognition (most accurate)
        if self.use_ocr and self.prefer_ocr:
            ocr_result = self._recognize_with_ocr(tile_image)
            if ocr_result['confidence'] >= self.ocr_confidence_threshold and ocr_result['value'] >= 0:
                if ocr_result['confidence'] < 0.75:
                    self.logger.debug(
                        f"Tile {log_position}: OCR result with LOW confidence: "
                        f"number {ocr_result['value']} (conf={ocr_result['confidence']:.2f})"
                    )
                return TileInfo(
                    TileState.UNCOVERED,
                    ocr_result['value'],
                    ocr_result['confidence'],
                    method='ocr'
                )

        # Try to recognize number with hybrid approach (CV + OCR)
        result = self.recognize_number_hybrid(tile_image)

        if result['value'] >= 0:
            if result['confidence'] < 0.75:
                self.logger.debug(
                    f"Tile {log_position}: Hybrid result with LOW confidence: "
                    f"number {result['value']} (conf={result['confidence']:.2f}, method={result['method']})"
                )
            return TileInfo(
                TileState.UNCOVERED,
                result['value'],
                result['confidence'],
                method=result['method']
            )

        # Use color profile as fallback
        if self.use_color_calibration and self._color_calibrator:
            color_result = self._classify_by_color_profile(tile_image)
            if color_result:
                if color_result.confidence < 0.75:
                    self.logger.debug(
                        f"Tile {log_position}: Color fallback with LOW confidence: "
                        f"{color_result.state.value}={color_result.value} (conf={color_result.confidence:.2f})"
                    )
                return color_result

        # Unknown - log this failure
        self.logger.warning(
            f"Tile {log_position}: ALL classification methods FAILED - defaulting to uncovered/unknown"
        )
        return TileInfo(TileState.UNCOVERED, -2, 0.5, method="failed")

    def is_covered(self, tile_image: np.ndarray) -> bool:
        """
        Check if tile is covered (unclicked).

        Args:
            tile_image: Tile image in BGR format

        Returns:
            True if tile is covered
        """
        # Calculate features
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        variance = np.var(gray)

        hsv = cv2.cvtColor(tile_image, cv2.COLOR_BGR2HSV)
        mean_saturation = np.mean(hsv[:, :, 1])
        mean_value = np.mean(hsv[:, :, 2])

        # Get mean RGB for color matching
        mean_bgr = cv2.mean(tile_image)[:3]
        mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])

        # Calculate dark pixel percentage (key distinguishing feature)
        dark_pixels = np.sum(gray < 50)
        dark_percentage = dark_pixels / gray.size

        # ACCURATE calibration from reference images (Covered.jpg & Empty.jpg):
        # Covered RGB: (74, 83, 90) - LIGHTER/BRIGHTER
        # Empty RGB: (54, 63, 70) - DARKER
        # Covered Saturation: 49.58 - LOWER than empty (58.03)
        # Empty Saturation: 58.03 - HIGHER than covered
        # Covered Dark%: 21.35% - MUCH MORE than empty (0.19%)
        # Empty Dark%: 0.19% - Almost NONE
        # Covered Value: 90.71 - BRIGHTER than empty (70.88)
        # Empty Value: 70.88 - DARKER than covered

        covered_rgb = np.array([74, 83, 90])
        empty_rgb = np.array([54, 63, 70])

        covered_distance = np.linalg.norm(mean_rgb - covered_rgb)
        empty_distance = np.linalg.norm(mean_rgb - empty_rgb)

        # EXPLICIT EXCLUSION: If tile is closer to empty RGB, it's NOT covered
        # RGB distance between them is 34.18 units - very distinguishable!
        if empty_distance < covered_distance:
            return False

        # Check if RGB is close to calibrated covered color
        # Using tighter threshold since covered is lighter
        is_covered_color = covered_distance < 20

        # Covered tiles have LOWER saturation than empty
        # Boundary at 53.8: Covered < 54, Empty >= 54
        has_lower_saturation = 35 < mean_saturation < 54

        # KEY DISCRIMINATOR: Covered has MUCH MORE dark pixels than empty!
        # Covered: 21.35%, Empty: 0.19%
        # Boundary at 10.77%: Covered > 10%, Empty < 10%
        has_more_dark_pixels = 0.10 < dark_percentage < 0.35

        # Covered tiles are BRIGHTER than empty
        # Covered: 90.71, Empty: 70.88, Boundary: 80.79
        is_bright = 80 < mean_value < 105

        # Covered if: matches RGB + LOWER saturation + MORE dark pixels + BRIGHTER
        # This distinguishes from empty (higher saturation, fewer dark pixels, darker) and numbers (much higher saturation)
        return is_covered_color and has_lower_saturation and has_more_dark_pixels and is_bright

    def is_flagged(self, tile_image: np.ndarray) -> bool:
        """
        Check if tile is flagged using SHAPE DETECTION.

        Uses contour analysis to detect the triangular flag shape.
        This avoids confusion with red numbers (like 3) which use similar colors.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            True if tile is flagged
        """
        # Convert to grayscale and HSV
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(tile_image, cv2.COLOR_BGR2HSV)

        # First check: Must have red pixels (flag is red)
        # Red color ranges in HSV (red wraps around at 0/180)
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])

        # Create masks for red regions
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(mask1, mask2)

        # Calculate percentage of red pixels
        red_percentage = np.count_nonzero(red_mask) / red_mask.size

        # Must have some red pixels (emoji flag)
        if red_percentage < 0.08:
            return False

        # SHAPE DETECTION: Look for triangular flag shape
        # Apply edge detection to find the flag outline
        edges = cv2.Canny(gray, 30, 100)

        # Find contours in the edge image
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            return False

        # Analyze contours to find flag-like shapes
        for contour in contours:
            # Get contour area
            area = cv2.contourArea(contour)

            # Skip tiny contours (noise)
            if area < 20:
                continue

            # Get approximate polygon
            perimeter = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.04 * perimeter, True)

            # Flags typically have 3-5 vertices (triangular shape with some variation)
            num_vertices = len(approx)

            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = float(w) / h if h > 0 else 0

            # Get convexity (flags are mostly convex)
            hull = cv2.convexHull(contour)
            hull_area = cv2.contourArea(hull)
            solidity = area / hull_area if hull_area > 0 else 0

            # FLAG SHAPE CHARACTERISTICS:
            # 1. Triangular or flag-like shape (3-6 vertices)
            # 2. Aspect ratio between 0.6-1.5 (roughly square-ish to slightly wide)
            # 3. Moderate solidity (0.5-0.9) - not perfectly solid, has some concavity
            # 4. Reasonable area (not too small)

            is_triangular = 3 <= num_vertices <= 6
            is_flag_aspect = 0.6 <= aspect_ratio <= 1.5
            is_flag_solidity = 0.5 <= solidity <= 0.9
            has_reasonable_area = area >= 20

            if is_triangular and is_flag_aspect and is_flag_solidity and has_reasonable_area:
                self.logger.debug(
                    f"Flag shape detected: vertices={num_vertices}, "
                    f"aspect={aspect_ratio:.2f}, solidity={solidity:.2f}, area={area:.0f}"
                )
                return True

        # No flag shape found
        return False

    def is_mine(self, tile_image: np.ndarray) -> bool:
        """
        Check if tile is a mine.

        Mines have a distinctive black star/bomb symbol on a gray background.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            True if tile is a mine
        """
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)

        # Get mean RGB - mines are VERY DARK overall
        mean_bgr = cv2.mean(tile_image)[:3]
        mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])
        mean_gray = np.mean(gray)

        # Mines are MUCH darker than other tiles
        # RGB around (41, 45, 49) based on actual mine samples
        # Compare to covered tiles: RGB ~(71, 82, 87) - much lighter
        # Compare to numbers: RGB 70-90+ - much lighter
        is_very_dark = mean_gray < 60  # Darker than 60 (mines are ~45)

        # Check for high variance (mine symbol creates texture)
        variance = np.var(gray)
        has_texture = variance > 500  # Mine symbols have edges

        # Count very dark pixels (the mine symbol itself)
        very_dark_pixels = np.sum(gray < 80)
        dark_percentage = very_dark_pixels / gray.size

        # Mines have LOTS of dark pixels (>60% of tile is dark)
        has_dark_symbol = dark_percentage > 0.60

        # Check edge density (mines have star/bomb shape with many edges)
        edges = cv2.Canny(gray, 30, 100)
        edge_density = np.count_nonzero(edges) / edges.size

        # Mines have moderate edge density from the symbol outline
        has_edges = edge_density > 0.05

        # Mine detection criteria:
        # 1. Very dark overall (distinguishes from everything else)
        # 2. Has texture/variance (distinguishes from solid dark tiles)
        # 3. High percentage of dark pixels
        # 4. Has edges (symbol outline)

        is_mine = is_very_dark and has_texture and has_dark_symbol and has_edges

        if is_mine:
            self.logger.debug(
                f"Mine detected: mean_gray={mean_gray:.1f}, variance={variance:.0f}, "
                f"dark%={dark_percentage:.2f}, edges={edge_density:.3f}"
            )

        return is_mine

    def detect_number_by_shape(self, tile_image: np.ndarray) -> Dict:
        """
        Detect number (0-8) using shape characteristics.

        Returns shape features that can be used to verify RGB-based classification.
        Each digit has unique shape properties (loops, endpoints, aspect ratio, etc.)

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Dictionary with:
                - 'detected_numbers': list of possible numbers based on shape
                - 'confidence': float (0.0-1.0)
                - 'features': dict of shape features found
        """
        # Convert to grayscale
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)

        # Check if empty (0) first
        mean_gray = np.mean(gray)
        variance = np.var(gray)

        # Empty tiles have low variance and medium brightness
        if variance < 100 and 70 < mean_gray < 95:
            return {
                'detected_numbers': [0],
                'confidence': 0.9,
                'features': {'type': 'empty', 'variance': float(variance)}
            }

        # Apply edge detection to find the digit outline
        edges = cv2.Canny(gray, 50, 150)

        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            return {'detected_numbers': [], 'confidence': 0.0, 'features': {}}

        # Get the largest contour (the digit)
        main_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(main_contour)

        # Skip if contour is too small (noise)
        if area < 30:
            return {'detected_numbers': [], 'confidence': 0.0, 'features': {}}

        # Extract shape features
        perimeter = cv2.arcLength(main_contour, True)
        approx = cv2.approxPolyDP(main_contour, 0.02 * perimeter, True)

        # Bounding rectangle
        x, y, w, h = cv2.boundingRect(main_contour)
        aspect_ratio = float(w) / h if h > 0 else 0

        # Convex hull and solidity
        hull = cv2.convexHull(main_contour)
        hull_area = cv2.contourArea(hull)
        solidity = area / hull_area if hull_area > 0 else 0

        # Extent (area/bounding box area)
        rect_area = w * h
        extent = area / rect_area if rect_area > 0 else 0

        # Count holes (for 0, 4, 6, 8, 9)
        # Use hierarchy to detect enclosed regions
        _, hierarchy = cv2.findContours(edges, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        num_holes = 0
        if hierarchy is not None:
            num_holes = np.sum(hierarchy[0, :, 3] >= 0)  # Count child contours

        # Circularity (4π*area/perimeter²) - measures roundness
        circularity = 4 * np.pi * area / (perimeter * perimeter) if perimeter > 0 else 0

        # Collect features - convert numpy types to Python types for JSON serialization
        features = {
            'area': float(area),
            'perimeter': float(perimeter),
            'aspect_ratio': float(aspect_ratio),
            'solidity': float(solidity),
            'extent': float(extent),
            'num_holes': int(num_holes),
            'circularity': float(circularity),
            'num_vertices': int(len(approx))
        }

        # Match features to digits
        # Shape characteristics for each number:
        possible_numbers = []
        confidence_scores = {}

        # Number 1: Vertical line, high aspect ratio (tall and thin)
        if 0.2 <= aspect_ratio <= 0.5 and solidity > 0.8 and num_holes == 0:
            possible_numbers.append(1)
            confidence_scores[1] = 0.8

        # Number 2: S-shaped, moderate aspect ratio, no holes
        if 0.5 <= aspect_ratio <= 0.8 and solidity < 0.7 and num_holes == 0:
            possible_numbers.append(2)
            confidence_scores[2] = 0.7

        # Number 3: Two curves, moderate aspect ratio, no holes, low solidity
        if 0.5 <= aspect_ratio <= 0.8 and solidity < 0.6 and num_holes == 0:
            possible_numbers.append(3)
            confidence_scores[3] = 0.7

        # Number 4: Angular shape, often has enclosed region, moderate aspect ratio
        if 0.6 <= aspect_ratio <= 0.9 and (num_holes >= 1 or solidity < 0.65):
            possible_numbers.append(4)
            confidence_scores[4] = 0.7

        # Number 5: S-shaped like 2, but different proportions
        if 0.5 <= aspect_ratio <= 0.8 and solidity < 0.7 and num_holes == 0:
            possible_numbers.append(5)
            confidence_scores[5] = 0.6  # Lower confidence, similar to 2

        # Number 6: Loop at bottom, one hole, round at bottom
        if num_holes >= 1 and circularity > 0.3 and aspect_ratio > 0.6:
            possible_numbers.append(6)
            confidence_scores[6] = 0.75

        # Number 7: Angular top, vertical line, low solidity
        if 0.4 <= aspect_ratio <= 0.7 and solidity < 0.6 and num_holes == 0:
            possible_numbers.append(7)
            confidence_scores[7] = 0.65

        # Number 8: Two loops, high circularity, often 2+ holes
        if num_holes >= 2 and circularity > 0.4:
            possible_numbers.append(8)
            confidence_scores[8] = 0.8
        elif num_holes >= 1 and circularity > 0.5 and 0.6 <= aspect_ratio <= 0.9:
            possible_numbers.append(8)
            confidence_scores[8] = 0.7

        # Calculate overall confidence
        if possible_numbers:
            # Use highest confidence score
            confidence = max(confidence_scores.get(n, 0.5) for n in possible_numbers)
        else:
            confidence = 0.0

        return {
            'detected_numbers': possible_numbers,
            'confidence': confidence,
            'features': features
        }

    def recognize_number(self, tile_image: np.ndarray) -> int:
        """
        Recognize number on tile (0-8) using CV methods only.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Number (0-8) or -1 if no number recognized
        """
        # Check if tile is empty first
        if self._is_empty_tile(tile_image):
            return 0

        # Detect number by color
        # Each number typically has a distinct color:
        # 1 = Blue, 2 = Green, 3 = Red, 4 = Dark Blue,
        # 5 = Dark Red, 6 = Cyan, 7 = Black, 8 = Gray

        number = self._recognize_by_color(tile_image)
        if number > 0:
            return number

        # Fallback: try to detect by density of colored pixels
        return self._recognize_by_density(tile_image)

    def recognize_number_hybrid(self, tile_image: np.ndarray) -> Dict:
        """
        Recognize number using hybrid CV + OCR approach.

        This method combines computer vision and OCR for robust digit recognition.
        It returns the result with highest confidence or uses voting between methods.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Dictionary with keys:
                - 'value': int (0-8) or -1 if not recognized
                - 'confidence': float (0.0-1.0)
                - 'method': str ('cv', 'ocr', or 'hybrid')
        """
        # Check if empty first (always use CV for this)
        if self._is_empty_tile(tile_image):
            return {'value': 0, 'confidence': 0.95, 'method': 'cv'}

        cv_result = None
        ocr_result = None

        # Try OCR first if preferred
        if self.prefer_ocr and self.use_ocr:
            ocr_result = self._recognize_with_ocr(tile_image)
            if ocr_result['confidence'] >= self.ocr_confidence_threshold:
                return ocr_result

        # Try CV method
        cv_number = self.recognize_number(tile_image)
        if cv_number >= 0:
            cv_result = {'value': cv_number, 'confidence': 0.75, 'method': 'cv'}

        # Try OCR if not already tried and CV failed or has low confidence
        if self.use_ocr and (not self.prefer_ocr or cv_number < 0):
            ocr_result = self._recognize_with_ocr(tile_image)

        # Decision logic: choose best result
        return self._merge_recognition_results(cv_result, ocr_result)

    def _recognize_with_ocr(self, tile_image: np.ndarray) -> Dict:
        """
        Recognize digit using OCR.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Dictionary with value, confidence, and method
        """
        if not self.use_ocr:
            return {'value': -1, 'confidence': 0.0, 'method': 'ocr'}

        try:
            # Initialize OCR reader if needed (lazy loading)
            if self._ocr_reader is None:
                self._ocr_reader = self._get_ocr_reader()

            # Preprocess image for OCR
            preprocessed = self._preprocess_for_ocr(tile_image)

            # Run OCR
            results = self._ocr_reader.readtext(
                preprocessed,
                allowlist='012345678',  # Only allow minesweeper digits
                detail=1,
                paragraph=False
            )

            if not results:
                return {'value': -1, 'confidence': 0.0, 'method': 'ocr'}

            # Get best result
            best_result = max(results, key=lambda x: x[1])
            text, confidence = best_result[1], best_result[2]

            # Validate and parse result
            if text.isdigit() and len(text) == 1:
                digit = int(text)
                if 0 <= digit <= 8:
                    self.logger.debug(
                        f"OCR recognized digit: {digit} "
                        f"(confidence: {confidence:.2f})"
                    )
                    return {
                        'value': digit,
                        'confidence': confidence,
                        'method': 'ocr'
                    }

            return {'value': -1, 'confidence': 0.0, 'method': 'ocr'}

        except Exception as e:
            self.logger.warning(f"OCR recognition failed: {e}")
            return {'value': -1, 'confidence': 0.0, 'method': 'ocr'}

    def _preprocess_for_ocr(self, tile_image: np.ndarray) -> np.ndarray:
        """
        Preprocess tile image to improve OCR accuracy.

        Enhanced preprocessing for small tiles (16-23 pixels).

        Args:
            tile_image: Input tile image in BGR format

        Returns:
            Preprocessed image optimized for OCR
        """
        # Convert to grayscale
        if len(tile_image.shape) == 3:
            gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = tile_image.copy()

        # Aggressive upscaling for small tiles (target 64x64 for better OCR)
        height, width = gray.shape
        target_size = 64
        if height < target_size or width < target_size:
            scale = max(target_size / height, target_size / width)
            # Use scale of at least 3x for very small tiles
            scale = max(scale, 3.0)
            new_width = int(width * scale)
            new_height = int(height * scale)
            # Use INTER_CUBIC for upscaling (better quality)
            gray = cv2.resize(gray, (new_width, new_height),
                            interpolation=cv2.INTER_CUBIC)

        # Apply bilateral filter to reduce noise while preserving edges
        denoised = cv2.bilateralFilter(gray, 9, 75, 75)

        # Enhance contrast with CLAHE (increased clip limit for better contrast)
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(4, 4))
        enhanced = clahe.apply(denoised)

        # Apply morphological operations to thicken digits
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        morphed = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel)

        # Sharpen the image (stronger sharpening)
        sharpen_kernel = np.array([
            [-1, -1, -1],
            [-1,  9, -1],
            [-1, -1, -1]
        ])
        sharpened = cv2.filter2D(morphed, -1, sharpen_kernel)

        # Try Otsu's thresholding first (often better for digits)
        _, thresh_otsu = cv2.threshold(
            sharpened, 0, 255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

        # Invert if background is darker than foreground
        mean_val = np.mean(thresh_otsu)
        if mean_val < 127:
            thresh_otsu = cv2.bitwise_not(thresh_otsu)

        # Clean up with morphological operations
        clean_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        cleaned = cv2.morphologyEx(thresh_otsu, cv2.MORPH_OPEN, clean_kernel, iterations=1)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, clean_kernel, iterations=1)

        # Add padding (OCR works better with margins)
        padded = cv2.copyMakeBorder(
            cleaned, 15, 15, 15, 15,
            cv2.BORDER_CONSTANT,
            value=255
        )

        return padded

    def _merge_recognition_results(
        self,
        cv_result: Optional[Dict],
        ocr_result: Optional[Dict]
    ) -> Dict:
        """
        Merge CV and OCR results to get best prediction.

        Strategy:
        1. If both methods agree and both have good confidence -> high confidence
        2. If one method has high confidence -> use that
        3. If both have low confidence but agree -> medium confidence
        4. If they disagree -> use method with higher confidence
        5. If both failed -> return failure

        Args:
            cv_result: Result from CV method
            ocr_result: Result from OCR method

        Returns:
            Best result dictionary
        """
        # Handle missing results
        if cv_result is None and ocr_result is None:
            return {'value': -1, 'confidence': 0.0, 'method': 'failed'}

        if cv_result is None:
            return ocr_result if ocr_result else \
                   {'value': -1, 'confidence': 0.0, 'method': 'failed'}

        if ocr_result is None:
            return cv_result

        cv_val = cv_result.get('value', -1)
        cv_conf = cv_result.get('confidence', 0.0)
        ocr_val = ocr_result.get('value', -1)
        ocr_conf = ocr_result.get('confidence', 0.0)

        # Both methods failed
        if cv_val < 0 and ocr_val < 0:
            return {'value': -1, 'confidence': 0.0, 'method': 'failed'}

        # Only one method succeeded
        if cv_val < 0:
            return ocr_result
        if ocr_val < 0:
            return cv_result

        # Both methods succeeded - analyze agreement
        if cv_val == ocr_val:
            # Agreement increases confidence
            combined_conf = min(1.0, (cv_conf + ocr_conf) / 1.5)
            self.logger.debug(
                f"CV and OCR agree on digit {cv_val} "
                f"(combined confidence: {combined_conf:.2f})"
            )
            return {
                'value': cv_val,
                'confidence': combined_conf,
                'method': 'hybrid'
            }
        else:
            # Disagreement - use method with higher confidence
            self.logger.debug(
                f"CV/OCR disagreement: CV={cv_val}({cv_conf:.2f}) "
                f"OCR={ocr_val}({ocr_conf:.2f})"
            )
            if cv_conf > ocr_conf:
                return cv_result
            else:
                return ocr_result

    def _get_ocr_reader(self):
        """
        Get or initialize the EasyOCR reader.

        Returns:
            EasyOCR Reader instance
        """
        global _EASYOCR_READER

        if _EASYOCR_READER is None:
            self.logger.info("Initializing EasyOCR reader (may take a moment)...")
            try:
                # Use CPU by default for compatibility (can enable GPU with gpu=True)
                _EASYOCR_READER = easyocr.Reader(
                    self.ocr_languages,
                    gpu=False,  # Set to True if CUDA available
                    verbose=False
                )
                self.logger.info("EasyOCR reader initialized successfully")
            except Exception as e:
                self.logger.error(f"Failed to initialize EasyOCR: {e}")
                raise

        return _EASYOCR_READER

    def _recognize_by_color(self, tile_image: np.ndarray) -> int:
        """
        Recognize number by dominant color using calibrated RGB values.

        Uses CHANNEL-BASED DISCRIMINATION for maximum accuracy:
        - Number 1: Tight R channel [80-87] + high B > 135
        - Number 2: Very high G channel [125-145] + R in [78-84]
        - Number 3: Low G channel < 92 (vs flags with G >= 93)
        - Number 4: Purple/pink with high R=156, B=172

        Based on analysis of unsharpened training data (October 2025):
        - 800 total samples across 3 training files
        - RGB values from captures with quality="standard" (no sharpening)
        - Channel-based checks provide 100% separation for 1, 2, 3

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Number (1-8) or -1 if not recognized
        """
        hsv = cv2.cvtColor(tile_image, cv2.COLOR_BGR2HSV)

        # Get mean RGB for direct comparison
        mean_bgr = cv2.mean(tile_image)[:3]
        mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        mean_gray = np.mean(gray)

        # CRITICAL: Don't classify very dark tiles as numbers
        # Mines are very dark (mean gray ~45) and should not be classified as number 7
        if mean_gray < 60:
            return -1  # Too dark to be a number

        # Calculate variance (helps distinguish numbers from background)
        variance = np.var(gray)

        # =====================================================================
        # CHANNEL-BASED DISCRIMINATION (Priority checks)
        # Based on analysis of unsharpened training data (October 2025)
        # These channel checks provide higher accuracy than HSV/RGB matching
        # =====================================================================

        red_value = mean_rgb[0]    # R channel
        green_value = mean_rgb[1]  # G channel
        blue_value = mean_rgb[2]   # B channel

        # Number 3 vs Flag: GREEN CHANNEL discrimination (100% separation)
        # 3s: G in [83-91], mean 87
        # Flags: G in [93-107], mean 98
        # NO OVERLAP in green channel!
        is_red_tile = red_value > 125 and variance > 30
        if is_red_tile:
            if green_value < 92:
                # This is a number 3 (red number, LOW green)
                self.logger.debug(
                    f"Number 3 detected via green channel: "
                    f"RGB=({red_value:.0f}, {green_value:.0f}, {blue_value:.0f}), "
                    f"green < 92 threshold"
                )
                return 3
            else:
                # This is likely a flag (red emoji, HIGH green)
                # Return -1 to let flag detection handle it
                self.logger.debug(
                    f"Red tile with high green ({green_value:.0f}) - likely flag, "
                    f"deferring to flag detection"
                )
                return -1

        # Number 2 (Green): Very high green channel (135, much higher than others)
        # G channel range: [126-139], very distinctive
        # B channel range: [86-89], very tight
        if 125 < green_value < 145 and 78 <= red_value <= 84:
            self.logger.debug(
                f"Number 2 detected via green channel dominance: "
                f"RGB=({red_value:.0f}, {green_value:.0f}, {blue_value:.0f}), "
                f"green > 125"
            )
            return 2

        # Number 1 (Blue): Very tight red channel [81-86] + high blue
        # Most consistent R channel among all numbers
        if 80 <= red_value <= 87 and blue_value > 135:
            self.logger.debug(
                f"Number 1 detected via tight R channel + high B: "
                f"RGB=({red_value:.0f}, {green_value:.0f}, {blue_value:.0f}), "
                f"R in [80-87], B > 135"
            )
            return 1

        # =====================================================================
        # FALLBACK: HSV + RGB DISTANCE MATCHING
        # For numbers not caught by channel-based discrimination (4, 5, 6, 7, 8)
        # Updated with actual training data means from October 2025
        # =====================================================================

        # Color ranges - UPDATED WITH TRAINING DATA (October 2025)
        # Format: (HSV lower, HSV upper, mean_rgb_reference)
        # NOTE: Numbers 1, 2, 3 handled by channel checks above for max accuracy
        color_ranges = {
            # 1: Handled by channel check (R=83, G=117, B=145)
            # 2: Handled by channel check (R=81, G=135, B=88)
            # 3: Handled by channel check (R=143, G=87, B=99)
            4: ([95, 90, 155], [180, 115, 195], np.array([156, 103, 172])),  # Purple/Pink - CRITICAL UPDATE
            5: ([0, 70, 40], [15, 130, 130], np.array([90, 60, 70])),        # Dark Red (no data yet)
            6: ([80, 70, 80], [100, 110, 180], np.array([70, 110, 110])),    # Cyan (no data yet)
            8: ([0, 0, 100], [180, 50, 200], np.array([65, 73, 81]))         # Gray (no data yet)
        }

        best_match = -1
        best_score = 0.0

        for number, (hsv_lower, hsv_upper, ref_rgb) in color_ranges.items():
            # Check HSV range
            mask = cv2.inRange(hsv, np.array(hsv_lower), np.array(hsv_upper))
            hsv_percentage = np.count_nonzero(mask) / mask.size

            # Check RGB distance
            rgb_distance = np.linalg.norm(mean_rgb - ref_rgb)
            rgb_similarity = max(0, 1.0 - rgb_distance / 100.0)

            # Combined score (weighted)
            # For numbers, require some variance (digits create texture)
            # Lowered from 3000 to 30 - some actual number tiles have variance as low as 58
            # HSV weighted MORE than RGB (0.8 vs 0.2) since RGB references vary per tile
            variance_factor = 1.0 if variance > 30 else 0.8
            score = (hsv_percentage * 0.8 + rgb_similarity * 0.2) * variance_factor

            if score > best_score and (hsv_percentage > 0.03 or rgb_similarity > 0.6):
                best_score = score
                best_match = number

        return best_match if best_score > 0.10 else -1  # Lowered from 0.15 to 0.10

    def _recognize_by_density(self, tile_image: np.ndarray) -> int:
        """
        Recognize number by pixel density (higher number = more ink).

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Number (1-8) or -1 if not recognized
        """
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)

        # Count non-background pixels
        # Assuming background is light colored
        colored_pixels = np.sum(gray < 200)
        density = colored_pixels / gray.size

        # Rough mapping: higher numbers have more pixels
        if density < 0.05:
            return 1
        elif density < 0.10:
            return 2
        elif density < 0.15:
            return 3
        elif density < 0.20:
            return 4
        elif density < 0.25:
            return 5
        elif density < 0.30:
            return 6
        elif density < 0.35:
            return 7
        elif density < 0.45:
            return 8

        return -1

    def _is_empty_tile(self, tile_image: np.ndarray) -> bool:
        """
        Check if tile is empty (no number, no mine, uncovered).

        Args:
            tile_image: Tile image in BGR format

        Returns:
            True if tile appears empty
        """
        # Calculate features
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        variance = np.var(gray)

        hsv = cv2.cvtColor(tile_image, cv2.COLOR_BGR2HSV)
        mean_saturation = np.mean(hsv[:, :, 1])
        mean_value = np.mean(hsv[:, :, 2])

        # Get mean RGB
        mean_bgr = cv2.mean(tile_image)[:3]
        mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])

        # Calculate dark pixel percentage (key distinguishing feature)
        dark_pixels = np.sum(gray < 50)
        dark_percentage = dark_pixels / gray.size

        # ACCURATE calibration from reference images (Empty.jpg & Covered.jpg):
        # Empty RGB: (54, 63, 70) - DARKER
        # Covered RGB: (74, 83, 90) - LIGHTER/BRIGHTER
        # Empty Saturation: 58.03 - HIGHER than covered (49.58)
        # Covered Saturation: 49.58 - LOWER than empty
        # Empty Dark%: 0.19% - Almost NONE!
        # Covered Dark%: 21.35% - MUCH MORE
        # Empty Value: 70.88 - DARKER than covered
        # Covered Value: 90.71 - BRIGHTER

        empty_rgb = np.array([54, 63, 70])
        covered_rgb = np.array([74, 83, 90])

        empty_distance = np.linalg.norm(mean_rgb - empty_rgb)
        covered_distance = np.linalg.norm(mean_rgb - covered_rgb)

        # EXPLICIT PRIORITY: If tile is closer to empty RGB, it's empty
        # RGB distance between them is 34.18 units - very distinguishable!
        if empty_distance < covered_distance:
            return True

        # Check if RGB is close to calibrated empty color
        is_empty_color = empty_distance < 20

        # Empty tiles have HIGHER saturation than covered
        # Boundary at 53.8: Empty >= 54, Covered < 54
        has_higher_saturation = 54 <= mean_saturation < 70

        # KEY DISCRIMINATOR: Empty has MUCH FEWER dark pixels than covered!
        # Empty: 0.19%, Covered: 21.35%
        # Boundary at 10.77%: Empty < 10%, Covered > 10%
        has_few_dark_pixels = 0.0 <= dark_percentage < 0.10

        # Empty tiles are DARKER than covered
        # Empty: 70.88, Covered: 90.71, Boundary: 80.79
        is_dark = 60 < mean_value < 80

        # Empty if: matches RGB + HIGHER saturation + FEWER dark pixels + DARKER
        # This distinguishes from covered (lower saturation, more dark pixels, brighter)
        return is_empty_color and has_higher_saturation and has_few_dark_pixels and is_dark

    def extract_tile_features(self, tile_image: np.ndarray) -> Dict:
        """
        Extract features from tile for classification.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            Dictionary of features
        """
        # Convert to different color spaces
        gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(tile_image, cv2.COLOR_BGR2HSV)

        features = {
            'mean_color': cv2.mean(tile_image)[:3],
            'mean_gray': np.mean(gray),
            'variance': np.var(gray),
            'edges': cv2.Canny(gray, 50, 150),
            'hue': np.mean(hsv[:, :, 0]),
            'saturation': np.mean(hsv[:, :, 1]),
            'value': np.mean(hsv[:, :, 2])
        }

        return features

    def _classify_by_template_matching(
        self,
        tile_image: np.ndarray
    ) -> Optional[TileInfo]:
        """
        Classify tile using template matching with cv2.matchTemplate().

        Uses TM_CCOEFF_NORMED method for robust matching. Achieves 95-100% accuracy
        according to research. Template matching is scale and rotation sensitive,
        so templates must match the exact game version.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            TileInfo if high-confidence match found, None otherwise
        """
        if not self.templates:
            return None

        # Convert to grayscale for matching (more robust)
        if len(tile_image.shape) == 3:
            tile_gray = cv2.cvtColor(tile_image, cv2.COLOR_BGR2GRAY)
        else:
            tile_gray = tile_image.copy()

        best_match_score = -1.0
        best_match_label = None
        best_match_value = -2

        # Try each template
        for template_name, template_img in self.templates.items():
            # Convert template to grayscale if needed
            if len(template_img.shape) == 3:
                template_gray = cv2.cvtColor(template_img, cv2.COLOR_BGR2GRAY)
            else:
                template_gray = template_img.copy()

            # Check if tile is larger than template (required for matchTemplate)
            if tile_gray.shape[0] < template_gray.shape[0] or \
               tile_gray.shape[1] < template_gray.shape[1]:
                # Tile is smaller than template - resize template to fit
                scale_h = tile_gray.shape[0] / template_gray.shape[0]
                scale_w = tile_gray.shape[1] / template_gray.shape[1]
                scale = min(scale_h, scale_w) * 0.9  # Slightly smaller to fit

                new_h = int(template_gray.shape[0] * scale)
                new_w = int(template_gray.shape[1] * scale)
                template_gray = cv2.resize(template_gray, (new_w, new_h))

            # Apply template matching with TM_CCOEFF_NORMED
            # This method is normalized cross-correlation, best for varying illumination
            try:
                result = cv2.matchTemplate(tile_gray, template_gray, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

                # TM_CCOEFF_NORMED returns values in [-1, 1], where 1 is perfect match
                match_score = max_val

                self.logger.debug(
                    f"Template match: {template_name} score={match_score:.3f}"
                )

                # Update best match if this is better
                if match_score > best_match_score:
                    best_match_score = match_score
                    best_match_label = template_name

                    # Parse template name to value
                    if template_name.startswith('number_'):
                        try:
                            best_match_value = int(template_name.split('_')[1])
                        except (IndexError, ValueError):
                            best_match_value = -2
                    elif template_name == 'flag':
                        best_match_value = -1
                    elif template_name == 'mine':
                        best_match_value = -1
                    elif template_name == 'covered':
                        best_match_value = -2
                    else:
                        best_match_value = -2

            except cv2.error as e:
                self.logger.warning(f"Template matching failed for {template_name}: {e}")
                continue

        # Threshold for accepting match (research shows 95-100% accuracy with good templates)
        # Use 0.75 threshold for high confidence
        if best_match_score < 0.75:
            return None

        # Map label to TileInfo
        if best_match_label == 'covered':
            return TileInfo(TileState.COVERED, -2, best_match_score, method="template")
        elif best_match_label == 'flag':
            return TileInfo(TileState.FLAGGED, -1, best_match_score, method="template")
        elif best_match_label == 'mine':
            return TileInfo(TileState.MINE, -1, best_match_score, method="template")
        elif best_match_label.startswith('number_'):
            if 1 <= best_match_value <= 8:
                return TileInfo(
                    TileState.UNCOVERED,
                    best_match_value,
                    best_match_score,
                    method="template"
                )
        elif best_match_label == 'empty':
            return TileInfo(TileState.UNCOVERED, 0, best_match_score, method="template")

        return None

    def _classify_by_training_data(
        self,
        tile_image: np.ndarray
    ) -> Optional[TileInfo]:
        """
        Classify tile using user-labeled training data.

        This method uses the cumulative training data from all training sessions.
        More training = better accuracy!

        Args:
            tile_image: Tile image in BGR format

        Returns:
            TileInfo if classification successful, None otherwise
        """
        if not self._training_loader:
            return None

        # Extract center color (avoid borders)
        h, w = tile_image.shape[:2]
        center_tile = tile_image[h//4:3*h//4, w//4:3*w//4]

        if center_tile.size == 0:
            return None

        # Get mean RGB color
        mean_bgr = cv2.mean(center_tile)[:3]
        tile_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

        # Match against learned labels
        label, confidence = self._training_loader.match_color_to_label(tile_rgb)

        # Special handling for flags: lower confidence threshold
        # Flags have 117 training samples but might have lower confidence
        # due to color variance with lighting/themes
        if label == 'flag' and confidence >= 0.60:
            # RGB SANITY CHECK: Flags must be REDDISH (R > 110)
            # Training data: Flags RGB(135,110,117), Covered RGB(76,84,92)
            # This prevents covered tiles from being misclassified as flags
            if tile_rgb[0] <= 110:
                self.logger.debug(
                    f"Flag rejected by RGB sanity check: RGB={tile_rgb}, R <= 110 (not reddish enough)"
                )
                return None  # Not a flag - too grayish

            self.logger.debug(
                f"Flag matched with training data (RGB={tile_rgb}, conf={confidence:.2f})"
            )
            return TileInfo(TileState.FLAGGED, -1, confidence, method="trained")

        # Standard threshold for other labels
        if not label or confidence < 0.65:
            return None

        self.logger.debug(
            f"Training data matched: label={label}, RGB={tile_rgb}, conf={confidence:.2f}"
        )

        # Parse label to tile info
        if label == 'covered':
            # RGB SANITY CHECK: Covered tiles must be GRAYISH (R < 110)
            # Training data: Covered RGB(76,84,92), Flags RGB(135,110,117)
            # This prevents flags from being misclassified as covered
            if tile_rgb[0] >= 110:
                self.logger.debug(
                    f"Covered rejected by RGB sanity check: RGB={tile_rgb}, R >= 110 (too reddish)"
                )
                return None  # Not covered - too reddish

            return TileInfo(TileState.COVERED, -2, confidence, method="trained")
        elif label == '0':
            return TileInfo(TileState.UNCOVERED, 0, confidence, method="trained")
        elif label == 'mine':
            return TileInfo(TileState.MINE, -1, confidence, method="trained")
        elif label.isdigit():
            # Number labels: '1', '2', '3', etc.
            try:
                number = int(label)
                if 1 <= number <= 8:
                    # SHAPE VERIFICATION: Double-check with shape detection
                    shape_result = self.detect_number_by_shape(tile_image)
                    detected_nums = shape_result.get('detected_numbers', [])
                    shape_confidence = shape_result.get('confidence', 0.0)

                    # Check if shape agrees with RGB classification
                    if detected_nums and number in detected_nums:
                        # Shape AGREES - boost confidence!
                        combined_confidence = min(0.95, (confidence + shape_confidence) / 1.8)
                        self.logger.debug(
                            f"RGB+Shape AGREE on number {number}: "
                            f"RGB conf={confidence:.2f}, Shape conf={shape_confidence:.2f}, "
                            f"Combined={combined_confidence:.2f}"
                        )
                        return TileInfo(
                            TileState.UNCOVERED,
                            number,
                            combined_confidence,
                            method="trained+shape"
                        )
                    elif detected_nums and number not in detected_nums:
                        # Shape DISAGREES - lower confidence and warn
                        reduced_confidence = confidence * 0.6  # Penalize disagreement
                        self.logger.warning(
                            f"RGB/Shape DISAGREE: RGB says {number} ({confidence:.2f}), "
                            f"Shape says {detected_nums} ({shape_confidence:.2f}). "
                            f"Using RGB with reduced confidence={reduced_confidence:.2f}"
                        )
                        return TileInfo(
                            TileState.UNCOVERED,
                            number,
                            reduced_confidence,
                            method="trained"  # Mark as uncertain
                        )
                    else:
                        # Shape detection failed or returned nothing - use RGB only
                        self.logger.debug(
                            f"Shape detection inconclusive for number {number}, "
                            f"using RGB confidence={confidence:.2f}"
                        )
                        return TileInfo(
                            TileState.UNCOVERED,
                            number,
                            confidence,
                            method="trained"
                        )
            except ValueError:
                pass

        return None

    def _classify_by_color_profile(
        self,
        tile_image: np.ndarray
    ) -> Optional[TileInfo]:
        """
        Classify tile using color calibration profiles.

        Args:
            tile_image: Tile image in BGR format

        Returns:
            TileInfo if classification successful, None otherwise
        """
        if not self._color_calibrator or not self._color_calibrator.current_calibration:
            return None

        # Extract center color (avoid borders)
        h, w = tile_image.shape[:2]
        center_tile = tile_image[h//4:3*h//4, w//4:3*w//4]

        if center_tile.size == 0:
            return None

        # Get mean color
        mean_bgr = cv2.mean(center_tile)[:3]
        tile_rgb = (int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0]))

        # Match against profiles
        profile_name, confidence = self._color_calibrator.match_color_to_profile(
            tile_rgb
        )

        if not profile_name or confidence < 0.6:
            return None

        # Parse profile name to tile info
        if profile_name == 'covered':
            return TileInfo(TileState.COVERED, -2, confidence, method="color")
        elif profile_name == 'empty':
            return TileInfo(TileState.UNCOVERED, 0, confidence, method="color")
        elif profile_name == 'flagged':
            return TileInfo(TileState.FLAGGED, -1, confidence, method="color")
        elif profile_name == 'mine':
            return TileInfo(TileState.MINE, -1, confidence, method="color")
        elif profile_name.startswith('number_'):
            try:
                number = int(profile_name.split('_')[1])
                if 1 <= number <= 8:
                    return TileInfo(
                        TileState.UNCOVERED,
                        number,
                        confidence,
                        method="color"
                    )
            except (IndexError, ValueError):
                pass

        return None

    def set_color_calibrator(self, calibrator):
        """
        Set or update the color calibrator.

        Args:
            calibrator: ColorCalibrator instance
        """
        self._color_calibrator = calibrator
        self.use_color_calibration = True
        self.logger.info("Color calibrator updated")

    def _load_templates(self, template_dir: str):
        """
        Load template images from directory.

        Expected structure:
            template_dir/
                numbers/
                    1.png, 2.png, ..., 8.png
                empty.png (or 0.png)
                flag.png
                mine.png
                covered.png

        Args:
            template_dir: Path to template directory
        """
        template_path = Path(template_dir)

        if not template_path.exists():
            self.logger.warning(f"Template directory not found: {template_dir}")
            return

        # Load number templates (1-8)
        numbers_dir = template_path / "numbers"
        if numbers_dir.exists():
            for i in range(1, 9):
                num_path = numbers_dir / f"{i}.png"
                if num_path.exists():
                    img = cv2.imread(str(num_path))
                    if img is not None:
                        self.templates[f'number_{i}'] = img
                        self.logger.info(f"Loaded template: number_{i}")
                    else:
                        self.logger.warning(f"Failed to load template: {num_path}")
        else:
            # Try loading from root directory
            for i in range(1, 9):
                num_path = template_path / f"{i}.png"
                if num_path.exists():
                    img = cv2.imread(str(num_path))
                    if img is not None:
                        self.templates[f'number_{i}'] = img
                        self.logger.info(f"Loaded template: number_{i}")

        # Load special templates (empty, flag, mine, covered)
        for name in ['empty', 'flag', 'mine', 'covered']:
            img_path = template_path / f"{name}.png"
            if img_path.exists():
                img = cv2.imread(str(img_path))
                if img is not None:
                    self.templates[name] = img
                    self.logger.info(f"Loaded template: {name}")
                else:
                    self.logger.warning(f"Failed to load template: {img_path}")

        # Also try loading '0.png' as 'empty'
        if 'empty' not in self.templates:
            zero_path = template_path / "0.png"
            if zero_path.exists():
                img = cv2.imread(str(zero_path))
                if img is not None:
                    self.templates['empty'] = img
                    self.logger.info("Loaded template: empty (from 0.png)")

        if len(self.templates) == 0:
            self.logger.warning(
                f"No templates loaded from {template_dir}. "
                "Template matching will be disabled."
            )
        else:
            self.logger.info(
                f"Loaded {len(self.templates)} template(s). "
                "Template matching enabled with TM_CCOEFF_NORMED."
            )
