"""
Use the ColorCalibrator to create calibration from screenshots.
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from vision.color_calibrator import ColorCalibrator
import logging

logging.basicConfig(level=logging.INFO)


def main():
    """Create calibration from screenshots."""
    print("Creating Color Calibration from Screenshots")
    print("="*60)

    # Initialize calibrator
    calibration_dir = Path(__file__).parent.parent / "calibration"
    calibrator = ColorCalibrator(calibration_dir=str(calibration_dir), auto_load=False)

    # Get screenshots
    screenshot_dir = Path(__file__).parent.parent / "screenshots"
    screenshots = [str(p) for p in sorted(screenshot_dir.glob("board_capture*.png"))]

    print(f"Found {len(screenshots)} screenshots")

    try:
        # Create calibration
        calibration = calibrator.calibrate_from_screenshots(
            screenshots,
            version_name="minesweeper_default"
        )

        # Save calibration
        saved_path = calibrator.save_calibration(calibration, "default.json")
        print(f"\nCalibration saved to: {saved_path}")

        # Export report
        report = calibrator.export_profiles_report()
        print("\n" + report)

        # Also save report to file
        report_path = calibration_dir / "calibration_report.txt"
        calibrator.export_profiles_report(str(report_path))
        print(f"\nReport saved to: {report_path}")

    except Exception as e:
        print(f"Calibration failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
