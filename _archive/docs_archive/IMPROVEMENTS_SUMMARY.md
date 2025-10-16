# Tile Classification Improvements Summary

## Changes Made

### 1. Color Calibration System
- ✅ Created calibration from 4 screenshots using `ColorCalibrator`
- ✅ Extracted actual RGB values for tile types:
  - Mine: RGB(75, 83, 91)
  - Number 1 (Blue): RGB(78, 109, 134)
  - Number 2 (Green): RGB(71, 106, 81)
  - Number 7 (Black): RGB(53, 59, 65)
  - Flagged: RGB(108, 81, 88)
  - Unknown (covered/empty mix): RGB(70, 78, 86)

### 2. Enhanced `is_covered()` Method
**Before:**
- Simple variance check < 500
- Basic brightness and saturation checks

**After:**
- Variance range check: 400-1200 (detects 3D appearance)
- RGB color range check: (70-110, 78-118, 86-126)
- Saturation range: 15-75 (grayish)
- Brightness range: 85-135 (medium)
- More precise covered tile detection

### 3. Enhanced `is_mine()` Method
**Before:**
- Only dark pixel percentage (5-40%)
- Edge density check > 10%

**After:**
- RGB color match: (65-85, 73-93, 81-101) - matches mine RGB(75, 83, 91)
- Dark pixel percentage: 10-45%
- Edge density check > 8%
- Uses color OR shape detection (more robust)

### 4. Enhanced `is_empty_tile()` Method
**Before:**
- Simple variance < 100

**After:**
- Very low variance < 150 (flat, no 3D)
- Darker brightness range: 55-105
- Low saturation < 35
- RGB range check: (45-75, 63-93, 75-105)
- Better differentiation from covered tiles

### 5. Improved `_recognize_by_color()` Method
**Before:**
- Generic HSV ranges for numbers
- Single threshold check

**After:**
- Uses ACTUAL extracted RGB values as references
- Hybrid scoring: HSV range (60%) + RGB distance (40%)
- Reference RGBs:
  - Number 1: (78, 109, 134)
  - Number 2: (71, 106, 81)
  - Number 7: (53, 59, 65)
- Requires minimum score threshold > 0.15

### 6. Enhanced OCR Preprocessing
**Before:**
- Upscale to 32x32
- CLAHE clipLimit=3.0
- Simple adaptive thresholding

**After:**
- Aggressive upscaling to 64x64 (minimum 3x scale)
- CLAHE clipLimit=4.0 with smaller tile grid (4x4)
- Morphological operations to thicken digits
- Otsu's thresholding (better for digits)
- Additional cleanup with open/close operations
- Larger padding (15 pixels vs 10)

### 7. Fixed JSON Serialization Bug
- Fixed numpy int64 serialization issue in `color_calibrator.py`
- Converted numpy types to Python native types: `int(x)` and `float(x)`

## Test Results

### Overall Performance
- **Total tiles analyzed**: 624 tiles across 3 screenshots
- **Classification rate**: 100.0% (0 unknown tiles)
- **Classification breakdown**:
  - Covered: 32 (5.1%)
  - Empty: 0 (0.0%)
  - Numbers: 166 (26.6%)
  - Mines: 420 (67.3%)
  - Flagged: 6 (1.0%)

### Issues Identified

#### Issue #1: Over-classification as "mine"
- **Problem**: 67.3% of tiles classified as mines (too high)
- **Cause**: RGB similarity between "mine" (75, 83, 91) and "unknown/covered" (70, 78, 86)
- **Impact**: Covered tiles being misclassified as mines

#### Issue #2: Zero empty tiles detected
- **Problem**: 0% empty tiles detected
- **Cause**: Empty tile detection thresholds may be too strict
- **Impact**: Empty tiles likely classified as mines or covered

#### Issue #3: Color profile limitations
- **Problem**: Only 6 profiles created (missing covered, empty, numbers 3-6, 8)
- **Cause**: `_classify_tile_appearance()` in color_calibrator not detecting all types
- **Impact**: Falling back to CV-based detection for many tiles

