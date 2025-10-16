"""
Configuration management for Minesweeper Analyzer.
"""

import yaml
from pathlib import Path
from typing import Any, Dict, Optional
import logging


class Config:
    """Configuration singleton for application settings."""

    _instance = None
    _config: Dict[str, Any] = None

    def __new__(cls):
        """Singleton pattern implementation."""
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize configuration."""
        if self._config is None:
            self.logger = logging.getLogger(__name__)
            self._load_config()

    def _load_config(self, config_path: Optional[str] = None):
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to config file (None = default)
        """
        if config_path is None:
            # Look for config.yaml in project root
            config_path = Path(__file__).parent.parent / "config.yaml"

        if not Path(config_path).exists():
            self.logger.warning(f"Config file not found: {config_path}")
            self._config = self._default_config()
            return

        try:
            with open(config_path, 'r') as f:
                self._config = yaml.safe_load(f)
            self.logger.info(f"Loaded config from {config_path}")
        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            self._config = self._default_config()

    def _default_config(self) -> Dict[str, Any]:
        """
        Get default configuration.

        Returns:
            Default config dictionary
        """
        return {
            'app': {
                'name': 'Minesweeper Analyzer',
                'version': '0.1.0',
                'transparency': 0.3
            },
            'capture': {
                'default_monitor': 0,
                'selection_color': '#00FF00',
                'selection_width': 2
            },
            'vision': {
                'canny_threshold1': 50,
                'canny_threshold2': 150,
                'hough_rho': 1,
                'hough_theta': 0.01745329,
                'hough_threshold': 100,
                'template_matching_method': 'TM_CCOEFF_NORMED',
                'confidence_threshold': 0.7
            },
            'solver': {
                'max_configurations': 10000,
                'partition_regions': True,
                'enable_trivial_optimization': True
            },
            'overlay': {
                'colors': {
                    'safe': '#00FF00',
                    'danger': '#FF0000',
                    'neutral': '#FFFF00'
                },
                'opacity_range': {
                    'min': 0.1,
                    'max': 0.8
                },
                'border_width': 1,
                'border_color': '#FFFFFF'
            },
            'logging': {
                'level': 'INFO',
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                'file': 'minesweeper_analyzer.log'
            },
            'templates': {
                'default_theme': 'classic',
                'available_themes': ['classic', 'modern']
            }
        }

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.

        Args:
            key_path: Configuration key path (e.g., 'app.transparency')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key_path.split('.')
        value = self._config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key_path: str, value: Any):
        """
        Set configuration value using dot notation.

        Args:
            key_path: Configuration key path
            value: Value to set
        """
        keys = key_path.split('.')
        config = self._config

        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        config[keys[-1]] = value

    @property
    def transparency(self) -> float:
        """Get application transparency."""
        return self.get('app.transparency', 0.3)

    @property
    def template_dir(self) -> str:
        """Get template directory path."""
        theme = self.get('templates.default_theme', 'classic')
        template_path = Path(__file__).parent.parent / 'templates' / theme
        return str(template_path)

    @property
    def max_configurations(self) -> int:
        """Get maximum CSP configurations to enumerate."""
        return self.get('solver.max_configurations', 10000)
