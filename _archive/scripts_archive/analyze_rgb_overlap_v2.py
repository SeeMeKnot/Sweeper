"""
Analyze RGB overlap between 3s and flags in training data (v3 schema).
"""

import sys
import json
import numpy as np
from pathlib import Path

def main():
    print("="*70)
    print("RGB OVERLAP ANALYSIS: 3s vs Flags")
    print("="*70)
    print()

    # Find all training JSON files
    training_dir = Path(__file__).parent / "training_data"
    json_files = sorted(training_dir.glob("*.json"))

    if not json_files:
        print("No training data found!")
        return 1

    print(f"Found {len(json_files)} training files\n")

    # Aggregate RGB samples across all files
    threes_rgb = []
    flags_rgb = []

    for json_file in json_files:
        print(f"Loading {json_file.name}...")
        with open(json_file, 'r') as f:
            data = json.load(f)

        tile_labels = data.get('tile_labels', {}).get('labels', {})

        # Extract 3s
        if '3' in tile_labels:
            samples_3 = tile_labels['3'].get('rgb_features', {}).get('samples', [])
            threes_rgb.extend(samples_3)

        # Extract flags
        if 'flag' in tile_labels:
            samples_flag = tile_labels['flag'].get('rgb_features', {}).get('samples', [])
            flags_rgb.extend(samples_flag)

    print()
    print(f"Total 3s found: {len(threes_rgb)}")
    print(f"Total flags found: {len(flags_rgb)}")
    print()

    if not threes_rgb or not flags_rgb:
        print("ERROR: Not enough samples to analyze")
        return 1

    # Convert to numpy arrays
    threes_rgb = np.array(threes_rgb)
    flags_rgb = np.array(flags_rgb)

    # Calculate statistics
    print("="*70)
    print("RGB STATISTICS")
    print("="*70)
    print()

    print("3s (Red Number):")
    print(f"  Samples: {len(threes_rgb)}")
    print(f"  Mean RGB: ({threes_rgb.mean(axis=0)[0]:.1f}, {threes_rgb.mean(axis=0)[1]:.1f}, {threes_rgb.mean(axis=0)[2]:.1f})")
    print(f"  Std Dev:  ({threes_rgb.std(axis=0)[0]:.1f}, {threes_rgb.std(axis=0)[1]:.1f}, {threes_rgb.std(axis=0)[2]:.1f})")
    print(f"  Min RGB:  ({threes_rgb.min(axis=0)[0]:.0f}, {threes_rgb.min(axis=0)[1]:.0f}, {threes_rgb.min(axis=0)[2]:.0f})")
    print(f"  Max RGB:  ({threes_rgb.max(axis=0)[0]:.0f}, {threes_rgb.max(axis=0)[1]:.0f}, {threes_rgb.max(axis=0)[2]:.0f})")
    print()

    print("Flags (Red Emoji):")
    print(f"  Samples: {len(flags_rgb)}")
    print(f"  Mean RGB: ({flags_rgb.mean(axis=0)[0]:.1f}, {flags_rgb.mean(axis=0)[1]:.1f}, {flags_rgb.mean(axis=0)[2]:.1f})")
    print(f"  Std Dev:  ({flags_rgb.std(axis=0)[0]:.1f}, {flags_rgb.std(axis=0)[1]:.1f}, {flags_rgb.std(axis=0)[2]:.1f})")
    print(f"  Min RGB:  ({flags_rgb.min(axis=0)[0]:.0f}, {flags_rgb.min(axis=0)[1]:.0f}, {flags_rgb.min(axis=0)[2]:.0f})")
    print(f"  Max RGB:  ({flags_rgb.max(axis=0)[0]:.0f}, {flags_rgb.max(axis=0)[1]:.0f}, {flags_rgb.max(axis=0)[2]:.0f})")
    print()

    # Calculate Euclidean distance between means
    mean_3 = threes_rgb.mean(axis=0)
    mean_flag = flags_rgb.mean(axis=0)
    distance = np.linalg.norm(mean_3 - mean_flag)
    print(f"Euclidean distance between means: {distance:.2f}")
    print()

    # Calculate overlap per channel
    print("="*70)
    print("CHANNEL-BY-CHANNEL ANALYSIS")
    print("="*70)
    print()

    channels = ['R', 'G', 'B']
    for i, channel in enumerate(channels):
        min_3 = threes_rgb.min(axis=0)[i]
        max_3 = threes_rgb.max(axis=0)[i]
        min_flag = flags_rgb.min(axis=0)[i]
        max_flag = flags_rgb.max(axis=0)[i]

        print(f"{channel} Channel:")
        print(f"  3s range:    [{min_3:.0f}, {max_3:.0f}]")
        print(f"  Flags range: [{min_flag:.0f}, {max_flag:.0f}]")

        # Check for overlap
        overlap_min = max(min_3, min_flag)
        overlap_max = min(max_3, max_flag)

        if overlap_min <= overlap_max:
            overlap_range = overlap_max - overlap_min
            range_3 = max_3 - min_3
            range_flag = max_flag - min_flag

            overlap_pct_3 = (overlap_range / range_3 * 100) if range_3 > 0 else 0
            overlap_pct_flag = (overlap_range / range_flag * 100) if range_flag > 0 else 0

            print(f"  Overlap:     [{overlap_min:.0f}, {overlap_max:.0f}]")
            print(f"  3s overlap:  {overlap_pct_3:.1f}% of 3s range")
            print(f"  Flags overlap: {overlap_pct_flag:.1f}% of flags range")
        else:
            print(f"  Overlap:     NONE - Ranges do not overlap!")
            print(f"  Separation:  {overlap_min - overlap_max:.0f} units")
        print()

    # Overall assessment
    print("="*70)
    print("ASSESSMENT")
    print("="*70)
    print()

    if distance < 30:
        print("STATUS: Very close RGB values - HIGH CONFUSION RISK")
        risk = "HIGH"
    elif distance < 60:
        print("STATUS: Moderate RGB separation - MODERATE CONFUSION RISK")
        risk = "MODERATE"
    else:
        print("STATUS: Strong RGB separation - LOW CONFUSION RISK")
        risk = "LOW"

    print()
    print(f"Classification difficulty: {risk} RISK")
    print()

    # Recommendations
    print("RECOMMENDATIONS:")
    if risk == "HIGH":
        print("  - STRONGLY recommend template matching or shape-based classification")
        print("  - RGB-based classification will have significant errors")
        print("  - Consider combining RGB + shape features")
    elif risk == "MODERATE":
        print("  - Consider template matching for improved accuracy")
        print("  - RGB-based classification may work with careful tuning")
        print("  - Monitor classification confidence scores")
    else:
        print("  - RGB-based classification should work well")
        print("  - Template matching optional for extra accuracy")

    return 0


if __name__ == "__main__":
    sys.exit(main())
