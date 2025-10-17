# Minesweeper Analyzer

## Overview
A computer vision-based Minesweeper solver that captures your screen, detects the game board, classifies tiles, calculates mine probabilities, and displays a transparent overlay showing safe moves in real-time.

## Core Features
- **Screen Capture**: Interactive region selection to capture any Minesweeper game
- **Grid Detection**: Automatic board detection with adaptive edge detection and morphological preprocessing
- **Tile Classification**: Multi-method approach using training data, template matching, OCR, and color analysis
- **Probability Solver**: Constraint satisfaction with OR-Tools for calculating exact mine probabilities
- **Overlay Display**: Transparent, click-through window showing probability heatmap over the game
- **Training System**: User-labeled training data (24 datasets, 2000+ samples) for improved accuracy

## Technology Stack

**Computer Vision** (Python 3.11)
- OpenCV: Image processing, edge detection, grid line detection, template matching
- NumPy: Matrix operations, RGB color distance calculations
- Pillow: Image manipulation and preprocessing
- mss: Screen capture

**Machine Learning**
- EasyOCR + PyTorch: Digit recognition for tile numbers
- Custom training data system: RGB color matching with confidence scoring
- Shape detection: Contour analysis for verification

**Constraint Solving**
- OR-Tools CP-SAT: Constraint satisfaction for large mine configurations
- Custom probability engine: Exhaustive enumeration for smaller regions
- Bayesian integration: Pattern learning from game outcomes

**GUI** (tkinter)
- Main control window: Capture, Analyze, Determine workflow
- Selection window: Interactive screen region selection
- Overlay window: Transparent probability visualization (Windows API)
- Annotation window: Manual grid adjustment and training data collection

**System Integration**
- pywin32: Windows API for click-through overlay
- Platform-specific utilities for cross-platform compatibility
- Subagent tracking for operation monitoring

## Classification Methods
1. **Training Data**: RGB color matching against user-labeled samples (primary)
2. **Template Matching**: TM_CCOEFF_NORMED correlation (95%+ accuracy)
3. **OCR**: EasyOCR for difficult digit recognition
4. **Shape Verification**: Contour analysis for cross-validation
5. **RGB Sanity Checks**: Channel-based discrimination to prevent misclassification

## Key Algorithms
- **Canny Edge Detection** + **Hough Line Transform**: Grid line detection
- **CLAHE**: Contrast enhancement for low-quality captures
- **Morphological Operations**: Grid line enhancement
- **Adaptive Clustering**: Dynamic threshold based on image dimensions
- **K-nearest neighbors**: Color matching in RGB space
