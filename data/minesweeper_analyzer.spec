# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Minesweeper Analyzer
Builds a standalone executable with all dependencies bundled
"""

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect all submodules for packages that use dynamic imports
hiddenimports = [
    # Core modules
    'gui.app_window',
    'gui.overlay_window',
    'gui.selection_window',
    'gui.annotation_window',
    'capture.screen_capture',
    'vision.board_detector',
    'vision.tile_classifier',
    'vision.image_preprocessor',
    'vision.color_calibrator',
    'vision.grid_preprocessor',
    'solver.board_state',
    'solver.probability_solver',
    'solver.constraint_solver',
    'solver.ortools_solver',
    'solver.learning_solver',
    'learning.pattern_engine',
    'learning.probability_engine',
    'learning.constraint_engine',
    'learning.knowledge_base',
    'utils.config',
    'utils.logger',
    'utils.platform_utils',
    'utils.tracking',
    'utils.training_data_loader',
    'utils.grid_dataset',

    # OpenCV
    'cv2',
    'numpy',

    # EasyOCR and dependencies
    'easyocr',
    'torch',
    'torchvision',
    'PIL',
    'PIL.Image',
    'yaml',

    # OR-Tools
    'ortools',
    'ortools.sat',
    'ortools.sat.python',
    'ortools.sat.python.cp_model',

    # Screen capture
    'mss',
    'mss.windows',

    # Windows support
    'win32api',
    'win32con',
    'win32gui',
    'pywintypes',
]

# Collect data files
datas = [
    # Configuration
    ('config.yaml', '.'),
    ('constants.py', '.'),

    # Training data (JSON files only)
    ('training_data/*.json', 'training_data'),
    ('training_data/*_summary.txt', 'training_data'),

    # Grid datasets
    ('grid_datasets/*.json', 'grid_datasets'),

    # Learning data
    ('learning_data/*.json', 'learning_data'),
    ('learning_data/archives/*.json', 'learning_data/archives'),

    # Examples
    ('examples/*.py', 'examples'),

    # Documentation
    ('ARCHITECTURE.md', '.'),
    ('LEARNING_ARCHITECTURE.md', '.'),
    ('README.md', '.'),
]

# Collect EasyOCR data files
datas += collect_data_files('easyocr')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude test modules to reduce size
        'tests',
        'pytest',
        'unittest',
        # Exclude unnecessary packages
        'matplotlib',
        'IPython',
        'jupyter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='MinesweeperAnalyzer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,  # Keep console to see errors
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon file path here if you have one
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='MinesweeperAnalyzer',
)
