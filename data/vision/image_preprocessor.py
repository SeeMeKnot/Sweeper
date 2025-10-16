"""
Image preprocessing utilities.

Normalizes and enhances images for better classification.
"""

import cv2
import numpy as np
from typing import Tuple
import logging


class ImagePreprocessor:
    """Preprocessing utilities for image enhancement."""

    def __init__(self):
        """Initialize preprocessor."""
        self.logger = logging.getLogger(__name__)

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """
        Apply full preprocessing pipeline.

        Args:
            image: Input image in BGR format

        Returns:
            Preprocessed image
        """
        # Normalize brightness
        normalized = self.normalize(image)

        # Enhance contrast
        enhanced = self.enhance_contrast(normalized)

        # Denoise
        denoised = self.denoise(enhanced)

        return denoised

    def normalize(self, image: np.ndarray) -> np.ndarray:
        """
        Normalize image brightness and color.

        Args:
            image: Input image

        Returns:
            Normalized image
        """
        # Convert to LAB color space
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)

        # Split channels
        l, a, b = cv2.split(lab)

        # Apply CLAHE to L channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)

        # Merge channels
        lab = cv2.merge([l, a, b])

        # Convert back to BGR
        normalized = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

        return normalized

    def enhance_contrast(self, image: np.ndarray, alpha: float = 1.2) -> np.ndarray:
        """
        Enhance image contrast.

        Args:
            image: Input image
            alpha: Contrast factor (1.0 = no change, >1.0 = more contrast)

        Returns:
            Contrast-enhanced image
        """
        # Apply contrast adjustment
        enhanced = cv2.convertScaleAbs(image, alpha=alpha, beta=0)

        return enhanced

    def denoise(self, image: np.ndarray) -> np.ndarray:
        """
        Remove noise from image.

        Args:
            image: Input image

        Returns:
            Denoised image
        """
        # Apply bilateral filter (preserves edges)
        denoised = cv2.bilateralFilter(image, 9, 75, 75)

        return denoised

    def resize_tile(
        self,
        tile_image: np.ndarray,
        target_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        Resize tile to target size.

        Args:
            tile_image: Tile image
            target_size: (width, height) target size

        Returns:
            Resized tile
        """
        resized = cv2.resize(tile_image, target_size, interpolation=cv2.INTER_LINEAR)

        return resized

    def sharpen(self, image: np.ndarray) -> np.ndarray:
        """
        Sharpen image to enhance edges.

        Args:
            image: Input image

        Returns:
            Sharpened image
        """
        # Sharpening kernel
        kernel = np.array([
            [0, -1, 0],
            [-1, 5, -1],
            [0, -1, 0]
        ])

        sharpened = cv2.filter2D(image, -1, kernel)

        return sharpened

    def adaptive_threshold(self, image: np.ndarray) -> np.ndarray:
        """
        Apply adaptive thresholding for binarization.

        Args:
            image: Input image (will be converted to grayscale)

        Returns:
            Binary image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        # Apply adaptive threshold
        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )

        return binary
