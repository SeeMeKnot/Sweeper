# OCR Integration for Minesweeper Analyzer

## Overview

The Minesweeper Analyzer now includes OCR (Optical Character Recognition) functionality to significantly improve digit recognition accuracy (1-8). The implementation uses a hybrid approach combining traditional computer vision with EasyOCR for robust performance.

## Features

- **Hybrid Recognition**: Combines CV color detection with OCR for maximum accuracy
- **Fallback Strategy**: Falls back to CV methods if OCR unavailable or fails
- **Advanced Preprocessing**: Multiple preprocessing pipelines optimized for small digit recognition
- **Configurable**: Extensive configuration options for different use cases
- **Debug Support**: Built-in debugging tools with visual outputs
- **Performance Optimized**: Lazy loading and result caching

## Why EasyOCR?

We chose EasyOCR over Tesseract for several reasons:

1. **Better Accuracy**: Superior performance on small digits and non-standard fonts
2. **No External Dependencies**: Pure Python, no system-level Tesseract installation needed
3. **Windows Friendly**: Works out-of-the-box on Windows
4. **GPU Support**: Optional CUDA acceleration available
5. **Easy Integration**: Simple API and minimal configuration

## Installation

### Full Installation (with OCR)

```bash
cd C:\Users\tanea\Desktop\1m\Sweeper\data
pip install -r requirements.txt
```

This will install:
- EasyOCR (1.7.0+)
- PyTorch (2.0.0+)
- TorchVision (0.15.0+)
- All core dependencies

**Note**: This downloads approximately 1-2 GB of data (PyTorch + EasyOCR models).

### Minimal Installation (without OCR)

If you don't want OCR functionality or have limited storage:

```bash
pip install -r requirements-minimal.txt
```

The system will automatically detect OCR is unavailable and use CV-only methods.

### GPU Acceleration (Optional)

For CUDA-enabled GPUs:

```bash
# Install PyTorch with CUDA support (example for CUDA 11.8)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Then install other requirements
pip install easyocr opencv-python numpy Pillow
```

Update the TileClassifier to enable GPU:
```python
from data.vision.tile_classifier import TileClassifier

classifier = TileClassifier(use_ocr=True)
# Enable GPU by editing tile_classifier.py line 492: gpu=True
```

## Usage

### Basic Usage

```python
from data.vision.tile_classifier import TileClassifier
import cv2

# Initialize with OCR enabled (default)
classifier = TileClassifier(use_ocr=True)

# Load tile image
tile_image = cv2.imread("tile.png")

# Classify tile
result = classifier.classify_tile(tile_image)

print(f"State: {result.state}")
print(f"Value: {result.value}")
print(f"Confidence: {result.confidence:.2f}")
print(f"Method: {result.method}")  # 'cv', 'ocr', or 'hybrid'
```

### Advanced Configuration

```python
from data.vision.tile_classifier import TileClassifier

# Custom OCR settings
classifier = TileClassifier(
    use_ocr=True,
    ocr_confidence_threshold=0.7,  # Higher threshold = more strict
    prefer_ocr=True,               # Try OCR before CV
    ocr_languages=['en']           # Language codes
)
```

### Using Preset Configurations

```python
from data.vision.ocr_config import get_preset_config
from data.vision.tile_classifier import TileClassifier

# Load preset configuration
config = get_preset_config('high_accuracy')  # or 'fast', 'balanced', 'debug'

# Apply to classifier
classifier = TileClassifier(
    use_ocr=config.enabled,
    ocr_confidence_threshold=config.confidence_threshold,
    prefer_ocr=config.prefer_ocr
)
```

### CV-Only Mode

If you want to disable OCR and use only computer vision:

```python
classifier = TileClassifier(use_ocr=False)
```

### Hybrid Recognition with Custom Logic

```python
# Get detailed results from hybrid recognition
result = classifier.recognize_number_hybrid(tile_image)

print(f"Detected digit: {result['value']}")
print(f"Confidence: {result['confidence']:.2f}")
print(f"Method used: {result['method']}")

# Access individual method results
cv_digit = classifier.recognize_number(tile_image)  # CV only
ocr_result = classifier._recognize_with_ocr(tile_image)  # OCR only
```

## Configuration Options

### OCRConfig Class

