# Archive Directory - Sweeper Project

**Date Created:** 2025-10-15
**Last Updated:** 2025-10-16
**Reason:** File consolidation to reduce redundancy and clean project structure

## What's in This Archive

This directory contains files that were removed during the consolidation process. These files are kept for reference but are not part of the active application.

### Categories Archived:

1. **docs_archive/** - 53 redundant markdown documentation files
   - Old README files, status docs, phase summaries
   - Historical fix/issue documentation
   - Duplicate quickstart guides
   - Test result documentation (8 files added 2025-10-16)
   - All info consolidated into README.md

2. **scripts_archive/** - 60 Python development/debug scripts
   - Analysis scripts (analyze_*.py) - 5 files added 2025-10-16
   - Debug scripts (debug_*.py, check_*.py)
   - One-off test scripts (test_*.py) - 11 files added 2025-10-16
   - Calibration/extraction utilities
   - Demo scripts
   - Migration utilities (2 files added 2025-10-16)

3. **data_archive/** - 24 obsolete data files
   - Old calibration data
   - Obsolete color profile JSONs
   - Old grid annotations
   - Example learning data
   - **images/** - Sample images (2 files added 2025-10-16)
     - Covered.jpg
     - Empty.jpg

4. **workflow_archive/** - 3 workflow demo files
   - workflow_manager.py
   - enhanced_workflow_manager.py
   - workflow_state.json

## Active Application Files

After consolidation, the active application consists of:
- **README.md** - Comprehensive project documentation (root)
- **launch_minesweeper_analyzer.bat** - Application launcher (root)
- **data/ARCHITECTURE.md** - Technical architecture
- **data/LEARNING_ARCHITECTURE.md** - Learning system details
- **data/main.py** - Application entry point
- **data/constants.py** - Constants used by modules
- **Core modules:** gui/, capture/, vision/, solver/, learning/, utils/
- **Active data:** training_data/, learning_data/
- **Tests:** tests/ directory
- **Examples:** examples/ directory

## Restoration

If you need to restore any archived file:
```bash
cp _archive/[category]/[filename] [original_location]/
```

## File Deletion

These archived files can be safely deleted after verifying the application works correctly for 30+ days.

---

## Consolidation History

### Phase 1 (2025-10-15)
- Archived 121 files (44 docs, 43 scripts, 22 data, 3 workflow)
- Consolidated documentation into README.md
- Moved development/debug scripts to archive

### Phase 2 (2025-10-16)
- Archived 27 additional files
  - 16 Python test/analysis scripts from data/ root
  - 9 markdown test result docs from root
  - 2 test images (Covered.jpg, Empty.jpg)
- Created data_archive/images/ subdirectory
- Total archived: 148 files

**Consolidation reduced active file count by ~25% while maintaining full functionality**
