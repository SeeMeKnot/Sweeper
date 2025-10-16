"""
OCR Configuration Module.

Provides configuration options for OCR-based digit recognition.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import logging


@dataclass
class OCRConfig:
    """Configuration for OCR digit recognition."""

    # Enable/disable OCR
    enabled: bool = True

    # Confidence threshold for accepting OCR results (0.0-1.0)
    confidence_threshold: float = 0.5

    # Prefer OCR over CV methods (if False, CV is tried first)
    prefer_ocr: bool = False

    # Language codes for OCR
    languages: List[str] = field(default_factory=lambda: ['en'])

    # Enable GPU acceleration (requires CUDA)
    use_gpu: bool = False

    # Preprocessing options
    preprocess_target_size: tuple = (64, 64)
    preprocess_apply_morphology: bool = True
    preprocess_padding: int = 10

    # Debug options
    save_debug_images: bool = False
    debug_directory: str = "./debug_ocr"

    # Allowed digits (for minesweeper: 0-8)
    allowed_digits: str = "012345678"

    # EasyOCR specific options
    easyocr_verbose: bool = False
    easyocr_detail: int = 1  # 0=text only, 1=text+bbox+confidence

    def validate(self) -> bool:
        """
        Validate configuration values.

        Returns:
            True if configuration is valid

        Raises:
            ValueError: If configuration is invalid
        """
        if not 0.0 <= self.confidence_threshold <= 1.0:
            raise ValueError(
                f"confidence_threshold must be between 0.0 and 1.0, "
                f"got {self.confidence_threshold}"
            )

        if not self.languages:
            raise ValueError("At least one language must be specified")

        if len(self.preprocess_target_size) != 2:
            raise ValueError(
                f"preprocess_target_size must be a tuple of (width, height), "
                f"got {self.preprocess_target_size}"
            )

        if self.preprocess_padding < 0:
            raise ValueError(
                f"preprocess_padding must be non-negative, "
                f"got {self.preprocess_padding}"
            )

        return True

    @classmethod
    def create_default(cls) -> 'OCRConfig':
        """
        Create default configuration.

        Returns:
            OCRConfig with default values
        """
        return cls()

    @classmethod
    def create_high_accuracy(cls) -> 'OCRConfig':
        """
        Create configuration optimized for high accuracy.

        Returns:
            OCRConfig optimized for accuracy over speed
        """
        return cls(
            enabled=True,
            confidence_threshold=0.7,
            prefer_ocr=True,
            preprocess_target_size=(128, 128),
            preprocess_apply_morphology=True,
            preprocess_padding=15
        )

    @classmethod
    def create_fast(cls) -> 'OCRConfig':
        """
        Create configuration optimized for speed.

        Returns:
            OCRConfig optimized for speed over accuracy
        """
        return cls(
            enabled=True,
            confidence_threshold=0.4,
            prefer_ocr=False,
            preprocess_target_size=(48, 48),
            preprocess_apply_morphology=False,
            preprocess_padding=5
        )

    @classmethod
    def create_hybrid_balanced(cls) -> 'OCRConfig':
        """
        Create balanced configuration for hybrid CV+OCR approach.

        Returns:
            OCRConfig with balanced settings
        """
        return cls(
            enabled=True,
            confidence_threshold=0.5,
            prefer_ocr=False,
            preprocess_target_size=(64, 64),
            preprocess_apply_morphology=True,
            preprocess_padding=10
        )

    @classmethod
    def create_debug(cls) -> 'OCRConfig':
        """
        Create configuration for debugging.

        Returns:
            OCRConfig with debug features enabled
        """
        return cls(
            enabled=True,
            confidence_threshold=0.3,
            prefer_ocr=False,
            save_debug_images=True,
            debug_directory="./debug_ocr",
            easyocr_verbose=True
        )

    def to_dict(self) -> dict:
        """
        Convert configuration to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            'enabled': self.enabled,
            'confidence_threshold': self.confidence_threshold,
            'prefer_ocr': self.prefer_ocr,
            'languages': self.languages,
            'use_gpu': self.use_gpu,
            'preprocess_target_size': self.preprocess_target_size,
            'preprocess_apply_morphology': self.preprocess_apply_morphology,
            'preprocess_padding': self.preprocess_padding,
            'save_debug_images': self.save_debug_images,
            'debug_directory': self.debug_directory,
            'allowed_digits': self.allowed_digits,
            'easyocr_verbose': self.easyocr_verbose,
            'easyocr_detail': self.easyocr_detail
        }

    @classmethod
    def from_dict(cls, config_dict: dict) -> 'OCRConfig':
        """
        Create configuration from dictionary.

        Args:
            config_dict: Dictionary with configuration values

        Returns:
            OCRConfig instance
        """
        return cls(**config_dict)

    def __str__(self) -> str:
        """String representation of configuration."""
        return (
            f"OCRConfig(\n"
            f"  enabled={self.enabled},\n"
            f"  confidence_threshold={self.confidence_threshold},\n"
            f"  prefer_ocr={self.prefer_ocr},\n"
            f"  use_gpu={self.use_gpu},\n"
            f"  target_size={self.preprocess_target_size}\n"
            f")"
        )