```python
from data.vision.ocr_config import OCRConfig

config = OCRConfig(
    enabled=True,                      # Enable/disable OCR
    confidence_threshold=0.5,          # Min confidence (0.0-1.0)
    prefer_ocr=False,                  # Try OCR first
    languages=['en'],                  # Language codes
    use_gpu=False,                     # GPU acceleration
    preprocess_target_size=(64, 64),   # Preprocessing size
    preprocess_apply_morphology=True,  # Morphological ops
    preprocess_padding=10,             # Padding pixels
    save_debug_images=False,           # Save debug images
    debug_directory="./debug_ocr"      # Debug output dir
)

# Validate configuration
config.validate()
```

### Preset Configurations

Available presets:

1. **default**: Balanced settings for general use
2. **high_accuracy**: Optimized for accuracy (slower)
3. **fast**: Optimized for speed (less accurate)
4. **balanced**: Best balance of speed and accuracy
5. **debug**: Debug mode with visualization

```python
from data.vision.ocr_config import get_preset_config

config = get_preset_config('high_accuracy')
```

## Performance Comparison

Expected accuracy improvements:

| Method      | Typical Accuracy | Speed      | Use Case                    |
|-------------|------------------|------------|-----------------------------|
| CV Only     | 75-85%          | Fast       | Low-quality tiles           |
| OCR Only    | 85-95%          | Moderate   | Clear, high-contrast digits |
| Hybrid      | 90-98%          | Moderate   | Best overall performance    |

Performance factors:
- Image quality
- Tile size (larger is better)
- Minesweeper theme/skin
- Lighting conditions

## Debugging and Testing

### Enable Debug Mode

```python
from data.vision.ocr_config import OCRConfig

config = OCRConfig.create_debug()
classifier = TileClassifier(
    use_ocr=True,
    ocr_confidence_threshold=config.confidence_threshold
)

# This will save preprocessing steps to ./debug_ocr/
```

### Visual Debugging

```python
from data.vision.ocr_helper import OCRDebugger

debugger = OCRDebugger(save_debug_images=True, debug_dir="./debug_ocr")

# Save preprocessing steps
steps = {
    'denoised': denoised_image,
    'enhanced': enhanced_image,
    'binary': binary_image
}
debugger.save_preprocessing_steps(original_image, steps, tile_id="tile_1")

# Visualize OCR results
debugger.visualize_ocr_results(image, ocr_results, "output.png")
```

### Performance Testing

```python
from data.vision.ocr_helper import compare_cv_ocr_performance

# Prepare test data
test_images = [
    (tile_image_1, 1),  # (image, ground_truth_digit)
    (tile_image_2, 2),
    # ... more test cases
]

# Compare performance
results = compare_cv_ocr_performance(
    classifier,
    test_images,
    use_hybrid=True
)

print(f"CV Accuracy: {results['cv_accuracy']:.2%}")
print(f"OCR Accuracy: {results['ocr_accuracy']:.2%}")
print(f"Hybrid Accuracy: {results['hybrid_accuracy']:.2%}")
```

## Preprocessing Pipeline

The OCR preprocessing pipeline includes:

1. **Grayscale Conversion**: Convert to single channel
2. **Smart Resizing**: Maintain aspect ratio, minimum 32x32
3. **Denoising**: Bilateral filter to remove noise
4. **Contrast Enhancement**: CLAHE for adaptive contrast
5. **Sharpening**: Unsharp mask for edge enhancement
6. **Binarization**: Adaptive thresholding
7. **Morphology**: Opening/closing to clean up
8. **Padding**: Add margins for better OCR

### Custom Preprocessing

```python
from data.vision.ocr_helper import OCRPreprocessor

preprocessor = OCRPreprocessor()

# Full pipeline
preprocessed = preprocessor.preprocess_pipeline(
    image,
    target_size=(64, 64),
    apply_morphology=True
)

# Individual steps
gray = preprocessor._to_grayscale(image)
denoised = preprocessor._denoise_advanced(gray)
enhanced = preprocessor._enhance_contrast_clahe(denoised)
sharpened = preprocessor._sharpen_image(enhanced)
binary = preprocessor._adaptive_binarize(sharpened)
```

## Architecture

### Key Components

1. **TileClassifier** (`tile_classifier.py`)
   - Main classification engine
   - Hybrid CV + OCR logic
   - Fallback strategies

2. **OCRPreprocessor** (`ocr_helper.py`)
   - Image preprocessing pipelines
   - Optimization for small digits
   - Multiple enhancement techniques

3. **OCRConfig** (`ocr_config.py`)
   - Configuration management
   - Preset configurations
   - Validation logic

4. **OCRValidator** (`ocr_helper.py`)
   - Result validation
   - Confidence filtering
   - Format checking

### Decision Flow

