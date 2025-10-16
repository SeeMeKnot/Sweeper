"""
OCR Integration Examples for Minesweeper Analyzer.

This file contains practical examples of using the OCR functionality.
"""

import cv2
import numpy as np
from pathlib import Path
import logging

from tile_classifier import TileClassifier, TileInfo
from ocr_config import OCRConfig, get_preset_config
from ocr_helper import (
    OCRPreprocessor,
    OCRValidator,
    OCRDebugger,
    compare_cv_ocr_performance
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def example_1_basic_usage():
    """Example 1: Basic tile classification with OCR."""
    print("\n=== Example 1: Basic Usage ===")

    # Initialize classifier with OCR enabled
    classifier = TileClassifier(use_ocr=True)

    # Create a sample tile image (or load from file)
    # tile_image = cv2.imread("path/to/tile.png")

    # For demonstration, create a dummy image
    tile_image = np.ones((32, 32, 3), dtype=np.uint8) * 200

    # Classify the tile
    result = classifier.classify_tile(tile_image)

    print(f"Tile State: {result.state}")
    print(f"Tile Value: {result.value}")
    print(f"Confidence: {result.confidence:.2%}")
    print(f"Method Used: {result.method}")


def example_2_hybrid_recognition():
    """Example 2: Using hybrid CV + OCR recognition."""
    print("\n=== Example 2: Hybrid Recognition ===")

    classifier = TileClassifier(use_ocr=True, prefer_ocr=False)

    # Create sample tile
    tile_image = np.ones((32, 32, 3), dtype=np.uint8) * 200

    # Get detailed hybrid recognition results
    result = classifier.recognize_number_hybrid(tile_image)

    print(f"Recognized Digit: {result['value']}")
    print(f"Confidence: {result['confidence']:.2%}")
    print(f"Detection Method: {result['method']}")

    if result['method'] == 'hybrid':
        print("Both CV and OCR agreed on the result!")


def example_3_configuration_presets():
    """Example 3: Using configuration presets."""
    print("\n=== Example 3: Configuration Presets ===")

    # Try different preset configurations
    presets = ['default', 'high_accuracy', 'fast', 'balanced']

    for preset_name in presets:
        config = get_preset_config(preset_name)
        print(f"\nPreset: {preset_name}")
        print(f"  Confidence Threshold: {config.confidence_threshold}")
        print(f"  Prefer OCR: {config.prefer_ocr}")
        print(f"  Target Size: {config.preprocess_target_size}")

        # Create classifier with this preset
        classifier = TileClassifier(
            use_ocr=config.enabled,
            ocr_confidence_threshold=config.confidence_threshold,
            prefer_ocr=config.prefer_ocr
        )


def example_4_custom_configuration():
    """Example 4: Custom OCR configuration."""
    print("\n=== Example 4: Custom Configuration ===")

    # Create custom configuration
    config = OCRConfig(
        enabled=True,
        confidence_threshold=0.7,
        prefer_ocr=True,
        languages=['en'],
        use_gpu=False,
        preprocess_target_size=(96, 96),
        save_debug_images=True,
        debug_directory="./my_debug_output"
    )

    # Validate configuration
    try:
        config.validate()
        print("Configuration is valid!")
        print(config)
    except ValueError as e:
        print(f"Invalid configuration: {e}")

    # Use configuration
    classifier = TileClassifier(
        use_ocr=config.enabled,
        ocr_confidence_threshold=config.confidence_threshold,
        prefer_ocr=config.prefer_ocr,
        ocr_languages=config.languages
    )


def example_5_preprocessing():
    """Example 5: Custom preprocessing pipeline."""
    print("\n=== Example 5: Preprocessing ===")

    preprocessor = OCRPreprocessor()

    # Create sample tile image
    tile_image = np.random.randint(100, 200, (24, 24, 3), dtype=np.uint8)

    # Apply full preprocessing pipeline
    preprocessed = preprocessor.preprocess_pipeline(
        tile_image,
        target_size=(64, 64),
        apply_morphology=True
    )

    print(f"Original size: {tile_image.shape}")
    print(f"Preprocessed size: {preprocessed.shape}")

    # Apply individual preprocessing steps
    gray = preprocessor._to_grayscale(tile_image)
    denoised = preprocessor._denoise_advanced(gray)
    enhanced = preprocessor._enhance_contrast_clahe(denoised)
    sharpened = preprocessor._sharpen_image(enhanced)
    binary = preprocessor._adaptive_binarize(sharpened)

    print("\nPreprocessing steps completed:")
    print(f"  Grayscale: {gray.shape}")
    print(f"  Denoised: {denoised.shape}")
    print(f"  Enhanced: {enhanced.shape}")
    print(f"  Sharpened: {sharpened.shape}")
    print(f"  Binary: {binary.shape}")


def example_6_debugging():
    """Example 6: Debug mode with visualization."""
    print("\n=== Example 6: Debugging ===")

    # Create debugger
    debugger = OCRDebugger(
        save_debug_images=True,
        debug_dir="./debug_ocr_examples"
    )

    # Create sample images
    original = np.random.randint(100, 200, (32, 32, 3), dtype=np.uint8)
    preprocessor = OCRPreprocessor()

    # Process and save steps
    gray = preprocessor._to_grayscale(original)
    denoised = preprocessor._denoise_advanced(gray)
    enhanced = preprocessor._enhance_contrast_clahe(denoised)
    binary = preprocessor._adaptive_binarize(enhanced)

    steps = {
        'gray': gray,
        'denoised': denoised,
        'enhanced': enhanced,
        'binary': binary
    }

    debugger.save_preprocessing_steps(original, steps, tile_id="example_tile")
    print("Debug images saved to ./debug_ocr_examples/")


def example_7_validation():
    """Example 7: OCR result validation."""
    print("\n=== Example 7: Result Validation ===")

    validator = OCRValidator()

    # Test various OCR results
    test_cases = [
        ("3", 0.85),
        ("7", 0.45),
        ("9", 0.90),  # Invalid (out of range)
        ("12", 0.80),  # Invalid (too many digits)
        ("A", 0.70),  # Invalid (not a digit)
    ]

    for text, confidence in test_cases:
        is_valid, digit = validator.validate_digit(text, confidence)

        if is_valid:
            print(f"✓ Valid: '{text}' -> {digit} (conf: {confidence:.2%})")
        else:
            print(f"✗ Invalid: '{text}' (conf: {confidence:.2%})")


def example_8_performance_comparison():
    """Example 8: Compare CV vs OCR vs Hybrid performance."""
    print("\n=== Example 8: Performance Comparison ===")

    classifier = TileClassifier(use_ocr=True)

    # Create test dataset (in real use, load actual tile images)
    test_images = []
    for digit in range(1, 9):
        # Create mock tile image (replace with real tiles)
        tile_image = np.random.randint(150, 250, (32, 32, 3), dtype=np.uint8)
        test_images.append((tile_image, digit))

    print(f"Testing on {len(test_images)} sample images...")

    # Note: This will show low accuracy on random images
    # Use real minesweeper tiles for meaningful results
    try:
        results = compare_cv_ocr_performance(
            classifier,
            test_images,
            use_hybrid=True
        )

        print("\nPerformance Results:")
        print(f"  CV-only accuracy: {results['cv_accuracy']:.2%}")
        print(f"  OCR-only accuracy: {results['ocr_accuracy']:.2%}")
        print(f"  Hybrid accuracy: {results['hybrid_accuracy']:.2%}")
        print(f"  Total samples: {results['total_samples']}")
    except Exception as e:
        print(f"Performance test skipped: {e}")


def example_9_batch_processing():
    """Example 9: Batch processing multiple tiles."""
    print("\n=== Example 9: Batch Processing ===")

    classifier = TileClassifier(use_ocr=True)

    # Create sample batch of tiles (replace with real tiles)
    tile_images = [
        np.random.randint(150, 250, (32, 32, 3), dtype=np.uint8)
        for _ in range(10)
    ]

    print(f"Processing {len(tile_images)} tiles...")

    results = []
    for idx, tile_image in enumerate(tile_images):
        result = classifier.classify_tile(tile_image)
        results.append(result)
        print(f"Tile {idx+1}: value={result.value}, "
              f"conf={result.confidence:.2%}, method={result.method}")

    # Summary statistics
    methods = [r.method for r in results]
    cv_count = methods.count('cv')
    ocr_count = methods.count('ocr')
    hybrid_count = methods.count('hybrid')

    print(f"\nMethod usage summary:")
    print(f"  CV: {cv_count}/{len(results)}")
    print(f"  OCR: {ocr_count}/{len(results)}")
    print(f"  Hybrid: {hybrid_count}/{len(results)}")


def example_10_error_handling():
    """Example 10: Error handling and fallback behavior."""
    print("\n=== Example 10: Error Handling ===")

    # Test with OCR disabled
    print("Testing with OCR disabled:")
    classifier_no_ocr = TileClassifier(use_ocr=False)
    tile_image = np.ones((32, 32, 3), dtype=np.uint8) * 200

    result = classifier_no_ocr.classify_tile(tile_image)
    print(f"  Method: {result.method} (should be 'cv')")

    # Test with invalid image
    print("\nTesting with invalid image:")
    try:
        invalid_image = np.array([])
        # This will fail gracefully
        classifier = TileClassifier(use_ocr=True)
        result = classifier.classify_tile(invalid_image)
    except Exception as e:
        print(f"  Handled error: {type(e).__name__}")

    # Test with very small image
    print("\nTesting with very small image:")
    tiny_image = np.ones((8, 8, 3), dtype=np.uint8) * 200
    classifier = TileClassifier(use_ocr=True)
    result = classifier.classify_tile(tiny_image)
    print(f"  Result: value={result.value}, method={result.method}")


def example_11_confidence_analysis():
    """Example 11: Analyzing confidence scores."""
    print("\n=== Example 11: Confidence Analysis ===")

    classifier = TileClassifier(
        use_ocr=True,
        ocr_confidence_threshold=0.5
    )

    # Process tiles and categorize by confidence
    tile_images = [
        np.random.randint(150, 250, (32, 32, 3), dtype=np.uint8)
        for _ in range(20)
    ]

    high_conf = []
    medium_conf = []
    low_conf = []

    for tile_image in tile_images:
        result = classifier.classify_tile(tile_image)

        if result.confidence >= 0.8:
            high_conf.append(result)
        elif result.confidence >= 0.5:
            medium_conf.append(result)
        else:
            low_conf.append(result)

    print(f"High confidence (≥0.8): {len(high_conf)}/{len(tile_images)}")
    print(f"Medium confidence (0.5-0.8): {len(medium_conf)}/{len(tile_images)}")
    print(f"Low confidence (<0.5): {len(low_conf)}/{len(tile_images)}")

    if low_conf:
        print("\nLow confidence detections should be reviewed:")
        for idx, result in enumerate(low_conf[:3]):  # Show first 3
            print(f"  {idx+1}. value={result.value}, "
                  f"conf={result.confidence:.2%}, method={result.method}")


def example_12_integration_with_board():
    """Example 12: Integration with board detection."""
    print("\n=== Example 12: Board Integration ===")

    classifier = TileClassifier(use_ocr=True)

    # Simulate board of tiles (in real use, extract from board_detector)
    board_size = (8, 8)
    board_tiles = []

    print(f"Processing {board_size[0]}x{board_size[1]} board...")

    for row in range(board_size[0]):
        row_tiles = []
        for col in range(board_size[1]):
            # Create mock tile (replace with actual extracted tile)
            tile_image = np.random.randint(150, 250, (32, 32, 3), dtype=np.uint8)
            result = classifier.classify_tile(tile_image)
            row_tiles.append(result.value)

        board_tiles.append(row_tiles)

    # Print board
    print("\nDetected board values:")
    for row in board_tiles:
        print("  " + " ".join(f"{v:2d}" if v >= 0 else " ?" for v in row))


def run_all_examples():
    """Run all examples."""
    print("=" * 60)
    print("OCR Integration Examples for Minesweeper Analyzer")
    print("=" * 60)

    examples = [
        example_1_basic_usage,
        example_2_hybrid_recognition,
        example_3_configuration_presets,
        example_4_custom_configuration,
        example_5_preprocessing,
        example_6_debugging,
        example_7_validation,
        # example_8_performance_comparison,  # Requires real tiles
        example_9_batch_processing,
        example_10_error_handling,
        example_11_confidence_analysis,
        example_12_integration_with_board,
    ]

    for example_func in examples:
        try:
            example_func()
        except Exception as e:
            print(f"\nError in {example_func.__name__}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("Examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    # Run specific example
    # example_1_basic_usage()

    # Or run all examples
    run_all_examples()
