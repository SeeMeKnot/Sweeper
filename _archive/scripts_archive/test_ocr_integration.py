"""
Test script for OCR integration.

Run this script to verify that the OCR integration is working correctly.
"""

import sys
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_imports():
    """Test that all required modules can be imported."""
    print("\n" + "="*60)
    print("Testing Imports")
    print("="*60)

    tests = []

    # Core dependencies
    try:
        import numpy as np
        print(f"✓ NumPy {np.__version__}")
        tests.append(True)
    except ImportError as e:
        print(f"✗ NumPy: {e}")
        tests.append(False)

    try:
        import cv2
        print(f"✓ OpenCV {cv2.__version__}")
        tests.append(True)
    except ImportError as e:
        print(f"✗ OpenCV: {e}")
        tests.append(False)

    try:
        from PIL import Image
        print(f"✓ Pillow")
        tests.append(True)
    except ImportError as e:
        print(f"✗ Pillow: {e}")
        tests.append(False)

    # OCR dependencies
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        print(f"✓ PyTorch {torch.__version__} (CUDA: {cuda_available})")
        tests.append(True)
    except ImportError as e:
        print(f"✗ PyTorch: {e}")
        tests.append(False)

    try:
        import easyocr
        print(f"✓ EasyOCR")
        tests.append(True)
    except ImportError as e:
        print(f"✗ EasyOCR: {e}")
        print("  Install with: pip install easyocr")
        tests.append(False)

    # Project modules
    try:
        from tile_classifier import TileClassifier
        print(f"✓ TileClassifier")
        tests.append(True)
    except ImportError as e:
        print(f"✗ TileClassifier: {e}")
        tests.append(False)

    try:
        from ocr_helper import OCRPreprocessor, OCRValidator
        print(f"✓ OCR Helper modules")
        tests.append(True)
    except ImportError as e:
        print(f"✗ OCR Helper: {e}")
        tests.append(False)

    try:
        from ocr_config import OCRConfig, get_preset_config
        print(f"✓ OCR Config")
        tests.append(True)
    except ImportError as e:
        print(f"✗ OCR Config: {e}")
        tests.append(False)

    success_rate = sum(tests) / len(tests) if tests else 0
    print(f"\nImport Success Rate: {success_rate:.1%} ({sum(tests)}/{len(tests)})")

    return all(tests)


