"""
Constants and thresholds for Minesweeper Analyzer.

Centralizes all magic numbers, thresholds, and configuration constants
for improved maintainability and performance tuning.
"""

from typing import Tuple
import numpy as np


# ============================================================================
# TILE CLASSIFICATION THRESHOLDS
# ============================================================================

# Covered Tile Characteristics
COVERED_RGB_REFERENCE = np.array([71, 82, 87])
COVERED_RGB_TOLERANCE = 25
COVERED_SATURATION_MIN = 50
COVERED_SATURATION_MAX = 75
COVERED_VALUE_MIN = 75
COVERED_VALUE_MAX = 95
COVERED_DARK_PIXEL_MIN = 0.15
COVERED_DARK_PIXEL_MAX = 0.28

# Empty Tile Characteristics
EMPTY_RGB_REFERENCE = np.array([70, 84, 89])
EMPTY_RGB_TOLERANCE = 30
EMPTY_SATURATION_MIN = 70
EMPTY_SATURATION_MAX = 95
EMPTY_VALUE_MIN = 70
EMPTY_VALUE_MAX = 85
EMPTY_DARK_PIXEL_MIN = 0.25
EMPTY_DARK_PIXEL_MAX = 0.35

# Mine Detection
MINE_RGB_REFERENCE = np.array([75, 83, 91])
MINE_RGB_TOLERANCE = 15
MINE_DARK_CENTER_THRESHOLD = 0.20
MINE_EDGE_DENSITY_THRESHOLD = 0.15
MINE_CENTER_DARKNESS_THRESHOLD = 30

# Flag Detection
FLAG_RED_PERCENTAGE_THRESHOLD = 0.10

# Number Recognition
NUMBER_VARIANCE_THRESHOLD = 3000
NUMBER_COLOR_HSV_MIN_PERCENTAGE = 0.05
NUMBER_COLOR_RGB_MIN_SIMILARITY = 0.7
NUMBER_COLOR_SCORE_THRESHOLD = 0.15

# Color profiles for numbers (calibrated values)
# Format: (HSV lower, HSV upper, RGB reference)
NUMBER_COLOR_PROFILES = {
    1: ([78, 56, 80], [115, 96, 150], np.array([81, 108, 107])),    # Blue
    2: ([76, 48, 70], [111, 95, 145], np.array([74, 101, 94])),     # Green
    3: ([94, 46, 80], [154, 73, 140], np.array([91, 91, 100])),     # Red/Purple
    4: ([105, 46, 88], [105, 46, 88], np.array([72, 80, 88])),      # Dark Blue
    5: ([0, 70, 40], [15, 130, 130], np.array([90, 60, 70])),       # Dark Red
    6: ([80, 70, 80], [100, 110, 180], np.array([70, 110, 110])),   # Cyan
    7: ([70, 30, 40], [95, 60, 80], np.array([53, 59, 65])),        # Black
    8: ([0, 0, 100], [180, 50, 200], np.array([65, 73, 81]))        # Gray
}

# ============================================================================
# OCR CONFIGURATION
# ============================================================================

OCR_TARGET_SIZE = 64
OCR_MIN_SCALE_FACTOR = 3.0
OCR_PADDING = 15
OCR_CONFIDENCE_THRESHOLD = 0.5
OCR_ALLOWLIST = '012345678'
OCR_CLAHE_CLIP_LIMIT = 4.0
OCR_CLAHE_TILE_GRID_SIZE = (4, 4)

# ============================================================================
# BOARD DETECTION PARAMETERS
# ============================================================================

# Edge Detection
CANNY_THRESHOLD_LOW = 50
CANNY_THRESHOLD_HIGH = 150
CANNY_APERTURE_SIZE = 3

# Hough Transform
HOUGH_RHO = 1
HOUGH_THETA = np.pi / 180
HOUGH_THRESHOLD_STANDARD = 50
HOUGH_THRESHOLD_SENSITIVE = 30
HOUGH_THRESHOLD_STRICT = 70
HOUGH_MAX_LINE_GAP_STANDARD = 15
HOUGH_MAX_LINE_GAP_SENSITIVE = 20
HOUGH_MAX_LINE_GAP_STRICT = 10

# Line Detection
MIN_LINE_LENGTH_RATIO = 0.6  # Minimum line length as ratio of image dimension
LINE_CLUSTERING_THRESHOLD = 5  # Pixels
LINE_ANGLE_TOLERANCE = 5  # Degrees for horizontal/vertical detection
GRID_SPACING_TOLERANCE = 0.4  # Tolerance for regular grid spacing
CONSENSUS_THRESHOLD = 0.85  # 85% of lines must agree on spacing

