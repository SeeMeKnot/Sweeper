"""
Template Creator Utility

Helps users create template images for template matching.
This tool allows you to capture individual tiles from a Minesweeper game
and save them as templates for high-accuracy classification.

Usage:
    python utils/template_creator.py

The tool will guide you through capturing templates for:
- Numbers 1-8
- Empty tile (0)
- Flag
- Mine
- Covered tile
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional
import logging

from capture.screen_capture import ScreenCapture


class TemplateCreator:
    """Interactive tool for creating template images."""

    def __init__(self, output_dir: str = "templates"):
        """
        Initialize template creator.

        Args:
            output_dir: Directory to save templates
        """
        self.logger = logging.getLogger(__name__)
        self.output_dir = Path(output_dir)
        self.screen_capture = ScreenCapture()

        # Create output directory structure
        self.output_dir.mkdir(exist_ok=True)
        (self.output_dir / "numbers").mkdir(exist_ok=True)

        self.logger.info(f"Templates will be saved to: {self.output_dir}")

    def create_all_templates(self):
        """
        Interactive workflow to create all templates.

        Guides user through capturing each tile type.
        """
        print("\n" + "=" * 60)
        print("TEMPLATE CREATOR - Minesweeper Analyzer")
        print("=" * 60)
        print("\nThis tool will help you create template images for accurate")
        print("tile classification. You'll capture one example of each tile type.")
        print("\nTips:")
        print("  - Use a clean, unobstructed Minesweeper board")
        print("  - Capture tiles from the CENTER of the board (not edges)")
        print("  - Ensure good lighting and no glare")
        print("  - Each tile should be the same size")
        print("\nPress ENTER to start...")
        input()

        # List of templates to create
        templates_to_create = [
            ("covered", "Covered (unclicked) tile"),
            ("empty", "Empty tile (revealed, no number)"),
            ("1", "Number 1", "numbers/1.png"),
            ("2", "Number 2", "numbers/2.png"),
            ("3", "Number 3", "numbers/3.png"),
            ("4", "Number 4", "numbers/4.png"),
            ("5", "Number 5", "numbers/5.png"),
            ("6", "Number 6", "numbers/6.png"),
            ("7", "Number 7", "numbers/7.png"),
            ("8", "Number 8", "numbers/8.png"),
            ("flag", "Flagged tile"),
            ("mine", "Mine tile (revealed)")
        ]

        created_count = 0

        for template_info in templates_to_create:
            template_name = template_info[0]
            description = template_info[1]
            custom_path = template_info[2] if len(template_info) > 2 else None

            print(f"\n--- Capture Template: {description} ---")
            print("When ready, press ENTER to select the tile...")
            input()

            # Capture template
            template_img = self._capture_single_template(description)

            if template_img is None:
                print(f"⚠️  Skipped: {description}")
                continue

            # Save template
            if custom_path:
                save_path = self.output_dir / custom_path
            else:
                save_path = self.output_dir / f"{template_name}.png"

            cv2.imwrite(str(save_path), template_img)
            print(f"✓ Saved: {save_path}")
            created_count += 1

        print("\n" + "=" * 60)
        print(f"COMPLETE! Created {created_count} templates")
        print(f"Templates saved to: {self.output_dir}")
        print("\nTo use these templates:")
        print(f'  classifier = TileClassifier(template_dir="{self.output_dir}")')
        print("=" * 60)

    def _capture_single_template(self, description: str) -> Optional[np.ndarray]:
        """
        Capture a single template image.

        Args:
            description: Description of what to capture

        Returns:
            Template image or None if cancelled
        """
        try:
            print(f"Select the {description} tile...")
            print("Draw a rectangle around ONE tile (as tight as possible)")

            # Select region
            region = self.screen_capture.select_region()

            if region is None:
                print("Cancelled.")
                return None

            # Capture the region
            template_img = self.screen_capture.capture_region(region)

            x1, y1, x2, y2 = region
            width, height = x2 - x1, y2 - y1

            print(f"Captured: {width}x{height}px")

            # Show preview
            self._show_preview(template_img, description)

            # Confirm
            while True:
                response = input("Use this template? (y/n/r to retry): ").lower()
                if response == 'y':
                    return template_img
                elif response == 'n':
                    return None
                elif response == 'r':
                    print("Retrying...")
                    return self._capture_single_template(description)

        except Exception as e:
            self.logger.error(f"Error capturing template: {e}")
            print(f"ERROR: {e}")
            return None

    def _show_preview(self, img: np.ndarray, title: str = "Preview"):
        """
        Show preview of captured template.

        Args:
            img: Image to preview
            title: Window title
        """
        # Scale up for better visibility
        scale = max(3, min(10, 300 // max(img.shape[0], img.shape[1])))
        preview = cv2.resize(
            img,
            (img.shape[1] * scale, img.shape[0] * scale),
            interpolation=cv2.INTER_NEAREST
        )

        cv2.imshow(title, preview)
        print("Preview shown - press any key in preview window to close")
        cv2.waitKey(1000)  # Show for 1 second
        cv2.destroyAllWindows()


def main():
    """Main entry point."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from utils.logger import setup_logger
    setup_logger()

    # Create template creator
    creator = TemplateCreator(output_dir="templates")

    # Run interactive workflow
    creator.create_all_templates()


if __name__ == "__main__":
    main()
