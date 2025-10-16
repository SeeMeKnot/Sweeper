"""
Shared image processing utilities for Minesweeper Analyzer.

Provides common image operations to reduce code duplication
and improve performance through reusable, optimized functions.
"""

import cv2
import numpy as np
from typing import Tuple, Optional, Dict
from functools import lru_cache
import logging

from constants import (
    CANNY_THRESHOLD_LOW,
    CANNY_THRESHOLD_HIGH,
    CANNY_APERTURE_SIZE,
    OCR_CLAHE_CLIP_LIMIT,
    OCR_CLAHE_TILE_GRID_SIZE,
    CACHE_MAX_SIZE
)


logger = logging.getLogger(__name__)


# ============================================================================
# COLOR SPACE CONVERSIONS (Cached)
# ============================================================================

def extract_rgb_features(image: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Extract RGB and HSV features from an image.

    This function is used in 5+ places throughout the codebase.
    Consolidating it here reduces duplication and improves maintainability.

    Args:
        image: Input image in BGR format

    Returns:
        Tuple of (mean_rgb, hsv_image, gray_image)
    """
    # Convert to RGB (from BGR)
    mean_bgr = cv2.mean(image)[:3]
    mean_rgb = np.array([mean_bgr[2], mean_bgr[1], mean_bgr[0]])

    # Convert to HSV
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    return mean_rgb, hsv, gray


def extract_hsv_stats(hsv_image: np.ndarray) -> Dict[str, float]:
    """
    Extract HSV statistics from an HSV image.

    Args:
        hsv_image: Image in HSV format

    Returns:
        Dictionary with hue, saturation, and value statistics
    """
    return {
        'mean_hue': np.mean(hsv_image[:, :, 0]),
        'mean_saturation': np.mean(hsv_image[:, :, 1]),
        'mean_value': np.mean(hsv_image[:, :, 2]),
        'std_hue': np.std(hsv_image[:, :, 0]),
        'std_saturation': np.std(hsv_image[:, :, 1]),
        'std_value': np.std(hsv_image[:, :, 2])
    }


def calculate_dark_pixel_percentage(gray_image: np.ndarray, threshold: int = 50) -> float:
    """
    Calculate percentage of dark pixels in a grayscale image.

    Args:
        gray_image: Grayscale image
        threshold: Pixel value threshold for "dark" classification

    Returns:
        Percentage of dark pixels (0.0 to 1.0)
    """
    dark_pixels = np.sum(gray_image < threshold)
    total_pixels = gray_image.size
    return dark_pixels / total_pixels


def calculate_variance(gray_image: np.ndarray) -> float:
    """
    Calculate variance of grayscale image.

    Args:
        gray_image: Grayscale image

    Returns:
        Variance value
    """
    return float(np.var(gray_image))


# ============================================================================
# IMAGE PREPROCESSING
# ============================================================================

@lru_cache(maxsize=CACHE_MAX_SIZE)
def get_clahe_processor(clip_limit: float = OCR_CLAHE_CLIP_LIMIT,
                       tile_grid_size: Tuple[int, int] = OCR_CLAHE_TILE_GRID_SIZE):
    """
    Get a cached CLAHE processor instance.

    Creating CLAHE processors is expensive, so we cache them.

    Args:
        clip_limit: CLAHE clip limit
        tile_grid_size: CLAHE tile grid size

    Returns:
        cv2.CLAHE processor
    """
    return cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)


def enhance_contrast(gray_image: np.ndarray,
                    clip_limit: float = OCR_CLAHE_CLIP_LIMIT) -> np.ndarray:
    """
    Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization).

    Args:
        gray_image: Input grayscale image
        clip_limit: CLAHE clip limit

    Returns:
        Contrast-enhanced image
    """
    clahe = get_clahe_processor(clip_limit)
    return clahe.apply(gray_image)


def apply_canny_edge_detection(gray_image: np.ndarray,
                               low_threshold: int = CANNY_THRESHOLD_LOW,
                               high_threshold: int = CANNY_THRESHOLD_HIGH,
                               aperture_size: int = CANNY_APERTURE_SIZE) -> np.ndarray:
    """
    Apply Canny edge detection with standard parameters.

    Args:
        gray_image: Grayscale image
        low_threshold: Low threshold for Canny
        high_threshold: High threshold for Canny
        aperture_size: Sobel aperture size

    Returns:
        Edge map
    """
    return cv2.Canny(gray_image, low_threshold, high_threshold,
                    apertureSize=aperture_size)


def sharpen_image(image: np.ndarray, strength: float = 1.5) -> np.ndarray:
    """
    Sharpen an image using unsharp masking.

    Args:
        image: Input grayscale image
        strength: Sharpening strength (1.0 = no sharpening, >1.0 = sharpen)

    Returns:
        Sharpened image
    """
    gaussian = cv2.GaussianBlur(image, (0, 0), 2.0)
    sharpened = cv2.addWeighted(image, strength, gaussian, -(strength - 1.0), 0)
    return sharpened


def denoise_bilateral(image: np.ndarray, d: int = 9,
                     sigma_color: float = 75, sigma_space: float = 75) -> np.ndarray:
    """
    Denoise image using bilateral filter (preserves edges).

    Args:
        image: Input grayscale image
        d: Diameter of pixel neighborhood
        sigma_color: Filter sigma in color space
        sigma_space: Filter sigma in coordinate space

    Returns:
        Denoised image
    """
    return cv2.bilateralFilter(image, d, sigma_color, sigma_space)


# ============================================================================
# COLOR MATCHING
# ============================================================================

def calculate_rgb_distance(rgb1: np.ndarray, rgb2: np.ndarray) -> float:
    """
    Calculate Euclidean distance between two RGB colors.

    Args:
        rgb1: First RGB color (numpy array)
        rgb2: Second RGB color (numpy array)

    Returns:
        Euclidean distance
    """
    return float(np.linalg.norm(rgb1 - rgb2))


def is_color_close(rgb1: np.ndarray, rgb2: np.ndarray, tolerance: float) -> bool:
    """
    Check if two RGB colors are within tolerance.

    Args:
        rgb1: First RGB color
        rgb2: Second RGB color
        tolerance: Maximum distance for "close" classification

    Returns:
        True if colors are close
    """
    return calculate_rgb_distance(rgb1, rgb2) < tolerance


def calculate_hsv_percentage(hsv_image: np.ndarray,
                            lower: np.ndarray,
                            upper: np.ndarray) -> float:
    """
    Calculate percentage of pixels within HSV range.

    Args:
        hsv_image: Image in HSV format
        lower: Lower HSV bounds
        upper: Upper HSV bounds

    Returns:
        Percentage of pixels in range (0.0 to 1.0)
    """
    mask = cv2.inRange(hsv_image, lower, upper)
    return np.count_nonzero(mask) / mask.size


# ============================================================================
# IMAGE RESIZING AND SCALING
# ============================================================================

def smart_resize(image: np.ndarray,
                target_size: Tuple[int, int],
                maintain_aspect: bool = True) -> np.ndarray:
    """
    Resize image intelligently with appropriate interpolation.

    Args:
        image: Input image
        target_size: Target size (width, height)
        maintain_aspect: Whether to maintain aspect ratio

    Returns:
        Resized image
    """
    height, width = image.shape[:2]
    target_width, target_height = target_size

    if maintain_aspect:
        # Calculate scale factor maintaining aspect ratio
        scale_w = target_width / width
        scale_h = target_height / height
        scale = min(scale_w, scale_h)

        new_width = int(width * scale)
        new_height = int(height * scale)
    else:
        new_width = target_width
        new_height = target_height
        scale = min(target_width / width, target_height / height)

    # Choose interpolation method
    if scale < 1.0:
        interpolation = cv2.INTER_AREA  # Best for downscaling
    else:
        interpolation = cv2.INTER_CUBIC  # Best for upscaling

    resized = cv2.resize(image, (new_width, new_height), interpolation=interpolation)

    # Pad if maintaining aspect ratio
    if maintain_aspect and (new_width < target_width or new_height < target_height):
        if len(image.shape) == 2:
            padded = np.full((target_height, target_width), 255, dtype=np.uint8)
        else:
            padded = np.full((target_height, target_width, image.shape[2]), 255, dtype=np.uint8)

        y_offset = (target_height - new_height) // 2
        x_offset = (target_width - new_width) // 2
        padded[y_offset:y_offset + new_height, x_offset:x_offset + new_width] = resized
        return padded

    return resized


def downscale_for_detection(image: np.ndarray, scale_factor: float = 0.5) -> np.ndarray:
    """
    Downscale image for faster detection operations.

    Args:
        image: Input image
        scale_factor: Scale factor (0.5 = half size)

    Returns:
        Downscaled image
    """
    height, width = image.shape[:2]
    new_size = (int(width * scale_factor), int(height * scale_factor))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


# ============================================================================
# MORPHOLOGICAL OPERATIONS
# ============================================================================

@lru_cache(maxsize=32)
def get_structuring_element(shape: int, size: Tuple[int, int]) -> np.ndarray:
    """
    Get a cached structuring element for morphological operations.

    Args:
        shape: cv2.MORPH_RECT, cv2.MORPH_ELLIPSE, or cv2.MORPH_CROSS
        size: Kernel size (width, height)

    Returns:
        Structuring element kernel
    """
    return cv2.getStructuringElement(shape, size)


def apply_morphology(image: np.ndarray,
                    operation: int,
                    kernel_size: Tuple[int, int] = (3, 3),
                    iterations: int = 1) -> np.ndarray:
    """
    Apply morphological operation to image.

    Args:
        image: Input binary image
        operation: cv2.MORPH_OPEN, cv2.MORPH_CLOSE, etc.
        kernel_size: Kernel size
        iterations: Number of iterations

    Returns:
        Processed image
    """
    kernel = get_structuring_element(cv2.MORPH_RECT, kernel_size)
    return cv2.morphologyEx(image, operation, kernel, iterations=iterations)


# ============================================================================
# REGION EXTRACTION
# ============================================================================

def extract_center_region(image: np.ndarray,
                         ratio: float = 0.5) -> np.ndarray:
    """
    Extract center region of an image.

    Args:
        image: Input image
        ratio: Size ratio of center region (0.5 = middle 50%)

    Returns:
        Center region of image
    """
    height, width = image.shape[:2]
    margin_h = int(height * (1 - ratio) / 2)
    margin_w = int(width * (1 - ratio) / 2)

    return image[margin_h:height - margin_h, margin_w:width - margin_w]


def extract_tile_region(image: np.ndarray,
                       center: Tuple[int, int],
                       size: Tuple[int, int]) -> np.ndarray:
    """
    Extract a tile region from an image given center position and size.

    Args:
        image: Input image
        center: Center position (x, y)
        size: Tile size (width, height)

    Returns:
        Extracted tile region
    """
    x_center, y_center = center
    tile_w, tile_h = size

    x1 = max(0, int(x_center - tile_w // 2))
    y1 = max(0, int(y_center - tile_h // 2))
    x2 = min(image.shape[1], int(x_center + tile_w // 2))
    y2 = min(image.shape[0], int(y_center + tile_h // 2))

    return image[y1:y2, x1:x2]


# ============================================================================
# BINARIZATION
# ============================================================================

def adaptive_binarize(gray_image: np.ndarray,
                     block_size: int = 11,
                     c: int = 2,
                     invert_if_needed: bool = True) -> np.ndarray:
    """
    Apply adaptive thresholding for binarization.

    Args:
        gray_image: Input grayscale image
        block_size: Size of pixel neighborhood for threshold calculation
        c: Constant subtracted from weighted mean
        invert_if_needed: Invert if background is darker than foreground

    Returns:
        Binary image
    """
    binary = cv2.adaptiveThreshold(
        gray_image,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        block_size,
        c
    )

    # Ensure white background if requested
    if invert_if_needed:
        mean_val = np.mean(binary)
        if mean_val < 127:
            binary = cv2.bitwise_not(binary)

    return binary


def otsu_binarize(gray_image: np.ndarray,
                 invert_if_needed: bool = True) -> np.ndarray:
    """
    Apply Otsu's thresholding for binarization.

    Args:
        gray_image: Input grayscale image
        invert_if_needed: Invert if background is darker than foreground

    Returns:
        Binary image
    """
    _, binary = cv2.threshold(
        gray_image,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    # Ensure white background if requested
    if invert_if_needed:
        mean_val = np.mean(binary)
        if mean_val < 127:
            binary = cv2.bitwise_not(binary)

    return binary


# ============================================================================
# STATISTICS AND FEATURES
# ============================================================================

def calculate_edge_density(gray_image: np.ndarray,
                          low_threshold: int = 50,
                          high_threshold: int = 150) -> float:
    """
    Calculate edge density in an image.

    Args:
        gray_image: Grayscale image
        low_threshold: Low threshold for Canny
        high_threshold: High threshold for Canny

    Returns:
        Edge density (0.0 to 1.0)
    """
    edges = apply_canny_edge_detection(gray_image, low_threshold, high_threshold)
    return np.count_nonzero(edges) / edges.size


def calculate_texture_variance(gray_image: np.ndarray) -> float:
    """
    Calculate texture variance using Laplacian.

    Higher values indicate more texture/detail.

    Args:
        gray_image: Grayscale image

    Returns:
        Texture variance
    """
    laplacian = cv2.Laplacian(gray_image, cv2.CV_64F)
    return float(laplacian.var())


# ============================================================================
# BATCH PROCESSING UTILITIES
# ============================================================================

def batch_process_tiles(tiles: list,
                       process_func,
                       batch_size: int = 16) -> list:
    """
    Process tiles in batches for better cache utilization.

    Args:
        tiles: List of tile images
        process_func: Function to apply to each tile
        batch_size: Number of tiles per batch

    Returns:
        List of processed results
    """
    results = []

    for i in range(0, len(tiles), batch_size):
        batch = tiles[i:i + batch_size]
        batch_results = [process_func(tile) for tile in batch]
        results.extend(batch_results)

    return results


# ============================================================================
# IMAGE HASH (for caching)
# ============================================================================

def compute_image_hash(image: np.ndarray) -> int:
    """
    Compute a hash of an image for caching purposes.

    Args:
        image: Input image

    Returns:
        Hash value
    """
    # Use a subset of pixels for speed
    if image.size > 10000:
        # Sample every 10th pixel
        sample = image[::10, ::10]
    else:
        sample = image

    return hash(sample.tobytes())


# ============================================================================
# MEMORY MANAGEMENT
# ============================================================================

def release_image_memory(image: Optional[np.ndarray]) -> None:
    """
    Explicitly release image memory.

    Args:
        image: Image to release (can be None)
    """
    if image is not None:
        del image


def clear_cv2_cache() -> None:
    """
    Clear OpenCV internal caches.

    Call this periodically to prevent memory buildup.
    """
    cv2.destroyAllWindows()
    # Force garbage collection
    import gc
    gc.collect()
