"""
OCR Helper Module for Minesweeper Analyzer.

Provides utilities for OCR-based digit recognition with preprocessing pipelines.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict
import logging


class OCRPreprocessor:
    """Advanced preprocessing pipeline specifically for OCR digit recognition."""

    def __init__(self):
        """Initialize OCR preprocessor."""
        self.logger = logging.getLogger(__name__)

    def preprocess_pipeline(
        self,
        image: np.ndarray,
        target_size: Tuple[int, int] = (64, 64),
        apply_morphology: bool = True
    ) -> np.ndarray:
        """
        Apply comprehensive preprocessing pipeline for OCR.

        Args:
            image: Input image in BGR or grayscale format
            target_size: Target size for resizing (width, height)
            apply_morphology: Whether to apply morphological operations

        Returns:
            Preprocessed image ready for OCR
        """
        # Convert to grayscale
        gray = self._to_grayscale(image)

        # Resize to target size
        resized = self._resize_smart(gray, target_size)

        # Denoise
        denoised = self._denoise_advanced(resized)

        # Enhance contrast
        enhanced = self._enhance_contrast_clahe(denoised)

        # Sharpen
        sharpened = self._sharpen_image(enhanced)

        # Binarize
        binary = self._adaptive_binarize(sharpened)

        # Apply morphology if requested
        if apply_morphology:
            binary = self._apply_morphology(binary)

        # Add padding for better OCR
        padded = self._add_padding(binary, 10)

        return padded

    def _to_grayscale(self, image: np.ndarray) -> np.ndarray:
        """Convert image to grayscale if needed."""
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image.copy()

    def _resize_smart(
        self,
        image: np.ndarray,
        target_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        Resize image intelligently maintaining aspect ratio.

        Args:
            image: Input grayscale image
            target_size: Target size (width, height)

        Returns:
            Resized image
        """
        height, width = image.shape
        target_width, target_height = target_size

        # Calculate scaling factor
        scale_w = target_width / width
        scale_h = target_height / height
        scale = min(scale_w, scale_h)

        # Resize with best interpolation
        if scale < 1.0:
            interpolation = cv2.INTER_AREA
        else:
            interpolation = cv2.INTER_CUBIC

        new_width = int(width * scale)
        new_height = int(height * scale)

        resized = cv2.resize(
            image,
            (new_width, new_height),
            interpolation=interpolation
        )

        # Pad to target size if needed
        if new_width < target_width or new_height < target_height:
            result = np.full(target_size[::-1], 255, dtype=np.uint8)
            y_offset = (target_height - new_height) // 2
            x_offset = (target_width - new_width) // 2
            result[y_offset:y_offset+new_height, x_offset:x_offset+new_width] = resized
            return result

        return resized

    def _denoise_advanced(self, image: np.ndarray) -> np.ndarray:
        """
        Apply advanced denoising techniques.

        Args:
            image: Input grayscale image

        Returns:
            Denoised image
        """
        # Apply bilateral filter (preserves edges)
        denoised = cv2.bilateralFilter(image, 9, 75, 75)

        # Optional: Apply Non-local Means Denoising for very noisy images
        # Uncomment if needed (slower but better quality)
        # denoised = cv2.fastNlMeansDenoising(denoised, h=10)

        return denoised

    def _enhance_contrast_clahe(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization).

        Args:
            image: Input grayscale image

        Returns:
            Contrast-enhanced image
        """
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(image)
        return enhanced

    def _sharpen_image(self, image: np.ndarray) -> np.ndarray:
        """
        Sharpen image to enhance digit edges.

        Args:
            image: Input grayscale image

        Returns:
            Sharpened image
        """
        # Unsharp mask technique
        gaussian = cv2.GaussianBlur(image, (0, 0), 2.0)
        sharpened = cv2.addWeighted(image, 1.5, gaussian, -0.5, 0)

        return sharpened

    def _adaptive_binarize(self, image: np.ndarray) -> np.ndarray:
        """
        Apply adaptive thresholding for binarization.

        Args:
            image: Input grayscale image

        Returns:
            Binary image
        """
        # Try adaptive thresholding
        binary = cv2.adaptiveThreshold(
            image,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )

        # Ensure digits are black on white background
        mean_val = np.mean(binary)
        if mean_val < 127:
            binary = cv2.bitwise_not(binary)

        return binary

    def _apply_morphology(self, image: np.ndarray) -> np.ndarray:
        """
        Apply morphological operations to clean up binary image.

        Args:
            image: Input binary image

        Returns:
            Cleaned binary image
        """
        # Remove small noise with opening
        kernel = np.ones((2, 2), np.uint8)
        opened = cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel, iterations=1)

        # Fill small holes with closing
        kernel = np.ones((3, 3), np.uint8)
        closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel, iterations=1)

        return closed

    def _add_padding(
        self,
        image: np.ndarray,
        padding: int
    ) -> np.ndarray:
        """
        Add padding around image.

        Args:
            image: Input image
            padding: Padding size in pixels

        Returns:
            Padded image
        """
        padded = cv2.copyMakeBorder(
            image,
            padding, padding, padding, padding,
            cv2.BORDER_CONSTANT,
            value=255
        )
        return padded


class OCRValidator:
    """Validates OCR results for minesweeper digits."""

    @staticmethod
    def validate_digit(text: str, confidence: float) -> Tuple[bool, Optional[int]]:
        """
        Validate OCR result for minesweeper digit.

        Args:
            text: OCR text result
            confidence: OCR confidence score

        Returns:
            Tuple of (is_valid, digit_value)
        """
        # Check if single digit
        if not text or len(text) != 1 or not text.isdigit():
            return False, None

        digit = int(text)

        # Minesweeper digits are 0-8
        if not (0 <= digit <= 8):
            return False, None

        return True, digit

    @staticmethod
    def filter_results(
        results: List,
        min_confidence: float = 0.3
    ) -> List:
        """
        Filter OCR results by confidence threshold.

        Args:
            results: List of OCR results (bbox, text, confidence)
            min_confidence: Minimum confidence threshold

        Returns:
            Filtered results
        """
        return [r for r in results if r[2] >= min_confidence]

    @staticmethod
    def get_best_result(results: List) -> Optional[Tuple]:
        """
        Get best result from OCR results list.

        Args:
            results: List of OCR results

        Returns:
            Best result or None
        """
        if not results:
            return None

        # Sort by confidence
        sorted_results = sorted(results, key=lambda x: x[2], reverse=True)
        return sorted_results[0]


class OCRDebugger:
    """Debug utilities for OCR processing."""

    def __init__(self, save_debug_images: bool = False, debug_dir: str = "./debug_ocr"):
        """
        Initialize OCR debugger.

        Args:
            save_debug_images: Whether to save debug images
            debug_dir: Directory to save debug images
        """
        self.save_debug_images = save_debug_images
        self.debug_dir = debug_dir
        self.logger = logging.getLogger(__name__)

        if save_debug_images:
            import os
            os.makedirs(debug_dir, exist_ok=True)

    def save_preprocessing_steps(
        self,
        original: np.ndarray,
        steps: Dict[str, np.ndarray],
        tile_id: str = "tile"
    ):
        """
        Save preprocessing steps for debugging.

        Args:
            original: Original image
            steps: Dictionary of step_name -> processed_image
            tile_id: Identifier for the tile
        """
        if not self.save_debug_images:
            return

        try:
            import os

            # Save original
            cv2.imwrite(
                os.path.join(self.debug_dir, f"{tile_id}_0_original.png"),
                original
            )

            # Save each step
            for idx, (name, image) in enumerate(steps.items(), 1):
                filename = f"{tile_id}_{idx}_{name}.png"
                cv2.imwrite(os.path.join(self.debug_dir, filename), image)

            self.logger.debug(f"Saved {len(steps)+1} debug images for {tile_id}")

        except Exception as e:
            self.logger.warning(f"Failed to save debug images: {e}")

    def visualize_ocr_results(
        self,
        image: np.ndarray,
        results: List,
        output_path: str
    ):
        """
        Visualize OCR results on image.

        Args:
            image: Input image
            results: OCR results (bbox, text, confidence)
            output_path: Path to save visualization
        """
        if not self.save_debug_images:
            return

        try:
            # Convert to BGR if grayscale
            if len(image.shape) == 2:
                vis_image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            else:
                vis_image = image.copy()

            # Draw results
            for bbox, text, conf in results:
                # Get bounding box coordinates
                pts = np.array(bbox, dtype=np.int32)

                # Draw polygon
                cv2.polylines(vis_image, [pts], True, (0, 255, 0), 2)

                # Draw text
                cv2.putText(
                    vis_image,
                    f"{text} ({conf:.2f})",
                    (pts[0][0], pts[0][1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    1
                )

            cv2.imwrite(output_path, vis_image)
            self.logger.debug(f"Saved OCR visualization to {output_path}")

        except Exception as e:
            self.logger.warning(f"Failed to save OCR visualization: {e}")


def compare_cv_ocr_performance(
    classifier,
    test_images: List[Tuple[np.ndarray, int]],
    use_hybrid: bool = True
) -> Dict[str, float]:
    """
    Compare performance of CV-only vs OCR vs Hybrid approaches.

    Args:
        classifier: TileClassifier instance
        test_images: List of (image, ground_truth_digit) tuples
        use_hybrid: Whether to test hybrid approach

    Returns:
        Dictionary with accuracy metrics
    """
    logger = logging.getLogger(__name__)

    cv_correct = 0
    ocr_correct = 0
    hybrid_correct = 0

    for image, ground_truth in test_images:
        # Test CV only
        cv_result = classifier.recognize_number(image)
        if cv_result == ground_truth:
            cv_correct += 1

        # Test OCR only
        if classifier.use_ocr:
            ocr_result = classifier._recognize_with_ocr(image)
            if ocr_result['value'] == ground_truth:
                ocr_correct += 1

        # Test hybrid
        if use_hybrid:
            hybrid_result = classifier.recognize_number_hybrid(image)
            if hybrid_result['value'] == ground_truth:
                hybrid_correct += 1

    total = len(test_images)
    results = {
        'cv_accuracy': cv_correct / total if total > 0 else 0.0,
        'ocr_accuracy': ocr_correct / total if total > 0 else 0.0,
        'hybrid_accuracy': hybrid_correct / total if total > 0 else 0.0,
        'total_samples': total
    }

    logger.info(f"Performance comparison on {total} samples:")
    logger.info(f"  CV-only accuracy: {results['cv_accuracy']:.2%}")
    logger.info(f"  OCR-only accuracy: {results['ocr_accuracy']:.2%}")
    logger.info(f"  Hybrid accuracy: {results['hybrid_accuracy']:.2%}")

    return results
