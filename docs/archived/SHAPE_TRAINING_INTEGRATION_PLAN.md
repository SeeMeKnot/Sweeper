# Shape Detection Integration into Training Model - Implementation Plan

## Overview

Integrate shape-based features into the training data model so that classification uses BOTH RGB color AND shape characteristics for maximum accuracy.

## Current Status

### What We Have Now:
1. **RGB Training Model** (v2.0)
   - Stores mean RGB values for each label
   - Matches tiles by Euclidean distance in RGB space
   - Problem: Flags and 3s have similar RGB (~26 distance apart)

2. **Shape Detection** (Separate)
   - Analyzes geometric features (aspect ratio, holes, solidity, etc.)
   - Works independently as verification layer
   - Not stored in training data

### The Problem:
Shape verification runs AFTER RGB classification, which means:
- RGB still makes the initial (wrong) decision
- Shape only "warns" about disagreements
- Shape features are not learned from training samples

## Proposed Solution: Training Data v3.0 Schema

### Enhanced Schema Structure:

```json
{
  "schema_version": "3.0",
  "tile_labels": {
    "labels": {
      "3": {
        "count": 23,
        "rgb_features": {
          "mean_rgb": [147, 101, 115],
          "std_rgb": [10.6, 3.6, 4.4],
          "samples": [[147, 100, 114], ...]
        },
        "shape_features": {
          "mean_aspect_ratio": 0.65,
          "std_aspect_ratio": 0.08,
          "mean_solidity": 0.55,
          "std_solidity": 0.05,
          "mean_circularity": 0.25,
          "mean_holes": 0,
          "samples": [
            {
              "rgb": [147, 100, 114],
              "aspect_ratio": 0.68,
              "solidity": 0.58,
              "circularity": 0.27,
              "num_holes": 0,
              "extent": 0.75
            },
            ...
          ]
        }
      },
      "flag": {
        "count": 39,
        "rgb_features": { ... },
        "shape_features": {
          "mean_aspect_ratio": 0.9,
          "mean_num_vertices": 4,
          "mean_solidity": 0.7,
          "mean_circularity": 0.15,
          "mean_holes": 0,
          "is_triangular": true  // Special flag indicator
        }
      }
    }
  }
}
```

### Key Changes:

1. **Split Features**: RGB and Shape stored separately but together
2. **Shape Statistics**: Mean/std for shape features like RGB
3. **Combined Samples**: Each sample includes BOTH RGB and shape
4. **Label-Specific Profiles**: Each label learns its shape signature

## Implementation Steps

### Phase 1: Update Annotation Window ✓ (Already working on this)
**File**: `gui/annotation_window.py`

Modify `_extract_tile_color()` to also extract shape:
```python
def _extract_tile_features(self, row: int, col: int, label: str):
    """Extract BOTH RGB and shape features from tile."""
    # Get tile image
    tile_img = self._get_tile_image(row, col)

    # Extract RGB (existing code)
    rgb = self._extract_rgb(tile_img)

    # Extract shape features (NEW)
    from vision.tile_classifier import TileClassifier
    classifier = TileClassifier()
    shape_result = classifier.detect_number_by_shape(tile_img)

    # Store combined features
    if label not in self.feature_data:
        self.feature_data[label] = []

    self.feature_data[label].append({
        'rgb': rgb,
        'shape': shape_result['features']
    })
```

### Phase 2: Create v3.0 Writer
**File**: `utils/training_data_v3_writer.py` (NEW)

```python
class TrainingDataV3Writer(TrainingDataV2Writer):
    """Enhanced writer that includes shape features."""

    def create_training_data(self, grid_config, tile_features, ...):
        """
        Create v3.0 training data with RGB + shape.

        Args:
            tile_features: Dict[label, List[{rgb, shape}]]
        """
        data = super().create_training_data(...)  # Start with v2.0

        # Add shape features for each label
        for label, samples in tile_features.items():
            rgb_list = [s['rgb'] for s in samples]
            shape_list = [s['shape'] for s in samples]

            data['tile_labels']['labels'][label]['shape_features'] = {
                'mean_aspect_ratio': np.mean([s['aspect_ratio'] for s in shape_list]),
                'std_aspect_ratio': np.std([s['aspect_ratio'] for s in shape_list]),
                'mean_solidity': np.mean([s['solidity'] for s in shape_list]),
                # ... other shape stats
                'samples': samples[:20]  # Combined RGB+shape samples
            }

        data['schema_version'] = "3.0"
        return data
```

### Phase 3: Update Training Data Loader
**File**: `utils/training_data_loader.py`