## Recommendations for Further Improvement

### High Priority

1. **Improve covered vs mine differentiation**
   - Add variance-based differentiation (covered has higher variance 400-1200)
   - Tighten mine RGB range
   - Use HSV saturation more strictly

2. **Fix empty tile detection**
   - Review actual empty tile samples from screenshots
   - Adjust brightness and variance thresholds
   - May need to be darker (60-90 brightness range)

3. **Improve color_calibrator tile classification**
   - Update `_classify_tile_appearance()` to detect more tile types
   - Better variance thresholds for covered (400-1200)
   - Better thresholds for empty tiles

### Medium Priority

4. **Add missing number profiles**
   - Number 3 (Red) - visible in screenshots but not calibrated
   - Numbers 4, 5, 6, 8 - need samples

5. **Test OCR improvements**
   - Verify OCR accuracy on numbers
   - May need to adjust preprocessing parameters
   - Consider using tesseract as fallback

6. **Create test with ground truth**
   - Manually label tiles in one screenshot
   - Calculate true accuracy metrics
   - Identify specific misclassification patterns

### Low Priority

7. **Optimize performance**
   - Profile slow operations
   - Consider caching preprocessed images
   - Optimize color matching algorithms

8. **Add confidence calibration**
   - Adjust confidence scores based on actual accuracy
   - Lower confidence for ambiguous cases
   - Add uncertainty estimation

## RGB Color Reference (Quick Lookup)

| Tile Type | RGB (R, G, B) | HSV (H, S, V) | Variance Range |
|-----------|---------------|---------------|----------------|
| Covered | ~(80-100, 88-108, 96-116) | (105, 20-70, 90-130) | 400-1200 |
| Empty | ~(50-70, 68-88, 80-100) | (105, <35, 60-100) | <150 |
| Mine | **(75, 83, 91)** | (105, 47, 92) | 500-1000 |
| Number 1 | **(78, 109, 134)** | (104, 86, 135) | >1500 |
| Number 2 | **(71, 106, 81)** | (89, 79, 112) | >1500 |
| Number 7 | **(53, 59, 65)** | (83, 43, 66) | variable |
| Flagged | (108, 81, 88) | (124, 82, 123) | variable |

## Files Modified

1. **C:\Users\tanea\Desktop\1m\Sweeper\data\vision\tile_classifier.py**
   - Updated `is_covered()`, `is_mine()`, `_is_empty_tile()`
   - Enhanced `_recognize_by_color()` with actual RGB values
   - Improved `_preprocess_for_ocr()` with better upscaling and morphology

2. **C:\Users\tanea\Desktop\1m\Sweeper\data\vision\color_calibrator.py**
   - Fixed JSON serialization bug (numpy int64 → Python int)
   - Line 331-334: Convert numpy types to native Python types

## Files Created

1. **C:\Users\tanea\Desktop\1m\Sweeper\calibration\default.json**
   - Color calibration file with 6 profiles

2. **C:\Users\tanea\Desktop\1m\Sweeper\calibration\RGB_ANALYSIS.md**
   - Detailed RGB analysis and recommendations

3. **C:\Users\tanea\Desktop\1m\Sweeper\calibration\calibration_report.txt**
   - Human-readable calibration report

4. **C:\Users\tanea\Desktop\1m\Sweeper\data\test_improved_classifier.py**
   - Test script for validating improvements

5. **C:\Users\tanea\Desktop\1m\Sweeper\data\analyze_screenshots.py**
   - Initial RGB extraction script

6. **C:\Users\tanea\Desktop\1m\Sweeper\data\calibrate_from_screenshots.py**
   - Calibration generation script

## Next Steps

1. Fine-tune covered vs mine differentiation (most critical)
2. Fix empty tile detection
3. Improve color_calibrator to detect all tile types
4. Create ground truth labeled dataset for accuracy measurement
5. Test on new screenshots to validate improvements
