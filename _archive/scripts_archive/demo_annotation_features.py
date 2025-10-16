"""
Demo script showing the annotation system features without GUI interaction.

This script demonstrates the dataset management utilities.
"""

import numpy as np
from PIL import Image
from pathlib import Path
import logging
import json

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def demo_dataset_manager():
    """Demonstrate GridDatasetManager features."""
    from utils.grid_dataset import GridDatasetManager

    logger.info("=" * 60)
    logger.info("Grid Dataset Manager Demo")
    logger.info("=" * 60)

    # Initialize manager
    manager = GridDatasetManager()
    logger.info(f"Dataset directory: {manager.dataset_dir}")

    # Create a sample image
    logger.info("\nCreating sample image...")
    img = Image.new('RGB', (300, 300), color='white')
    import cv2
    img_array = np.array(img)

    # Draw a simple grid
    for i in range(0, 300, 30):
        cv2.line(img_array, (0, i), (300, i), (200, 200, 200), 1)
        cv2.line(img_array, (i, 0), (i, 300), (200, 200, 200), 1)

    img = Image.fromarray(img_array)
    logger.info(f"Sample image created: {img.width}x{img.height}")

    # Create sample grid lines
    h_lines = np.array([0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300])
    v_lines = np.array([0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300])
    logger.info(f"Grid lines: {len(h_lines)}H x {len(v_lines)}V")
    logger.info(f"Grid size: {len(h_lines)-1}x{len(v_lines)-1}")

    # Export dataset
    logger.info("\n--- Exporting Dataset ---")
    json_path = manager.export_dataset(
        image=img,
        h_lines=h_lines,
        v_lines=v_lines,
        screenshot_path=None,
        metadata={"demo": True, "version": "1.0"}
    )
    logger.info(f"Dataset exported to: {json_path}")

    # Load dataset
    logger.info("\n--- Loading Dataset ---")
    dataset = manager.load_dataset(json_path)
    logger.info("Dataset loaded successfully!")
    logger.info(f"  Grid type: {dataset['grid_type']}")
    logger.info(f"  Grid size: {dataset['grid_size']['rows']}x{dataset['grid_size']['cols']}")
    logger.info(f"  Tile size: {dataset['tile_size']['width']}x{dataset['tile_size']['height']}")
    logger.info(f"  Timestamp: {dataset['timestamp']}")

    # Validate dataset
    logger.info("\n--- Validating Dataset ---")
    is_valid, errors = manager.validate_dataset(json_path)
    if is_valid:
        logger.info("Dataset is VALID")
    else:
        logger.error("Dataset validation FAILED:")
        for error in errors:
            logger.error(f"  - {error}")

    # Get dataset summary
    logger.info("\n--- Dataset Summary ---")
    summary = manager.get_dataset_summary(json_path)
    for key, value in summary.items():
        logger.info(f"  {key}: {value}")

    # Save annotated image
    logger.info("\n--- Saving Annotated Image ---")
    annotated_path = manager.save_annotated_image(
        image=img,
        h_lines=h_lines,
        v_lines=v_lines,
        line_thickness=2,
        user_line_color=(0, 255, 0)
    )
    logger.info(f"Annotated image saved to: {annotated_path}")

    # List all datasets
    logger.info("\n--- Listing Datasets ---")
    datasets = manager.list_datasets()
    logger.info(f"Found {len(datasets)} dataset(s):")
    for i, dataset_path in enumerate(datasets[:5], 1):  # Show first 5
        summary = manager.get_dataset_summary(dataset_path)
        logger.info(f"  {i}. {summary['filename']}")
        logger.info(f"     Grid: {summary['grid_size']}, Tiles: {summary['tile_size']}")

    # Export to CSV
    if datasets:
        logger.info("\n--- Exporting to CSV ---")
        csv_path = manager.dataset_dir / "datasets_summary.csv"
        manager.export_to_csv(datasets, str(csv_path))
        logger.info(f"CSV exported to: {csv_path}")

    # Create training batch
    if len(datasets) >= 2:
        logger.info("\n--- Creating Training Batch ---")
        batch_path = manager.dataset_dir / "training_batch_demo.json"
        manager.create_training_batch(
            datasets[:min(5, len(datasets))],
            str(batch_path)
        )
        logger.info(f"Training batch created: {batch_path}")

        # Show batch contents
        with open(batch_path, 'r') as f:
            batch = json.load(f)
        logger.info(f"Batch contains {batch['dataset_count']} datasets")

    logger.info("\n" + "=" * 60)
    logger.info("Demo completed successfully!")
    logger.info("=" * 60)