Add shape feature loading:
```python
class TrainingDataLoader:
    def _load_aggregated_data(self):
        # ... existing RGB loading ...

        # NEW: Load shape features if v3.0
        if self.aggregated_data.get('schema_version') == '3.0':
            for label, data in self.aggregated_data['tile_labels']['labels'].items():
                if 'shape_features' in data:
                    self.shape_profiles[label] = data['shape_features']
```

### Phase 4: Update Classifier to Use Combined Features
**File**: `vision/tile_classifier.py`

Modify `_classify_by_training_data()`:
```python
def _classify_by_training_data(self, tile_image):
    # Extract features from tile
    tile_rgb = self._extract_rgb(tile_image)
    tile_shape = self.detect_number_by_shape(tile_image)

    best_label = None
    best_score = 0

    for label, profile in self.training_profiles.items():
        # RGB distance (40% weight)
        rgb_distance = np.linalg.norm(tile_rgb - profile['mean_rgb'])
        rgb_score = 1 / (1 + rgb_distance / 50)  # Normalize

        # Shape distance (60% weight) - NEW!
        if 'shape_features' in profile:
            shape_score = self._calculate_shape_similarity(
                tile_shape['features'],
                profile['shape_features']
            )
        else:
            shape_score = 0.5  # Neutral if no shape data

        # Combined score
        combined_score = 0.4 * rgb_score + 0.6 * shape_score

        if combined_score > best_score:
            best_score = combined_score
            best_label = label

    return TileInfo(label=best_label, confidence=best_score, method="trained+shape")
```

### Phase 5: Backward Compatibility
Ensure v3.0 can read v2.0 data:
```python
# If shape features missing, fall back to RGB only
if 'shape_features' not in profile:
    # Use RGB-only classification (v2.0 behavior)
    combined_score = rgb_score
```

## Benefits of This Approach

1. **Integrated Learning**: Shape characteristics are learned from training data
2. **Weighted Scoring**: Can tune RGB vs shape weights (currently 40/60)
3. **No Separate Verification**: Shape is part of primary classification
4. **Backward Compatible**: v3.0 reader can load v2.0 data
5. **Solves Flag/3 Problem**: Flags have triangular shape (high score), 3s have curved shape (low score on flag profile)

## Example: How It Solves Flag vs 3

### Training Phase:
- User labels 20 flags → System learns: RGB ~(121, 102, 107) + triangular shape (aspect=0.9, vertices=4, solidity=0.7)
- User labels 20 number 3s → System learns: RGB ~(147, 101, 115) + curved shape (aspect=0.65, solidity=0.55, holes=0)

### Classification Phase:
Tile appears with RGB (130, 100, 110) - ambiguous!

**v2.0 (RGB only)**:
- Distance to flag: √((130-121)² + (100-102)² + (110-107)²) = ~9.7
- Distance to 3: √((130-147)² + (100-101)² + (110-115)²) = ~17.7
- **Result**: Classified as FLAG (wrong if it's actually a 3!)

**v3.0 (RGB + Shape)**:
- RGB score for flag: 1/(1+9.7/50) = 0.84
- RGB score for 3: 1/(1+17.7/50) = 0.74
- Shape detected: aspect=0.63, solidity=0.57, holes=0 (curved, not triangular)
- Shape score for flag: 0.2 (doesn't match triangular profile)
- Shape score for 3: 0.9 (matches curved profile!)
- **Combined for flag**: 0.4×0.84 + 0.6×0.2 = 0.456
- **Combined for 3**: 0.4×0.74 + 0.6×0.9 = 0.836
- **Result**: Classified as 3! ✓

## Migration Path

1. **Keep v2.0 working** - No breaking changes
2. **Add v3.0 alongside** - New files, new schema version
3. **User retrains** - Next training session creates v3.0 data
4. **Gradual adoption** - v3.0 coexists with v2.0 files
5. **Eventually deprecate v2.0** - After sufficient v3.0 data collected

## Status

- ✓ Shape detection method exists
- ✓ Shape verification implemented
- ⏳ Annotation window enhancement (in progress)
- ⏳ v3.0 writer (planned)
- ⏳ Loader update (planned)
- ⏳ Classifier integration (planned)

## Next Steps

1. Complete annotation window shape extraction
2. Create training_data_v3_writer.py
3. Test with small dataset
4. Update loader to read v3.0
5. Integrate into classifier
6. User retrains model with v3.0

---

This approach fully integrates shape into the training model, making it a first-class feature alongside RGB!
