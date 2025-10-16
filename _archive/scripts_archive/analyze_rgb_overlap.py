"""
Analyze RGB overlap between 3s and flags in training data.
"""

import sys
import json
import numpy as np
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).parent))


def load_training_samples(json_path: str) -> dict:
    """Load training samples from JSON file."""
    with open(json_path, 'r') as f:
        return json.load(f)


def extract_rgb_stats(samples: List[dict], label: str) -> dict:
    """Extract RGB statistics for a specific label."""
    rgb_values = []

    for sample in samples:
        if sample['label'] == label:
            # Get RGB values from the sample
            if 'rgb' in sample:
                rgb_values.append(sample['rgb'])
            elif 'dominant_color' in sample:
                rgb_values.append(sample['dominant_color'])

    if not rgb_values:
        return None

    rgb_array = np.array(rgb_values)

    return {
        'count': len(rgb_values),
        'mean': rgb_array.mean(axis=0),
        'std': rgb_array.std(axis=0),
        'min': rgb_array.min(axis=0),
        'max': rgb_array.max(axis=0),
        'samples': rgb_values
    }


def calculate_overlap(stats1: dict, stats2: dict) -> dict:
    """Calculate RGB overlap between two label distributions."""
    if stats1 is None or stats2 is None:
        return None

    # Calculate range overlap for each channel
    overlaps = []
    for i, channel in enumerate(['R', 'G', 'B']):
        min1, max1 = stats1['min'][i], stats1['max'][i]
        min2, max2 = stats2['min'][i], stats2['max'][i]

        # Calculate overlap
        overlap_min = max(min1, min2)
        overlap_max = min(max1, max2)

        if overlap_min <= overlap_max:
            overlap_range = overlap_max - overlap_min
            range1 = max1 - min1
            range2 = max2 - min2

            overlap_pct1 = (overlap_range / range1 * 100) if range1 > 0 else 0
            overlap_pct2 = (overlap_range / range2 * 100) if range2 > 0 else 0

            overlaps.append({
                'channel': channel,
                'overlap_range': [overlap_min, overlap_max],
                'overlap_pct_label1': overlap_pct1,
                'overlap_pct_label2': overlap_pct2,
                'range1': [min1, max1],
                'range2': [min2, max2]
            })
        else:
            overlaps.append({
                'channel': channel,
                'overlap_range': None,
                'overlap_pct_label1': 0,
                'overlap_pct_label2': 0,
                'range1': [min1, max1],
                'range2': [min2, max2]
            })

    return overlaps


