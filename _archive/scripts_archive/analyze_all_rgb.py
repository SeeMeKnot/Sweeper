"""
Analyze RGB values for ALL tile types in training data.
Compare with current classifier thresholds.
"""

import sys
import json
import numpy as np
from pathlib import Path

def analyze_label(tile_labels: dict, label: str) -> dict:
    """Extract RGB statistics for a label."""
    if label not in tile_labels:
        return None

    label_data = tile_labels[label]
    rgb_features = label_data.get('rgb_features', {})
    samples = rgb_features.get('samples', [])

    if not samples:
        return None

    samples_array = np.array(samples)

    return {
        'count': label_data.get('count', len(samples)),
        'mean': samples_array.mean(axis=0),
        'std': samples_array.std(axis=0),
        'min': samples_array.min(axis=0),
        'max': samples_array.max(axis=0),
        'median': np.median(samples_array, axis=0),
        'samples': samples
    }


def check_overlap(stats1: dict, stats2: dict, label1: str, label2: str) -> dict:
    """Check if two labels have RGB overlap."""
    if stats1 is None or stats2 is None:
        return None

    overlaps = []
    for i, channel in enumerate(['R', 'G', 'B']):
        min1, max1 = stats1['min'][i], stats1['max'][i]
        min2, max2 = stats2['min'][i], stats2['max'][i]

        overlap_min = max(min1, min2)
        overlap_max = min(max1, max2)

        if overlap_min <= overlap_max:
            overlap_range = overlap_max - overlap_min
            range1 = max1 - min1 if max1 > min1 else 1
            range2 = max2 - min2 if max2 > min2 else 1

            overlap_pct = (overlap_range / min(range1, range2) * 100)
            overlaps.append({
                'channel': channel,
                'overlaps': True,
                'overlap_pct': overlap_pct,
                'range1': [min1, max1],
                'range2': [min2, max2],
                'overlap_range': [overlap_min, overlap_max]
            })
        else:
            separation = overlap_min - overlap_max
            overlaps.append({
                'channel': channel,
                'overlaps': False,
                'separation': separation,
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
    print("="*80)
    print("COMPREHENSIVE RGB ANALYSIS: ALL TILE TYPES")
    print("="*80)
    print()

    # Find all training JSON files
    training_dir = Path(__file__).parent / "training_data"
    json_files = sorted(training_dir.glob("*.json"))

    if not json_files:
        print("No training data found!")
        return 1

    print(f"Found {len(json_files)} training files\n")

    # Aggregate all labels
    all_labels = {}

    for json_file in json_files:
        print(f"Loading {json_file.name}...")
        with open(json_file, 'r') as f:
            data = json.load(f)

        tile_labels = data.get('tile_labels', {}).get('labels', {})

        for label, label_data in tile_labels.items():
            if label not in all_labels:
                all_labels[label] = []

            samples = label_data.get('rgb_features', {}).get('samples', [])
            all_labels[label].extend(samples)

    print()
    print(f"Labels found: {', '.join(sorted(all_labels.keys()))}\n")

    # Calculate statistics for each label
    label_stats = {}
    for label in sorted(all_labels.keys()):
        samples = np.array(all_labels[label])
        if len(samples) > 0:
            label_stats[label] = {
                'count': len(samples),
                'mean': samples.mean(axis=0),
                'std': samples.std(axis=0),
                'min': samples.min(axis=0),
                'max': samples.max(axis=0),
                'median': np.median(samples, axis=0)
            }

    # Display statistics
    print("="*80)
    print("RGB STATISTICS BY TILE TYPE")
    print("="*80)
    print()

    # Order: numbers first, then special tiles
    display_order = ['0', '1', '2', '3', '4', '5', '6', '7', '8', 'covered', 'flag', 'mine', 'exploded']

    for label in display_order:
        if label not in label_stats:
            continue

        stats = label_stats[label]
        print(f"Label: {label}")
        print(f"  Samples:  {stats['count']}")
        print(f"  Mean RGB: ({stats['mean'][0]:.1f}, {stats['mean'][1]:.1f}, {stats['mean'][2]:.1f})")
        print(f"  Std Dev:  ({stats['std'][0]:.1f}, {stats['std'][1]:.1f}, {stats['std'][2]:.1f})")
        print(f"  Min RGB:  ({stats['min'][0]:.0f}, {stats['min'][1]:.0f}, {stats['min'][2]:.0f})")
        print(f"  Max RGB:  ({stats['max'][0]:.0f}, {stats['max'][1]:.0f}, {stats['max'][2]:.0f})")
        print(f"  Median:   ({stats['median'][0]:.0f}, {stats['median'][1]:.0f}, {stats['median'][2]:.0f})")
        print()

    # Current classifier thresholds (from code)
    print("="*80)
    print("CURRENT CLASSIFIER THRESHOLDS vs ACTUAL DATA")
    print("="*80)
    print()

    classifier_refs = {
        '1': np.array([81, 108, 107]),  # Blue
        '2': np.array([74, 101, 94]),   # Green
        '3': np.array([91, 91, 100]),   # Red/Purple (now unused, handled by green channel)
        '4': np.array([72, 80, 88]),    # Dark Blue
        '5': np.array([90, 60, 70]),    # Dark Red
        '6': np.array([70, 110, 110]),  # Cyan
        '8': np.array([65, 73, 81])     # Gray
    }

    for label in ['1', '2', '3', '4', '5', '6', '8']:
        if label not in label_stats:
            print(f"Number {label}: NO DATA")
            continue

        actual_mean = label_stats[label]['mean']
        ref_mean = classifier_refs.get(label, np.array([0, 0, 0]))
        distance = np.linalg.norm(actual_mean - ref_mean)

        print(f"Number {label}:")
        print(f"  Current reference: ({ref_mean[0]:.0f}, {ref_mean[1]:.0f}, {ref_mean[2]:.0f})")
        print(f"  Actual mean:       ({actual_mean[0]:.1f}, {actual_mean[1]:.1f}, {actual_mean[2]:.1f})")
        print(f"  Distance:          {distance:.2f}")

        if distance > 30:
            print(f"  WARNING: Large deviation! Consider updating reference.")
        elif distance > 15:
            print(f"  CAUTION: Moderate deviation. May need adjustment.")
        else:
            print(f"  OK: Close match.")
        print()

    # Check for problematic overlaps
    print("="*80)
    print("OVERLAP ANALYSIS: POTENTIAL CONFUSION PAIRS")
    print("="*80)
    print()

    # Check numbers against each other
    numbers = ['1', '2', '3', '4', '5', '6', '8']
    checked_pairs = set()

    for i, label1 in enumerate(numbers):
        if label1 not in label_stats:
            continue
        for label2 in numbers[i+1:]:
            if label2 not in label_stats:
                continue

            pair = tuple(sorted([label1, label2]))
            if pair in checked_pairs:
                continue
            checked_pairs.add(pair)

            distance = calculate_distance(label_stats[label1], label_stats[label2])

            if distance < 30:
                print(f"{label1} vs {label2}: Distance = {distance:.2f} - HIGH RISK")
                overlaps = check_overlap(label_stats[label1], label_stats[label2], label1, label2)
                for overlap in overlaps:
                    if overlap['overlaps']:
                        print(f"  {overlap['channel']}: {overlap['overlap_pct']:.0f}% overlap")
                print()

    # Recommendations
    print("="*80)
    print("RECOMMENDATIONS")
    print("="*80)
    print()

    print("Based on RGB analysis:")
    print()

    # Check each number
    for label in ['1', '2', '3', '4', '5', '6', '8']:
        if label not in label_stats:
            continue

        actual_mean = label_stats[label]['mean']
        ref_mean = classifier_refs.get(label, np.array([0, 0, 0]))
        distance = np.linalg.norm(actual_mean - ref_mean)

        if distance > 15:
            print(f"Number {label}:")
            print(f"  Current: ({ref_mean[0]:.0f}, {ref_mean[1]:.0f}, {ref_mean[2]:.0f})")
            print(f"  Suggest: ({actual_mean[0]:.0f}, {actual_mean[1]:.0f}, {actual_mean[2]:.0f})")

            # Find best discriminating channel
            std = label_stats[label]['std']
            min_val = label_stats[label]['min']
            max_val = label_stats[label]['max']

            # Check if any channel has tight range (good discriminator)
            for i, ch in enumerate(['R', 'G', 'B']):
                range_size = max_val[i] - min_val[i]
                if range_size < 10 and std[i] < 5:
                    print(f"  NOTE: {ch} channel very consistent "
                          f"[{min_val[i]:.0f}-{max_val[i]:.0f}] - "
                          f"good discriminator!")
            print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
