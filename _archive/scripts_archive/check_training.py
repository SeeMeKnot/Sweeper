import json
import glob

files = glob.glob('training_data/unified_training_*.json')
total_tiles = 0
labels_count = {}

for f in files:
    with open(f) as file:
        data = json.load(file)
        labels = data.get('tile_labels', {}).get('labels', {})
        for label, info in labels.items():
            labels_count[label] = labels_count.get(label, 0) + info.get('count', 0)
        total_tiles += data.get('tile_labels', {}).get('total_tiles', 0)

print(f'Total training files: {len(files)}')
print(f'Total labeled tiles across all sessions: {total_tiles}')
print('\nSamples per label (accumulated):')
for label in sorted(labels_count.keys()):
    print(f'  {label}: {labels_count[label]} samples')