def calculate_distance(stats1: dict, stats2: dict) -> float:
    """Calculate Euclidean distance between mean RGB values."""
    if stats1 is None or stats2 is None:
        return None

    mean1 = np.array(stats1['mean'])
    mean2 = np.array(stats2['mean'])

    return np.linalg.norm(mean1 - mean2)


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

    print(f"Found {len(json_files)} training files")
    print()

    # Aggregate stats across all files
    all_3s = []
    all_flags = []

    for json_file in json_files:
        print(f"Loading {json_file.name}...")
        data = load_training_samples(str(json_file))
        samples = data.get('samples', [])

        for sample in samples:
            label = sample.get('label', '')
            if label == '3':
                if 'rgb' in sample:
                    all_3s.append(sample['rgb'])
                elif 'dominant_color' in sample:
                    all_3s.append(sample['dominant_color'])
            elif label == 'flag':
                if 'rgb' in sample:
                    all_flags.append(sample['rgb'])
                elif 'dominant_color' in sample:
                    all_flags.append(sample['dominant_color'])

    print()
    print(f"Total 3s found: {len(all_3s)}")
    print(f"Total flags found: {len(all_flags)}")
    print()

    if not all_3s or not all_flags:
        print("ERROR: Not enough samples to analyze")
        return 1

    # Convert to numpy arrays
    threes_rgb = np.array(all_3s)
    flags_rgb = np.array(all_flags)

    # Calculate statistics
    stats_3 = {
        'count': len(all_3s),
        'mean': threes_rgb.mean(axis=0),
        'std': threes_rgb.std(axis=0),
        'min': threes_rgb.min(axis=0),
        'max': threes_rgb.max(axis=0),
        'samples': all_3s
    }

    stats_flag = {
        'count': len(all_flags),
        'mean': flags_rgb.mean(axis=0),
        'std': flags_rgb.std(axis=0),
        'min': flags_rgb.min(axis=0),
        'max': flags_rgb.max(axis=0),
        'samples': all_flags
    }

    # Display statistics
    print("="*70)
    print("RGB STATISTICS")
    print("="*70)
    print()

    print("3s (Red Number):")
    print(f"  Samples: {stats_3['count']}")
    print(f"  Mean RGB: ({stats_3['mean'][0]:.1f}, {stats_3['mean'][1]:.1f}, {stats_3['mean'][2]:.1f})")
    print(f"  Std Dev:  ({stats_3['std'][0]:.1f}, {stats_3['std'][1]:.1f}, {stats_3['std'][2]:.1f})")
    print(f"  Min RGB:  ({stats_3['min'][0]:.0f}, {stats_3['min'][1]:.0f}, {stats_3['min'][2]:.0f})")
    print(f"  Max RGB:  ({stats_3['max'][0]:.0f}, {stats_3['max'][1]:.0f}, {stats_3['max'][2]:.0f})")
    print()

    print("Flags (Red Emoji):")
    print(f"  Samples: {stats_flag['count']}")
    print(f"  Mean RGB: ({stats_flag['mean'][0]:.1f}, {stats_flag['mean'][1]:.1f}, {stats_flag['mean'][2]:.1f})")
    print(f"  Std Dev:  ({stats_flag['std'][0]:.1f}, {stats_flag['std'][1]:.1f}, {stats_flag['std'][2]:.1f})")
    print(f"  Min RGB:  ({stats_flag['min'][0]:.0f}, {stats_flag['min'][1]:.0f}, {stats_flag['min'][2]:.0f})")
    print(f"  Max RGB:  ({stats_flag['max'][0]:.0f}, {stats_flag['max'][1]:.0f}, {stats_flag['max'][2]:.0f})")
    print()

    # Calculate distance between means
    distance = calculate_distance(stats_3, stats_flag)
    print(f"Euclidean distance between means: {distance:.2f}")
    print()

    # Calculate overlap
    overlaps = calculate_overlap(stats_3, stats_flag)

    print("="*70)
    print("CHANNEL-BY-CHANNEL OVERLAP ANALYSIS")
    print("="*70)
    print()

    for overlap in overlaps:
        channel = overlap['channel']
        print(f"{channel} Channel:")
        print(f"  3s range:    [{overlap['range1'][0]:.0f}, {overlap['range1'][1]:.0f}]")
        print(f"  Flags range: [{overlap['range2'][0]:.0f}, {overlap['range2'][1]:.0f}]")

        if overlap['overlap_range']:
            print(f"  Overlap:     [{overlap['overlap_range'][0]:.0f}, {overlap['overlap_range'][1]:.0f}]")
            print(f"  3s overlap:  {overlap['overlap_pct_label1']:.1f}% of 3s range")
            print(f"  Flags overlap: {overlap['overlap_pct_label2']:.1f}% of flags range")
        else:
            print(f"  Overlap:     NONE - Ranges do not overlap!")
        print()

    # Overall assessment
    print("="*70)
    print("ASSESSMENT")
    print("="*70)
    print()

    avg_overlap_3 = np.mean([o['overlap_pct_label1'] for o in overlaps])
    avg_overlap_flag = np.mean([o['overlap_pct_label2'] for o in overlaps])

    print(f"Average overlap: {(avg_overlap_3 + avg_overlap_flag) / 2:.1f}%")
    print()

    if distance < 30:
        print("WARNING: Very close RGB values - high confusion risk!")
        status = "HIGH RISK"
    elif distance < 60:
        print("CAUTION: Moderate RGB separation - some confusion possible")
        status = "MODERATE RISK"
    else:
        print("GOOD: Strong RGB separation - low confusion risk")
        status = "LOW RISK"

    print()
    print(f"Classification difficulty: {status}")
    print()

    if avg_overlap_3 > 50 or avg_overlap_flag > 50:
        print("RECOMMENDATION: Consider template matching for better accuracy")
    else:
        print("RECOMMENDATION: RGB-based classification should work well")

    return 0


if __name__ == "__main__":
    sys.exit(main())
