"""
Platform-specific utilities.

Handles OS-specific operations like window transparency and click-through.
"""

import sys
import logging
from typing import Optional


def get_platform() -> str:
    """
    Get current platform.

    Returns:
        Platform identifier: 'windows', 'linux', 'macos'
    """
    if sys.platform.startswith('win'):
        return 'windows'
    elif sys.platform.startswith('linux'):
        return 'linux'
    elif sys.platform.startswith('darwin'):
        return 'macos'
    else:
        return 'unknown'


def make_window_click_through(window_title: str) -> bool:
    """
    Make window click-through (platform-specific).

    Args:
        window_title: Title of the window to modify

    Returns:
        True if successful
    """
    platform = get_platform()
    logger = logging.getLogger(__name__)

    if platform == 'windows':
        return _make_window_click_through_windows(window_title)
    elif platform == 'linux':
        logger.warning("Click-through not implemented for Linux")
        return False
    elif platform == 'macos':
        logger.warning("Click-through not implemented for macOS")
        return False
    else:
        logger.warning(f"Unsupported platform: {platform}")
        return False


def _make_window_click_through_windows(window_title: str) -> bool:
    """
    Make window click-through on Windows.

    Args:
        window_title: Title of the window

    Returns:
        True if successful
    """
    try:
        import ctypes
        from ctypes import wintypes

        # Find window by title
        hwnd = ctypes.windll.user32.FindWindowW(None, window_title)

        if not hwnd:
            return False

        # Extended window style constants
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TRANSPARENT = 0x00000020

        # Get current style
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)

        # Add layered and transparent flags
        style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT

        # Set new style
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

        return True

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to make window click-through: {e}")
        return False


def set_window_topmost(window_title: str, topmost: bool = True) -> bool:
    """
    Set window always-on-top flag.

    Args:
        window_title: Title of the window
        topmost: True to set topmost, False to remove

    Returns:
        True if successful
    """
    platform = get_platform()

    if platform == 'windows':
        return _set_window_topmost_windows(window_title, topmost)
    else:
        return False


def _set_window_topmost_windows(window_title: str, topmost: bool) -> bool:
    """
    Set window topmost on Windows.

    Args:
        window_title: Title of the window
        topmost: True to set topmost

    Returns:
        True if successful
    """
    try:
        import ctypes

        hwnd = ctypes.windll.user32.FindWindowW(None, window_title)

        if not hwnd:
            return False

        HWND_TOPMOST = -1
        HWND_NOTOPMOST = -2
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001

        flag = HWND_TOPMOST if topmost else HWND_NOTOPMOST

        ctypes.windll.user32.SetWindowPos(
            hwnd,
            flag,
            0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE
        )

        return True

    except Exception:
        return False
