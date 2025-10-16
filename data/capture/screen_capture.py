"""
Screen capture functionality.

Captures screen regions and handles region selection.
"""

import mss
import numpy as np
import cv2
from PIL import Image
from typing import Optional, Tuple
import logging
import tkinter as tk
from pathlib import Path
from datetime import datetime

from gui.selection_window import SelectionWindow


class ScreenCapture:
    """Handles screen capture operations with high-resolution support."""

    def __init__(
        self,
        screenshot_dir: Optional[str] = None,
        quality: str = "high",
        upscale_factor: float = 1.0
    ):
        """Initialize screen capture.

        Args:
            screenshot_dir: Directory to save screenshots (default: ../screenshots)
            quality: Quality setting ('standard', 'high', 'ultra')
            upscale_factor: Factor to upscale captured images (1.0 = no upscaling)
        """
        self.logger = logging.getLogger(__name__)
        self.sct = mss.mss()

        # Quality settings
        self.quality = quality
        self.upscale_factor = upscale_factor

        # Setup screenshot directory
        if screenshot_dir is None:
            # Default to screenshots folder in project root
            self.screenshot_dir = Path(__file__).parent.parent.parent / "screenshots"
        else:
            self.screenshot_dir = Path(screenshot_dir)

        # Create directory if it doesn't exist
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.logger.info(
            f"Screenshot directory: {self.screenshot_dir}, "
            f"quality: {quality}, upscale: {upscale_factor}x"
        )

    def select_region(self) -> Optional[Tuple[int, int, int, int]]:
        """
        Allow user to select a screen region.

        Returns:
            Tuple of (x1, y1, x2, y2) or None if cancelled
        """
        # Create temporary root for selection window
        root = tk.Tk()
        root.withdraw()

        selector = SelectionWindow(root)
        region = selector.select_region()

        root.destroy()

        if region:
            self.logger.info(f"Region selected: {region}")
        else:
            self.logger.info("Region selection cancelled")

        return region

    def capture_screen(self, monitor: int = 0) -> Image.Image:
        """
        Capture entire screen.

        Args:
            monitor: Monitor number (0 = primary)

        Returns:
            PIL Image of the screen
        """
        monitor_info = self.sct.monitors[monitor + 1]  # 0 is all monitors
        screenshot = self.sct.grab(monitor_info)

        # Convert to PIL Image
        img = Image.frombytes(
            'RGB',
            (screenshot.width, screenshot.height),
            screenshot.rgb
        )

        self.logger.info(f"Captured screen {monitor}: {img.size}")
        return img

    def capture_region(
        self,
        region: Tuple[int, int, int, int],
        enhance: bool = True
    ) -> Image.Image:
        """
        Capture specific screen region with quality enhancements.

        Args:
            region: (x1, y1, x2, y2) coordinates
            enhance: Apply quality enhancements

        Returns:
            PIL Image of the region
        """
        x1, y1, x2, y2 = region

        # Create monitor specification for mss
        monitor = {
            'left': x1,
            'top': y1,
            'width': x2 - x1,
            'height': y2 - y1
        }

        screenshot = self.sct.grab(monitor)

        # Convert to PIL Image
        img = Image.frombytes(
            'RGB',
            (screenshot.width, screenshot.height),
            screenshot.rgb
        )

        # Apply enhancements based on quality setting
        if enhance:
            img = self._enhance_image(img)

        self.logger.info(
            f"Captured region {region}: {img.size} "
            f"(quality: {self.quality})"
        )
        return img

    def capture_to_numpy(self, region: Tuple[int, int, int, int]) -> np.ndarray:
        """
        Capture region directly to numpy array.

        Args:
            region: (x1, y1, x2, y2) coordinates

        Returns:
            Numpy array in BGR format (for OpenCV)
        """
        img = self.capture_region(region)

        # Convert to numpy array
        img_array = np.array(img)

        # Convert RGB to BGR (for OpenCV)
        img_bgr = img_array[:, :, ::-1]

        return img_bgr

    def save_screenshot(self, image: Image.Image, prefix: str = "capture") -> Path:
        """
        Save screenshot to the screenshots directory.

        Args:
            image: PIL Image to save
            prefix: Filename prefix (default: "capture")

        Returns:
            Path to the saved file
        """
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.png"
        filepath = self.screenshot_dir / filename

        # Save image
        image.save(filepath, "PNG")

        self.logger.info(f"Screenshot saved: {filepath}")
        return filepath

    def _enhance_image(self, image: Image.Image) -> Image.Image:
        """
        Enhance captured image quality.

        Args:
            image: Input PIL Image

        Returns:
            Enhanced PIL Image
        """
        # Apply upscaling if needed
        if self.upscale_factor > 1.0:
            new_width = int(image.width * self.upscale_factor)
            new_height = int(image.height * self.upscale_factor)

            # Use LANCZOS for high-quality upscaling
            image = image.resize(
                (new_width, new_height),
                Image.Resampling.LANCZOS
            )

        # Apply quality-specific enhancements
        if self.quality in ('high', 'ultra'):
            image = self._apply_sharpening(image)

        if self.quality == 'ultra':
            image = self._apply_denoise(image)

        return image

    def _apply_sharpening(self, image: Image.Image, factor: float = 1.5) -> Image.Image:
        """
        Apply sharpening to improve edge clarity.

        Args:
            image: Input image
            factor: Sharpening strength

        Returns:
            Sharpened image
        """
        # Convert to numpy for OpenCV processing
        img_array = np.array(image)
        img_bgr = img_array[:, :, ::-1]  # RGB to BGR

        # Apply unsharp mask
        gaussian = cv2.GaussianBlur(img_bgr, (0, 0), 2.0)
        sharpened = cv2.addWeighted(img_bgr, 1.0 + factor, gaussian, -factor, 0)

        # Convert back to PIL
        img_rgb = sharpened[:, :, ::-1]  # BGR to RGB
        return Image.fromarray(np.uint8(img_rgb))

    def _apply_denoise(self, image: Image.Image) -> Image.Image:
        """
        Apply denoising while preserving edges.

        Args:
            image: Input image

        Returns:
            Denoised image
        """
        # Convert to numpy
        img_array = np.array(image)
        img_bgr = img_array[:, :, ::-1]

        # Apply bilateral filter (preserves edges)
        denoised = cv2.bilateralFilter(img_bgr, 9, 75, 75)

        # Convert back to PIL
        img_rgb = denoised[:, :, ::-1]
        return Image.fromarray(np.uint8(img_rgb))

    def capture_high_quality(
        self,
        region: Tuple[int, int, int, int],
        upscale: float = 2.0
    ) -> Image.Image:
        """
        Capture region with maximum quality settings.

        Args:
            region: (x1, y1, x2, y2) coordinates
            upscale: Upscaling factor (2.0 = 2x resolution)

        Returns:
            High-quality PIL Image
        """
        # Temporarily adjust settings
        old_quality = self.quality
        old_upscale = self.upscale_factor

        self.quality = 'ultra'
        self.upscale_factor = upscale

        # Capture with enhanced settings
        img = self.capture_region(region, enhance=True)

        # Restore settings
        self.quality = old_quality
        self.upscale_factor = old_upscale

        return img

    def set_quality(self, quality: str):
        """
        Set capture quality level.

        Args:
            quality: Quality level ('standard', 'high', 'ultra')
        """
        if quality not in ('standard', 'high', 'ultra'):
            raise ValueError(
                f"Invalid quality: {quality}. "
                f"Must be 'standard', 'high', or 'ultra'"
            )

        self.quality = quality
        self.logger.info(f"Quality set to: {quality}")

    def set_upscale_factor(self, factor: float):
        """
        Set upscaling factor for captures.

        Args:
            factor: Upscale factor (1.0 = no upscaling, 2.0 = 2x, etc.)
        """
        if factor < 1.0 or factor > 4.0:
            raise ValueError(
                f"Upscale factor must be between 1.0 and 4.0, got {factor}"
            )

        self.upscale_factor = factor
        self.logger.info(f"Upscale factor set to: {factor}x")