def demo_line_operations():
    """Demonstrate line manipulation operations."""
    logger.info("\n" + "=" * 60)
    logger.info("Line Operations Demo")
    logger.info("=" * 60)

    # Initial lines
    h_lines = [10, 30, 50, 70, 90]
    v_lines = [15, 35, 55, 75, 95]

    logger.info("\nInitial Grid:")
    logger.info(f"  Horizontal lines: {h_lines}")
    logger.info(f"  Vertical lines: {v_lines}")
    logger.info(f"  Grid size: {len(h_lines)-1}x{len(v_lines)-1}")

    # Calculate tile size
    h_spacing = np.mean(np.diff(h_lines))
    v_spacing = np.mean(np.diff(v_lines))
    logger.info(f"  Tile size: {v_spacing:.1f}x{h_spacing:.1f} px")

    # Add line
    logger.info("\nAdding horizontal line at y=110...")
    h_lines.append(110)
    h_lines.sort()
    logger.info(f"  New grid size: {len(h_lines)-1}x{len(v_lines)-1}")

    # Remove line
    logger.info("\nRemoving first vertical line...")
    v_lines.pop(0)
    logger.info(f"  New grid size: {len(h_lines)-1}x{len(v_lines)-1}")

    # Move line
    logger.info("\nMoving horizontal line from 50 to 55...")
    idx = h_lines.index(50)
    h_lines[idx] = 55
    h_lines.sort()
    logger.info(f"  Updated horizontal lines: {h_lines}")

    # Validate spacing
    logger.info("\nValidating line spacing...")
    h_gaps = np.diff(h_lines)
    v_gaps = np.diff(v_lines)
    h_std = np.std(h_gaps)
    v_std = np.std(v_gaps)

    logger.info(f"  Horizontal gaps: {h_gaps.tolist()}")
    logger.info(f"  Horizontal std dev: {h_std:.2f}")
    logger.info(f"  Vertical gaps: {v_gaps.tolist()}")
    logger.info(f"  Vertical std dev: {v_std:.2f}")

    if h_std < 5 and v_std < 5:
        logger.info("  Spacing is REGULAR (std < 5px)")
    else:
        logger.info("  Spacing is IRREGULAR (std >= 5px)")


def demo_integration_workflow():
    """Demonstrate integration with main workflow."""
    logger.info("\n" + "=" * 60)
    logger.info("Integration Workflow Demo")
    logger.info("=" * 60)

    logger.info("\nSimulated Workflow:")
    logger.info("  1. User clicks 'Capture' button")
    logger.info("     -> Screenshot captured: 400x400 px")

    logger.info("\n  2. User clicks 'Manual Adjust' button")
    logger.info("     -> Auto-detection runs")
    logger.info("     -> Found: 9x9 grid (10H x 10V lines)")
    logger.info("     -> Annotation window opens")

    logger.info("\n  3. User adjusts grid manually")
    logger.info("     -> Moved 3 horizontal lines")
    logger.info("     -> Added 1 vertical line")
    logger.info("     -> Deleted 1 horizontal line")
    logger.info("     -> Changed thickness to 3px")

    logger.info("\n  4. User clicks 'Use This Grid'")
    logger.info("     -> Manual grid applied")
    logger.info("     -> Grid info updated: 8x10")
    logger.info("     -> Tile size: 40x44 px")
    logger.info("     -> Line thickness: 3px")

    logger.info("\n  5. User clicks 'Analyze' button")
    logger.info("     -> Grid enhancement with 3px lines")
    logger.info("     -> Tile classification proceeds")
    logger.info("     -> Board state updated")

    logger.info("\n  6. User clicks 'Determine' button")
    logger.info("     -> Probability solver runs")
    logger.info("     -> Overlay displays heatmap")

    logger.info("\nAlternate path: Export as Dataset")
    logger.info("  3a. User clicks 'Export as Dataset'")
    logger.info("      -> Dataset saved with metadata")
    logger.info("      -> JSON: grid_annotation_20251013_223000.json")
    logger.info("      -> Image: grid_annotation_20251013_223000.png")

    logger.info("\nAlternate path: Save Annotated Image")
    logger.info("  3b. User clicks 'Save Annotated Image'")
    logger.info("      -> Image with visible grid lines saved")
    logger.info("      -> File: annotated_grid_20251013_223000.png")


def main():
    """Run all demos."""
    try:
        # Demo 1: Dataset Manager
        demo_dataset_manager()

        # Demo 2: Line Operations
        demo_line_operations()

        # Demo 3: Integration Workflow
        demo_integration_workflow()

        logger.info("\n" + "=" * 60)
        logger.info("All Demos Completed Successfully!")
        logger.info("=" * 60)

        # Show next steps
        logger.info("\nNext Steps:")
        logger.info("  1. Run 'python main.py' to test full integration")
        logger.info("  2. Click 'Capture' to capture a Minesweeper board")
        logger.info("  3. Click 'Manual Adjust' to open annotation window")
        logger.info("  4. Try the drawing tools (H, V, S keys)")
        logger.info("  5. Export datasets for training data")
        logger.info("\nSee ANNOTATION_GUIDE.md for detailed documentation.")

    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)


if __name__ == "__main__":
    main()