class OCRConfigManager:
    """Manages OCR configuration with logging and validation."""

    def __init__(self):
        """Initialize configuration manager."""
        self.logger = logging.getLogger(__name__)
        self._config: Optional[OCRConfig] = None

    def load_config(
        self,
        config: Optional[OCRConfig] = None,
        config_dict: Optional[dict] = None
    ) -> OCRConfig:
        """
        Load configuration from OCRConfig or dictionary.

        Args:
            config: OCRConfig instance
            config_dict: Dictionary with configuration values

        Returns:
            Loaded OCRConfig

        Raises:
            ValueError: If configuration is invalid
        """
        if config is not None:
            self._config = config
        elif config_dict is not None:
            self._config = OCRConfig.from_dict(config_dict)
        else:
            self.logger.info("No configuration provided, using default")
            self._config = OCRConfig.create_default()

        # Validate
        try:
            self._config.validate()
            self.logger.info(f"Loaded OCR configuration: {self._config}")
        except ValueError as e:
            self.logger.error(f"Invalid configuration: {e}")
            raise

        return self._config

    def get_config(self) -> OCRConfig:
        """
        Get current configuration.

        Returns:
            Current OCRConfig

        Raises:
            RuntimeError: If configuration not loaded
        """
        if self._config is None:
            raise RuntimeError("Configuration not loaded. Call load_config() first.")

        return self._config

    def update_config(self, **kwargs) -> OCRConfig:
        """
        Update current configuration with new values.

        Args:
            **kwargs: Configuration fields to update

        Returns:
            Updated OCRConfig

        Raises:
            RuntimeError: If configuration not loaded
        """
        if self._config is None:
            raise RuntimeError("Configuration not loaded. Call load_config() first.")

        # Update fields
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
                self.logger.debug(f"Updated config: {key}={value}")
            else:
                self.logger.warning(f"Unknown config field: {key}")

        # Revalidate
        self._config.validate()

        return self._config

    def reset_to_default(self) -> OCRConfig:
        """
        Reset configuration to default values.

        Returns:
            Default OCRConfig
        """
        self._config = OCRConfig.create_default()
        self.logger.info("Reset to default configuration")
        return self._config


# Preset configurations
PRESET_CONFIGS = {
    'default': OCRConfig.create_default(),
    'high_accuracy': OCRConfig.create_high_accuracy(),
    'fast': OCRConfig.create_fast(),
    'balanced': OCRConfig.create_hybrid_balanced(),
    'debug': OCRConfig.create_debug()
}


def get_preset_config(preset_name: str) -> OCRConfig:
    """
    Get a preset configuration by name.

    Args:
        preset_name: Name of preset ('default', 'high_accuracy', 'fast', 'balanced', 'debug')

    Returns:
        OCRConfig with preset values

    Raises:
        ValueError: If preset name is unknown
    """
    if preset_name not in PRESET_CONFIGS:
        raise ValueError(
            f"Unknown preset '{preset_name}'. "
            f"Available presets: {list(PRESET_CONFIGS.keys())}"
        )

    return PRESET_CONFIGS[preset_name]