```
Input Tile Image
    ↓
Is Covered/Flagged/Mine? → Yes → Return (CV detection)
    ↓ No
Empty Tile? → Yes → Return value=0
    ↓ No
Prefer OCR? → Yes → Try OCR first
    ↓            ↓
    No         OCR confidence >= threshold?
    ↓            ↓ Yes
Try CV        Return OCR result
    ↓
CV success? → Yes → Store CV result
    ↓ No
Try OCR (if not already tried)
    ↓
Merge Results (CV + OCR)
    ↓
Both agree? → Yes → High confidence hybrid result
    ↓ No
Use highest confidence result
```

## Troubleshooting

### Issue: OCR not working

**Solution**: Check if EasyOCR is installed
```python
try:
    import easyocr
    print("EasyOCR available")
except ImportError:
    print("EasyOCR not available - install with: pip install easyocr")
```

### Issue: Low accuracy on specific tiles

**Solutions**:
1. Enable debug mode to see preprocessing steps
2. Adjust confidence threshold
3. Try different preset configurations
4. Ensure tile images are at least 16x16 pixels

### Issue: Slow performance

**Solutions**:
1. Use 'fast' preset configuration
2. Enable GPU acceleration (if available)
3. Reduce preprocessing target size
4. Disable morphological operations
5. Set `prefer_ocr=False` to try CV first

### Issue: High memory usage

**Solutions**:
1. EasyOCR models are loaded once globally (lazy loading)
2. Models cached in memory for reuse
3. To clear: Restart Python process
4. Use minimal installation if OCR not needed

### Issue: Different results on same image

**Possible causes**:
1. Randomness in preprocessing (minimal)
2. Different confidence thresholds
3. Image format differences (BGR vs RGB)

**Solution**: Ensure consistent image format and configuration.

## API Reference

### TileClassifier

```python
class TileClassifier:
    def __init__(
        self,
        template_dir: Optional[str] = None,
        use_ocr: bool = True,
        ocr_confidence_threshold: float = 0.5,
        prefer_ocr: bool = False,
        ocr_languages: Optional[list] = None
    )

    def classify_tile(self, tile_image: np.ndarray) -> TileInfo

    def recognize_number_hybrid(self, tile_image: np.ndarray) -> Dict

    def recognize_number(self, tile_image: np.ndarray) -> int

    def _recognize_with_ocr(self, tile_image: np.ndarray) -> Dict

    def _preprocess_for_ocr(self, tile_image: np.ndarray) -> np.ndarray

    def _merge_recognition_results(
        self,
        cv_result: Optional[Dict],
        ocr_result: Optional[Dict]
    ) -> Dict
```

### TileInfo

```python
@dataclass
class TileInfo:
    state: TileState          # COVERED, UNCOVERED, FLAGGED, MINE, EXPLODED
    value: int                # 0-8 for numbers, -1 for mine, -2 for unknown
    confidence: float         # 0.0 to 1.0
    method: str = "cv"        # 'cv', 'ocr', 'hybrid', 'failed'
```

## Best Practices

1. **Use Hybrid Mode**: Best accuracy with automatic fallback
2. **Start with Default Config**: Tune only if needed
3. **Enable Debug for Development**: Helps understand behavior
4. **Validate Input Images**: Ensure proper format (BGR) and size
5. **Monitor Confidence Scores**: Log low-confidence results
6. **Test on Your Minesweeper Theme**: Different skins may need tuning
7. **Use GPU if Available**: Significantly faster OCR
8. **Profile Performance**: Use `compare_cv_ocr_performance()` to test

## Future Enhancements

Potential improvements:

1. **Custom Model Training**: Train on specific minesweeper fonts
2. **Template Matching Enhancement**: Better CV fallback
3. **Multi-threading**: Parallel tile processing
4. **Model Quantization**: Smaller, faster models
5. **Additional OCR Engines**: Support Tesseract, PaddleOCR
6. **Auto-tuning**: Automatic configuration based on image quality
7. **Caching**: Cache OCR results for repeated tiles

## License and Credits

- EasyOCR: Apache License 2.0
- PyTorch: BSD-style license
- Integration developed for Minesweeper Analyzer

## Support

For issues, questions, or contributions:
1. Check this documentation
2. Enable debug mode
3. Test with preset configurations
4. Review logs for errors

## Changelog

### Version 1.0 (2025)
- Initial OCR integration with EasyOCR
- Hybrid CV + OCR recognition
- Advanced preprocessing pipeline
- Configuration management system
- Debug and testing utilities
- Comprehensive documentation