# Grid Validation
MIN_GRID_ROWS = 5
MAX_GRID_ROWS = 50
MIN_GRID_COLS = 5
MAX_GRID_COLS = 50
MIN_TILE_SIZE = 10  # Pixels
GRID_SPACING_STD_RATIO = 0.15  # Max standard deviation as ratio of tile size

# ============================================================================
# GRID PREPROCESSING
# ============================================================================

GRID_LINE_THICKNESS = 10
GRID_LINE_COLOR = (0, 0, 0)  # BGR: Black
GRID_CONSENSUS_THRESHOLD = 0.85

# ============================================================================
# PROBABILITY SOLVER
# ============================================================================

SOLVER_MAX_TILES_ENUMERATE = 15  # Max tiles for exhaustive enumeration
SOLVER_DEFAULT_PROBABILITY = 0.5  # Default for unknown tiles
SOLVER_TIMEOUT_SECONDS = 2.0  # Timeout for probability calculations
SOLVER_MAX_CONFIGURATIONS = 100000  # Max configurations to evaluate

# ============================================================================
# PERFORMANCE OPTIMIZATION
# ============================================================================

# Caching
CACHE_MAX_SIZE = 128  # LRU cache size for expensive operations
TEMPLATE_CACHE_SIZE = 32
COLOR_PROFILE_CACHE_SIZE = 256

# Batch Processing
TILE_BATCH_SIZE = 16  # Number of tiles to process in a batch
MAX_WORKER_THREADS = 4  # For parallel processing

# Image Downscaling (for faster detection)
DETECTION_DOWNSCALE_FACTOR = 0.5  # Scale images to 50% for faster detection
MIN_IMAGE_SIZE_FOR_DOWNSCALE = 800  # Only downscale if dimension > 800px

# Memory Management
IMAGE_CACHE_TTL_SECONDS = 60  # Time-to-live for cached images

# ============================================================================
# GUI CONFIGURATION
# ============================================================================

# Window Properties
WINDOW_DEFAULT_WIDTH = 600
WINDOW_DEFAULT_HEIGHT = 500
WINDOW_ALPHA_OPAQUE = 1.0
WINDOW_ALPHA_TRANSPARENT = 0.3

# Progress Reporting
PROGRESS_UPDATE_INTERVAL = 0.1  # Seconds between progress updates
PROGRESS_TILE_INTERVAL = 10  # Report progress every N tiles

# ============================================================================
# LOGGING AND DEBUG
# ============================================================================

LOG_LEVEL_DEFAULT = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
DEBUG_SAVE_IMAGES = False
DEBUG_OUTPUT_DIR = './debug_output'

# Performance Benchmarking
BENCHMARK_ITERATIONS = 10
BENCHMARK_WARMUP_ITERATIONS = 2

# ============================================================================
# FILE PATHS
# ============================================================================

SCREENSHOT_DIR = 'screenshots'
CALIBRATION_DIR = 'calibration'
TEMPLATE_DIR = 'templates'

# ============================================================================
# COLOR DEFINITIONS (for overlay)
# ============================================================================

COLOR_SAFE = (0, 255, 0)  # Green
COLOR_DANGER = (255, 0, 0)  # Red
COLOR_NEUTRAL = (255, 255, 0)  # Yellow
COLOR_UNKNOWN = (128, 128, 128)  # Gray

# Probability color mapping
PROB_COLOR_SAFE_THRESHOLD = 0.1
PROB_COLOR_DANGER_THRESHOLD = 0.9

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_color_for_probability(probability: float) -> Tuple[int, int, int]:
    """
    Get BGR color for a given mine probability.

    Args:
        probability: Mine probability (0.0 to 1.0)

    Returns:
        BGR color tuple
    """
    if probability < PROB_COLOR_SAFE_THRESHOLD:
        return COLOR_SAFE
    elif probability > PROB_COLOR_DANGER_THRESHOLD:
        return COLOR_DANGER
    else:
        # Interpolate between yellow and red
        # 0.1-0.5: yellow -> orange
        # 0.5-0.9: orange -> red
        t = (probability - PROB_COLOR_SAFE_THRESHOLD) / (PROB_COLOR_DANGER_THRESHOLD - PROB_COLOR_SAFE_THRESHOLD)
        r = int(255)
        g = int(255 * (1 - t))
        b = 0
        return (b, g, r)


def get_probability_opacity(probability: float) -> float:
    """
    Get overlay opacity for a given probability.

    Args:
        probability: Mine probability (0.0 to 1.0)

    Returns:
        Opacity value (0.0 to 1.0)
    """
    # Map probability to opacity range [0.1, 0.8]
    min_opacity = 0.1
    max_opacity = 0.8

    # More extreme probabilities get higher opacity
    confidence = abs(probability - 0.5) * 2  # 0.0 (uncertain) to 1.0 (certain)
    opacity = min_opacity + (max_opacity - min_opacity) * confidence

    return opacity