def test_classifier_initialization():
    """Test TileClassifier initialization."""
    print("\n" + "="*60)
    print("Testing Classifier Initialization")
    print("="*60)

    try:
        from tile_classifier import TileClassifier

        # Test with OCR enabled
        print("\nInitializing with OCR enabled...")
        classifier = TileClassifier(use_ocr=True)
        print(f"✓ Classifier initialized")
        print(f"  OCR enabled: {classifier.use_ocr}")
        print(f"  OCR threshold: {classifier.ocr_confidence_threshold}")
        print(f"  Prefer OCR: {classifier.prefer_ocr}")

        # Test with OCR disabled
        print("\nInitializing with OCR disabled...")
        classifier_no_ocr = TileClassifier(use_ocr=False)
        print(f"✓ Classifier initialized (OCR disabled)")

        return True

    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_basic_classification():
    """Test basic tile classification."""
    print("\n" + "="*60)
    print("Testing Basic Classification")
    print("="*60)

    try:
        from tile_classifier import TileClassifier
        import numpy as np

        classifier = TileClassifier(use_ocr=True)

        # Test with different tile types
        test_cases = [
            ("Empty tile (gray)", np.ones((32, 32, 3), dtype=np.uint8) * 192),
            ("Dark tile", np.ones((32, 32, 3), dtype=np.uint8) * 50),
            ("White tile", np.ones((32, 32, 3), dtype=np.uint8) * 255),
        ]

        results = []
        for name, tile_image in test_cases:
            try:
                result = classifier.classify_tile(tile_image)
                print(f"\n{name}:")
                print(f"  State: {result.state.value}")
                print(f"  Value: {result.value}")
                print(f"  Confidence: {result.confidence:.2%}")
                print(f"  Method: {result.method}")
                results.append(True)
            except Exception as e:
                print(f"\n{name}: ✗ Failed - {e}")
                results.append(False)

        success_rate = sum(results) / len(results) if results else 0
        print(f"\nClassification Success Rate: {success_rate:.1%}")

        return all(results)

    except Exception as e:
        print(f"✗ Classification test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ocr_preprocessing():
    """Test OCR preprocessing pipeline."""
    print("\n" + "="*60)
    print("Testing OCR Preprocessing")
    print("="*60)

    try:
        from ocr_helper import OCRPreprocessor
        import numpy as np

        preprocessor = OCRPreprocessor()

        # Create test image
        test_image = np.random.randint(100, 200, (24, 24, 3), dtype=np.uint8)
        print(f"Test image size: {test_image.shape}")

        # Test preprocessing pipeline
        preprocessed = preprocessor.preprocess_pipeline(
            test_image,
            target_size=(64, 64),
            apply_morphology=True
        )

        print(f"✓ Preprocessing successful")
        print(f"  Output size: {preprocessed.shape}")
        print(f"  Output type: {preprocessed.dtype}")

        # Test individual steps
        gray = preprocessor._to_grayscale(test_image)
        denoised = preprocessor._denoise_advanced(gray)
        enhanced = preprocessor._enhance_contrast_clahe(denoised)
        sharpened = preprocessor._sharpen_image(enhanced)
        binary = preprocessor._adaptive_binarize(sharpened)

        print(f"✓ All preprocessing steps completed")

        return True

    except Exception as e:
        print(f"✗ Preprocessing test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_configuration():
    """Test OCR configuration."""
    print("\n" + "="*60)
    print("Testing OCR Configuration")
    print("="*60)

    try:
        from ocr_config import OCRConfig, get_preset_config, PRESET_CONFIGS

        # Test default config
        config = OCRConfig.create_default()
        config.validate()
        print(f"✓ Default config valid")

        # Test all presets
        print(f"\nTesting {len(PRESET_CONFIGS)} presets:")
        for preset_name in PRESET_CONFIGS:
            config = get_preset_config(preset_name)
            config.validate()
            print(f"  ✓ {preset_name}")

        # Test custom config
        custom_config = OCRConfig(
            enabled=True,
            confidence_threshold=0.6,
            prefer_ocr=False
        )
        custom_config.validate()
        print(f"✓ Custom config valid")

        # Test config methods
        config_dict = custom_config.to_dict()
        config_from_dict = OCRConfig.from_dict(config_dict)
        print(f"✓ Config serialization works")

        return True

    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_hybrid_recognition():
    """Test hybrid CV + OCR recognition."""
    print("\n" + "="*60)
    print("Testing Hybrid Recognition")
    print("="*60)

    try:
        from tile_classifier import TileClassifier
        import numpy as np

        classifier = TileClassifier(
            use_ocr=True,
            prefer_ocr=False,
            ocr_confidence_threshold=0.5
        )

        # Test hybrid recognition
        test_image = np.random.randint(150, 250, (32, 32, 3), dtype=np.uint8)

        result = classifier.recognize_number_hybrid(test_image)

        print(f"✓ Hybrid recognition completed")
        print(f"  Value: {result['value']}")
        print(f"  Confidence: {result['confidence']:.2%}")
        print(f"  Method: {result['method']}")

        # Test CV-only
        cv_result = classifier.recognize_number(test_image)
        print(f"✓ CV-only recognition: {cv_result}")

        # Test OCR-only (if available)
        if classifier.use_ocr:
            ocr_result = classifier._recognize_with_ocr(test_image)
            print(f"✓ OCR-only recognition: {ocr_result['value']}")
        else:
            print(f"⚠ OCR not available (skipping OCR-only test)")

        return True

    except Exception as e:
        print(f"✗ Hybrid recognition test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_validation():
    """Test OCR validation."""
    print("\n" + "="*60)
    print("Testing OCR Validation")
    print("="*60)

    try:
        from ocr_helper import OCRValidator

        validator = OCRValidator()

        # Test cases
        test_cases = [
            ("3", 0.85, True),
            ("7", 0.45, True),
            ("9", 0.90, False),  # Out of range
            ("12", 0.80, False),  # Too many digits
            ("A", 0.70, False),  # Not a digit
            ("", 0.50, False),  # Empty
        ]

        results = []
        for text, conf, expected_valid in test_cases:
            is_valid, digit = validator.validate_digit(text, conf)
            status = "✓" if is_valid == expected_valid else "✗"
            print(f"{status} '{text}' (conf={conf:.2f}): valid={is_valid}, digit={digit}")
            results.append(is_valid == expected_valid)

        success_rate = sum(results) / len(results) if results else 0
        print(f"\nValidation Success Rate: {success_rate:.1%}")

        return all(results)

    except Exception as e:
        print(f"✗ Validation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*70)
    print(" OCR Integration Test Suite")
    print("="*70)

    tests = [
        ("Imports", test_imports),
        ("Classifier Initialization", test_classifier_initialization),
        ("Basic Classification", test_basic_classification),
        ("OCR Preprocessing", test_ocr_preprocessing),
        ("Configuration", test_configuration),
        ("Hybrid Recognition", test_hybrid_recognition),
        ("Validation", test_validation),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "="*70)
    print(" Test Summary")
    print("="*70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} {test_name}")

    print("-" * 70)
    print(f"Overall: {passed}/{total} tests passed ({passed/total:.1%})")

    if passed == total:
        print("\n🎉 All tests passed! OCR integration is working correctly.")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
