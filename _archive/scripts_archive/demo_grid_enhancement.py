"""
Visual demonstration of grid enhancement.

Creates a clear before/after comparison showing the grid enhancement in action.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from vision.board_detector import BoardDetector
from vision.grid_preprocessor import GridPreprocessor


def create_demo():
    """Create visual demonstration of grid enhancement."""
    print("=" * 80)
    print("GRID ENHANCEMENT DEMONSTRATION")
    print("=" * 80)

    # Find screenshot
    screenshot_path = Path(__file__).parent.parent / "screenshots" / "board_capture_20251013_213745.png"

    if not screenshot_path.exists():
        screenshot_dir = screenshot_path.parent
        available = list(screenshot_dir.glob("board_capture_*.png"))
        if available:
            screenshot_path = available[-1]
        else:
            print("ERROR: No screenshots found")
            return

    print(f"\nLoading: {screenshot_path.name}")

    # Load and process
    original = Image.open(screenshot_path)
    detector = BoardDetector()
    preprocessor = GridPreprocessor(line_thickness=10, line_color=(0, 0, 0))

    # Detect grid
    print("\nDetecting grid...")
    grid_info = detector.detect_grid(original)

    if not grid_info:
        print("ERROR: Grid detection failed")
        return

    print(f"Grid: {grid_info.rows}x{grid_info.cols}")
    print(f"Spacing: {grid_info.consensus_spacing_h:.1f}x{grid_info.consensus_spacing_v:.1f}px")

    # Enhance
    print("\nEnhancing grid...")
    enhanced, info = preprocessor.enhance_grid(
        original,
        grid_info.h_lines,
        grid_info.v_lines,
        grid_info.consensus_spacing_h,
        grid_info.consensus_spacing_v
    )

    print(f"Lines drawn: {info.horizontal_lines_drawn}H + {info.vertical_lines_drawn}V")
    print(f"Time: {info.enhancement_time_ms:.1f}ms")

    # Create demonstration image
    print("\nCreating demonstration...")
    demo = create_demo_image(original, enhanced, grid_info, info)

    # Save
    output_path = Path(__file__).parent / "debug_output" / "DEMO_grid_enhancement.png"
    output_path.parent.mkdir(exist_ok=True)
    demo.save(output_path)

    print(f"\n{'=' * 80}")
    print(f"DEMO IMAGE SAVED")
    print(f"{'=' * 80}")
    print(f"Location: {output_path}")
    print(f"Size: {demo.size}")
    print("\nThe demonstration image shows:")
    print("  - LEFT: Original screenshot with thin grid lines")
    print("  - RIGHT: Enhanced screenshot with 10px thick grid lines")
    print("  - Annotations showing key metrics and improvements")


def create_demo_image(original, enhanced, grid_info, info):
    """Create annotated demonstration image."""
    # Convert to numpy arrays
    orig_array = np.array(original)
    enh_array = np.array(enhanced)

    # Create larger canvas with space for titles and annotations
    img_h, img_w = orig_array.shape[:2]
    canvas_w = img_w * 2 + 60  # 30px padding on each side
    canvas_h = img_h + 120  # 60px top, 60px bottom for text

    # Create white canvas
    canvas = np.ones((canvas_h, canvas_w, 3), dtype=np.uint8) * 255

    # Place images
    y_offset = 60
    x_offset_orig = 30
    x_offset_enh = img_w + 30

    canvas[y_offset:y_offset+img_h, x_offset_orig:x_offset_orig+img_w] = orig_array
    canvas[y_offset:y_offset+img_h, x_offset_enh:x_offset_enh+img_w] = enh_array

    # Convert to PIL for text rendering
    canvas_pil = Image.fromarray(canvas)
    draw = ImageDraw.Draw(canvas_pil)

    # Try to use a nice font, fallback to default
    try:
        title_font = ImageFont.truetype("arial.ttf", 24)
        text_font = ImageFont.truetype("arial.ttf", 14)
        small_font = ImageFont.truetype("arial.ttf", 12)
    except:
        title_font = ImageFont.load_default()
        text_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    # Titles
    draw.text((x_offset_orig + img_w//2 - 60, 20), "ORIGINAL",
              fill=(0, 0, 0), font=title_font)
    draw.text((x_offset_enh + img_w//2 - 60, 20), "ENHANCED",
              fill=(0, 0, 0), font=title_font)

    # Original side annotations
    orig_y = y_offset + img_h + 10
    draw.text((x_offset_orig, orig_y), f"Grid: {grid_info.rows}x{grid_info.cols}",
              fill=(0, 0, 0), font=text_font)
    draw.text((x_offset_orig, orig_y + 20), f"Spacing: {grid_info.consensus_spacing_h:.0f}x{grid_info.consensus_spacing_v:.0f}px",
              fill=(0, 0, 0), font=text_font)
    draw.text((x_offset_orig, orig_y + 40), "Thin grid lines",
              fill=(100, 100, 100), font=small_font)

    # Enhanced side annotations
    draw.text((x_offset_enh, orig_y), f"10px Thick Lines",
              fill=(0, 128, 0), font=text_font)
    draw.text((x_offset_enh, orig_y + 20), f"{info.horizontal_lines_drawn}H + {info.vertical_lines_drawn}V lines",
              fill=(0, 128, 0), font=text_font)
    draw.text((x_offset_enh, orig_y + 40), f"Border: {'Yes' if info.border_drawn else 'No'} | Time: {info.enhancement_time_ms:.1f}ms",
              fill=(0, 128, 0), font=small_font)

    # Draw arrow
    arrow_y = y_offset + img_h // 2
    arrow_start_x = x_offset_orig + img_w + 5
    arrow_end_x = x_offset_enh - 5
    draw.line([(arrow_start_x, arrow_y), (arrow_end_x, arrow_y)],
              fill=(255, 0, 0), width=3)
    # Arrowhead
    draw.polygon([
        (arrow_end_x, arrow_y),
        (arrow_end_x - 10, arrow_y - 7),
        (arrow_end_x - 10, arrow_y + 7)
    ], fill=(255, 0, 0))

    return canvas_pil


if __name__ == "__main__":
    create_demo()
