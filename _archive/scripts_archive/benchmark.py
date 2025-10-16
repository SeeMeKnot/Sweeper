"""
Performance benchmark script for Minesweeper Analyzer.

Measures performance of key operations and provides before/after comparisons.
"""

import time
import logging
import psutil
import os
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import cv2
import numpy as np
from PIL import Image

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import project modules
from vision.board_detector import BoardDetector
from vision.tile_classifier import TileClassifier
from vision.grid_preprocessor import GridPreprocessor
from solver.probability_solver import ProbabilitySolver
from solver.board_state import BoardState, TileState
from utils.profiler import (
    enable_profiling, disable_profiling, get_profiling_results,
    clear_profiling_results, print_profiling_summary, get_process_memory_mb
)


class PerformanceBenchmark:
    """Benchmark suite for Minesweeper Analyzer performance."""

    def __init__(self, test_image_path: Optional[str] = None):
        """
        Initialize benchmark.

        Args:
            test_image_path: Path to test image (None = use screenshots)
        """
        self.test_image_path = test_image_path
        self.results: Dict[str, Dict] = {}

        # Initialize components
        self.board_detector = BoardDetector()
        self.tile_classifier = TileClassifier()
        self.grid_preprocessor = GridPreprocessor()
        self.probability_solver = ProbabilitySolver()

        # Enable profiling
        enable_profiling()

    def find_test_images(self) -> List[Path]:
        """
        Find test images in screenshots directory.

        Returns:
            List of test image paths
        """
        screenshot_dir = Path("screenshots")
        if not screenshot_dir.exists():
            logger.warning("Screenshots directory not found")
            return []

        test_images = list(screenshot_dir.glob("*.png"))
        logger.info(f"Found {len(test_images)} test images")
        return test_images

    def load_test_image(self, image_path: Path) -> Image.Image:
        """
        Load a test image.

        Args:
            image_path: Path to image

        Returns:
            PIL Image
        """
        return Image.open(image_path)

    def benchmark_grid_detection(self, image: Image.Image, iterations: int = 10) -> Dict:
        """
        Benchmark grid detection performance.

        Args:
            image: Test image
            iterations: Number of iterations

        Returns:
            Performance metrics
        """
        logger.info(f"Benchmarking grid detection ({iterations} iterations)...")

        times = []
        memory_deltas = []

        for i in range(iterations):
            memory_before = get_process_memory_mb()
            start_time = time.perf_counter()

            grid_info = self.board_detector.detect_grid(image)

            elapsed = time.perf_counter() - start_time
            memory_after = get_process_memory_mb()

            times.append(elapsed)
            memory_deltas.append(memory_after - memory_before)

            if grid_info:
                logger.debug(
                    f"  Iteration {i+1}: {elapsed*1000:.1f}ms, "
                    f"{grid_info.rows}x{grid_info.cols} grid"
                )
            else:
                logger.warning(f"  Iteration {i+1}: Detection failed")

        return {
            'operation': 'grid_detection',
            'iterations': iterations,
            'min_time_ms': min(times) * 1000,
            'max_time_ms': max(times) * 1000,
            'avg_time_ms': np.mean(times) * 1000,
            'std_time_ms': np.std(times) * 1000,
            'avg_memory_mb': np.mean(memory_deltas)
        }

    def benchmark_tile_classification(
        self,
        image: Image.Image,
        grid_info,
        iterations: int = 5
    ) -> Dict:
        """
        Benchmark tile classification performance.

        Args:
            image: Test image
            grid_info: Grid information
            iterations: Number of iterations

        Returns:
            Performance metrics
        """
        if not grid_info:
            return {'error': 'No grid info'}

        logger.info(f"Benchmarking tile classification ({iterations} iterations)...")

        # Convert image
        img_array = np.array(image)
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        total_tiles = grid_info.rows * grid_info.cols
        times = []
        memory_deltas = []

        for i in range(iterations):
            memory_before = get_process_memory_mb()
            start_time = time.perf_counter()

            # Classify all tiles
            for row in range(grid_info.rows):
                for col in range(grid_info.cols):
                    x_center, y_center = grid_info.tile_positions[row, col]
                    tile_w, tile_h = grid_info.tile_size

                    x1 = max(0, int(x_center - tile_w // 2))
                    y1 = max(0, int(y_center - tile_h // 2))
                    x2 = min(img_bgr.shape[1], int(x_center + tile_w // 2))
                    y2 = min(img_bgr.shape[0], int(y_center + tile_h // 2))

                    tile_img = img_bgr[y1:y2, x1:x2]
                    tile_info = self.tile_classifier.classify_tile(tile_img)

            elapsed = time.perf_counter() - start_time
            memory_after = get_process_memory_mb()

            times.append(elapsed)
            memory_deltas.append(memory_after - memory_before)

            logger.debug(
                f"  Iteration {i+1}: {elapsed*1000:.1f}ms "
                f"({total_tiles/elapsed:.1f} tiles/sec)"
            )

        return {
            'operation': 'tile_classification',
            'iterations': iterations,
            'total_tiles': total_tiles,
            'min_time_ms': min(times) * 1000,
            'max_time_ms': max(times) * 1000,
            'avg_time_ms': np.mean(times) * 1000,
            'std_time_ms': np.std(times) * 1000,
            'throughput': total_tiles / np.mean(times),
            'avg_memory_mb': np.mean(memory_deltas)
        }

    def benchmark_grid_enhancement(
        self,
        image: Image.Image,
        grid_info,
        iterations: int = 10
    ) -> Dict:
        """
        Benchmark grid enhancement performance.

        Args:
            image: Test image
            grid_info: Grid information
            iterations: Number of iterations

        Returns:
            Performance metrics
        """
        if not grid_info:
            return {'error': 'No grid info'}

        logger.info(f"Benchmarking grid enhancement ({iterations} iterations)...")

        times = []
        memory_deltas = []

        for i in range(iterations):
            memory_before = get_process_memory_mb()
            start_time = time.perf_counter()

            enhanced_image, enhancement_info = self.grid_preprocessor.enhance_grid(
                image,
                grid_info.h_lines,
                grid_info.v_lines,
                grid_info.consensus_spacing_h,
                grid_info.consensus_spacing_v
            )

            elapsed = time.perf_counter() - start_time
            memory_after = get_process_memory_mb()

            times.append(elapsed)
            memory_deltas.append(memory_after - memory_before)

        return {
            'operation': 'grid_enhancement',
            'iterations': iterations,
            'min_time_ms': min(times) * 1000,
            'max_time_ms': max(times) * 1000,
            'avg_time_ms': np.mean(times) * 1000,
            'std_time_ms': np.std(times) * 1000,
            'avg_memory_mb': np.mean(memory_deltas)
        }

    def benchmark_probability_solver(
        self,
        board_state: BoardState,
        iterations: int = 5
    ) -> Dict:
        """
        Benchmark probability solver performance.

        Args:
            board_state: Test board state
            iterations: Number of iterations

        Returns:
            Performance metrics
        """
        logger.info(f"Benchmarking probability solver ({iterations} iterations)...")

        times = []
        memory_deltas = []

        for i in range(iterations):
            memory_before = get_process_memory_mb()
            start_time = time.perf_counter()

            probabilities = self.probability_solver.calculate_probabilities(board_state)

            elapsed = time.perf_counter() - start_time
            memory_after = get_process_memory_mb()

            times.append(elapsed)
            memory_deltas.append(memory_after - memory_before)

            logger.debug(f"  Iteration {i+1}: {elapsed*1000:.1f}ms")

        return {
            'operation': 'probability_solver',
            'iterations': iterations,
            'min_time_ms': min(times) * 1000,
            'max_time_ms': max(times) * 1000,
            'avg_time_ms': np.mean(times) * 1000,
            'std_time_ms': np.std(times) * 1000,
            'avg_memory_mb': np.mean(memory_deltas)
        }

    def benchmark_full_pipeline(self, image: Image.Image) -> Dict:
        """
        Benchmark full analysis pipeline.

        Args:
            image: Test image

        Returns:
            Performance metrics
        """
        logger.info("Benchmarking full pipeline...")

        memory_before = get_process_memory_mb()
        start_time = time.perf_counter()

        # Stage 1: Grid detection
        stage1_start = time.perf_counter()
        grid_info = self.board_detector.detect_grid(image)
        stage1_time = time.perf_counter() - stage1_start

        if not grid_info:
            return {'error': 'Grid detection failed'}

        # Stage 2: Grid enhancement
        stage2_start = time.perf_counter()
        enhanced_image, enhancement_info = self.grid_preprocessor.enhance_grid(
            image,
            grid_info.h_lines,
            grid_info.v_lines,
            grid_info.consensus_spacing_h,
            grid_info.consensus_spacing_v
        )
        stage2_time = time.perf_counter() - stage2_start

        # Stage 3: Tile classification
        stage3_start = time.perf_counter()
        board_state = BoardState(grid_info.rows, grid_info.cols)
        img_array = np.array(enhanced_image)
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        classified_count = 0
        for row in range(grid_info.rows):
            for col in range(grid_info.cols):
                x_center, y_center = grid_info.tile_positions[row, col]
                tile_w, tile_h = grid_info.tile_size

                x1 = max(0, int(x_center - tile_w // 2))
                y1 = max(0, int(y_center - tile_h // 2))
                x2 = min(img_bgr.shape[1], int(x_center + tile_w // 2))
                y2 = min(img_bgr.shape[0], int(y_center + tile_h // 2))

                tile_img = img_bgr[y1:y2, x1:x2]
                tile_info = self.tile_classifier.classify_tile(tile_img)

                if tile_info.confidence > 0.7:
                    classified_count += 1

        stage3_time = time.perf_counter() - stage3_start

        # Stage 4: Probability calculation
        stage4_start = time.perf_counter()
        probabilities = self.probability_solver.calculate_probabilities(board_state)
        stage4_time = time.perf_counter() - stage4_start

        total_time = time.perf_counter() - start_time
        memory_after = get_process_memory_mb()

        return {
            'operation': 'full_pipeline',
            'total_time_ms': total_time * 1000,
            'stage1_grid_detection_ms': stage1_time * 1000,
            'stage2_enhancement_ms': stage2_time * 1000,
            'stage3_classification_ms': stage3_time * 1000,
            'stage4_probability_ms': stage4_time * 1000,
            'grid_size': f"{grid_info.rows}x{grid_info.cols}",
            'total_tiles': grid_info.rows * grid_info.cols,
            'classified_tiles': classified_count,
            'memory_delta_mb': memory_after - memory_before
        }

    def run_full_benchmark(self, image_path: Optional[Path] = None) -> Dict:
        """
        Run complete benchmark suite.

        Args:
            image_path: Path to test image (None = auto-find)

        Returns:
            Complete benchmark results
        """
        logger.info("=" * 80)
        logger.info("MINESWEEPER ANALYZER PERFORMANCE BENCHMARK")
        logger.info("=" * 80)

        # Find or load test image
        if image_path is None:
            test_images = self.find_test_images()
            if not test_images:
                logger.error("No test images found")
                return {'error': 'No test images'}
            image_path = test_images[0]

        logger.info(f"Test image: {image_path}")

        # Load image
        image = self.load_test_image(image_path)
        logger.info(f"Image size: {image.size}")

        # Detect grid once for reuse
        grid_info = self.board_detector.detect_grid(image)
        if not grid_info:
            logger.error("Grid detection failed on test image")
            return {'error': 'Grid detection failed'}

        # Run benchmarks
        results = {}

        # 1. Grid detection
        results['grid_detection'] = self.benchmark_grid_detection(image, iterations=10)

        # 2. Grid enhancement
        results['grid_enhancement'] = self.benchmark_grid_enhancement(
            image, grid_info, iterations=10
        )

        # 3. Tile classification
        enhanced_image, _ = self.grid_preprocessor.enhance_grid(
            image,
            grid_info.h_lines,
            grid_info.v_lines,
            grid_info.consensus_spacing_h,
            grid_info.consensus_spacing_v
        )
        results['tile_classification'] = self.benchmark_tile_classification(
            enhanced_image, grid_info, iterations=5
        )

        # 4. Full pipeline
        results['full_pipeline'] = self.benchmark_full_pipeline(image)

        # Print summary
        self.print_benchmark_summary(results)

        return results

    def print_benchmark_summary(self, results: Dict):
        """
        Print formatted benchmark summary.

        Args:
            results: Benchmark results dictionary
        """
        logger.info("\n" + "=" * 80)
        logger.info("BENCHMARK RESULTS SUMMARY")
        logger.info("=" * 80)

        for operation, metrics in results.items():
            if 'error' in metrics:
                logger.info(f"\n{operation}: ERROR - {metrics['error']}")
                continue

            logger.info(f"\n{operation.replace('_', ' ').title()}:")

            if 'avg_time_ms' in metrics:
                logger.info(f"  Average Time: {metrics['avg_time_ms']:.1f}ms")
                logger.info(f"  Min Time:     {metrics['min_time_ms']:.1f}ms")
                logger.info(f"  Max Time:     {metrics['max_time_ms']:.1f}ms")
                logger.info(f"  Std Dev:      {metrics['std_time_ms']:.1f}ms")

            if 'throughput' in metrics:
                logger.info(f"  Throughput:   {metrics['throughput']:.1f} tiles/sec")

            if 'total_time_ms' in metrics:
                logger.info(f"  Total Time:   {metrics['total_time_ms']:.1f}ms")
                logger.info(f"    Grid Detection:    {metrics.get('stage1_grid_detection_ms', 0):.1f}ms")
                logger.info(f"    Enhancement:       {metrics.get('stage2_enhancement_ms', 0):.1f}ms")
                logger.info(f"    Classification:    {metrics.get('stage3_classification_ms', 0):.1f}ms")
                logger.info(f"    Probability:       {metrics.get('stage4_probability_ms', 0):.1f}ms")

            if 'avg_memory_mb' in metrics:
                logger.info(f"  Memory Usage: {metrics['avg_memory_mb']:.2f} MB")

        logger.info("\n" + "=" * 80)

        # Print profiling results if available
        print_profiling_summary()


def main():
    """Run benchmark suite."""
    import sys

    # Get test image path from command line if provided
    test_image = sys.argv[1] if len(sys.argv) > 1 else None

    # Create benchmark
    benchmark = PerformanceBenchmark(test_image)

    # Run benchmarks
    results = benchmark.run_full_benchmark(
        Path(test_image) if test_image else None
    )

    logger.info("\nBenchmark complete!")


if __name__ == '__main__':
    main()
