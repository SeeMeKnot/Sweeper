# RGB Color Analysis - Minesweeper Tiles

## Extracted Color Profiles from Screenshots

Based on analysis of 4 screenshots (board_capture_20251013_*):

### Identified Tile Types

#### 1. NUMBER_1 (Blue)
- **Mean RGB**: (78, 109, 134)
- **Std RGB**: (16, 31, 43)
- **Mean HSV**: (104.2, 86.2, 135.3)
- **Samples**: 75
- **Confidence**: 70%
- **Notes**: Blue colored digit, moderate variance

#### 2. NUMBER_2 (Green)
- **Mean RGB**: (71, 106, 81)
- **Std RGB**: (11, 29, 8)
- **Mean HSV**: (88.7, 79.4, 111.5)
- **Samples**: 23
- **Confidence**: 84%
- **Notes**: Green colored digit

#### 3. NUMBER_7 (Black/Dark)
- **Mean RGB**: (53, 59, 65)
- **Std RGB**: (16, 18, 20)
- **Mean HSV**: (83.2, 42.9, 66.3)
- **Samples**: 22
- **Confidence**: 82%
- **Notes**: Very dark, almost black

#### 4. MINE
- **Mean RGB**: (75, 83, 91)
- **Std RGB**: (5, 5, 5)
- **Mean HSV**: (105.0, 46.5, 91.9)
- **Samples**: 166
- **Confidence**: 95%
- **Notes**: Gray tile with dark mine symbol, very consistent colors

#### 5. FLAGGED
- **Mean RGB**: (108, 81, 88)
- **Std RGB**: (35, 8, 11)
- **Mean HSV**: (123.6, 81.6, 123.4)
- **Samples**: 7
- **Confidence**: 82%
- **Notes**: Contains red flag marker, high variance in R channel

#### 6. UNKNOWN (Likely Covered + Empty tiles)
- **Mean RGB**: (70, 78, 86)
- **Std RGB**: (9, 9, 9)
- **Mean HSV**: (105.0, 47.7, 86.5)
- **Samples**: 331 (largest category!)
- **Confidence**: 91%
- **Notes**: This category needs to be split into COVERED and EMPTY

## Analysis & Issues

### Problem: UNKNOWN Category
The "unknown" category contains 331 samples - the majority of tiles. This is likely a mix of:
- **Covered tiles** (unclicked, 3D raised appearance)
- **Empty tiles** (clicked, dark flat appearance)

### Color Similarity Issue
- **Unknown RGB**: (70, 78, 86)
- **Mine RGB**: (75, 83, 91)
- **Difference**: Only 5-6 points per channel!

This explains why the current classifier struggles.

### Missing Tile Types
From visual inspection of screenshots, these are NOT in the calibration:
- **Number 3** (Red) - visible in screenshots
- **Number 4** (Dark Blue)
- **Number 5** (Dark Red/Maroon)
- **Number 6** (Cyan)
- **Number 8** (Gray)
- **Covered tiles** (explicit category)
- **Empty tiles** (explicit category)

## Recommendations

### 1. Improve _classify_tile_appearance() in color_calibrator.py
Need better heuristics to differentiate:
- **Covered**: variance 400-1200, saturation 20-60, brightness 90-130
- **Empty**: variance < 150, saturation < 30, brightness 60-100
- **Numbers**: variance > 500, saturation > 70

### 2. Update tile_classifier.py Color Ranges
Use the actual extracted RGB values:
- Number 1 (Blue): RGB ~(78, 109, 134), HSV H=104
- Number 2 (Green): RGB ~(71, 106, 81), HSV H=89
- Mine: RGB ~(75, 83, 91) - very gray

### 3. Improve is_covered() Method
Current threshold: variance < 500
Should be: variance in range 400-1200 AND low saturation

### 4. Improve is_mine() Method
Current check: dark pixels 5-40%
Should also check: overall gray color RGB ~(75, 83, 91)

### 5. OCR Preprocessing
The numbers are small (~16-23 pixels). Current preprocessing:
- Upscales to minimum 32x32
- CLAHE with clipLimit=3.0
- Bilateral filter
- Adaptive thresholding

Recommendations:
- Increase upscaling to 48x48 or 64x64
- Try different CLAHE clipLimit (2.0-4.0)
- Test with morphological operations

## Actual RGB Values Summary

| Tile Type | RGB (R, G, B) | HSV (H, S, V) | Notes |
|-----------|---------------|---------------|-------|
| Number 1 | (78, 109, 134) | (104, 86, 135) | Blue |
| Number 2 | (71, 106, 81) | (89, 79, 112) | Green |
| Number 7 | (53, 59, 65) | (83, 43, 66) | Black |
| Mine | (75, 83, 91) | (105, 47, 92) | Gray |
| Flagged | (108, 81, 88) | (124, 82, 123) | Red marker |
| Unknown* | (70, 78, 86) | (105, 48, 86) | Mixed |

*Unknown needs to be split into COVERED and EMPTY
