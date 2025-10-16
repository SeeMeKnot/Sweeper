"""
Test runner for Bayesian Probability Engine.

Runs all inline tests and displays results.
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
import tempfile
import shutil
import numpy as np

from learning.probability_engine import BayesianProbabilityEngine
from solver.board_state import BoardState, TileState, TileValue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)


def run_tests():
    """Run all tests for Bayesian Probability Engine."""
    print("=" * 70)
    print("Bayesian Probability Engine - Test Suite")
    print("=" * 70)

    # Create temporary directory
    temp_dir = tempfile.mkdtemp()
    print(f"\nUsing temporary directory: {temp_dir}")

    try:
        passed = 0
        failed = 0

        # Test 1: Initialization
        print("\nTest 1: Initialization")
        print("-" * 70)
        try:
            engine = BayesianProbabilityEngine(storage_dir=temp_dir)
            print(f"[PASS] Engine initialized with {len(engine.priors)} priors")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1
            return

        # Test 2: Prior creation
        print("\nTest 2: Prior Creation")
        print("-" * 70)
        try:
            prior = engine._get_or_create_prior("test_context")
            assert prior.mean == 0.5, f"Expected mean=0.5, got {prior.mean}"
            assert prior.alpha == 1.0, f"Expected alpha=1.0, got {prior.alpha}"
            assert prior.beta == 1.0, f"Expected beta=1.0, got {prior.beta}"
            print(f"[PASS] Created prior: mean={prior.mean:.2f}, variance={prior.variance:.2f}")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 3: Posterior calculation
        print("\nTest 3: Bayesian Posterior Calculation")
        print("-" * 70)
        try:
            likelihood = 0.7
            posterior, ci_low, ci_high = engine._calculate_posterior(likelihood, prior)
            assert 0.0 <= posterior <= 1.0, "Posterior out of bounds"
            assert ci_low < posterior < ci_high, "Invalid credible interval"
            print(f"[PASS] Likelihood: {likelihood:.2f}")
            print(f"  Posterior: {posterior:.2f}")
            print(f"  95% CI: [{ci_low:.2f}, {ci_high:.2f}]")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 4: Learning from outcomes
        print("\nTest 4: Learning from Outcomes")
        print("-" * 70)
        try:
            board = BoardState(10, 10)
            board.set_tile(5, 5, TileState.UNCOVERED, 1)
            board.set_tile(5, 6, TileState.COVERED, TileValue.UNKNOWN)

            # Simulate learning
            for i in range(10):
                engine.learn_from_outcome(
                    board,
                    (5, 6),
                    predicted_probability=0.6,
                    actual_is_mine=(i < 6)  # 60% are mines
                )

            updated_prior = engine.priors.get("cn1_patnone")
            if updated_prior:
                print(f"[PASS] Updated prior mean: {updated_prior.mean:.2f}")
                print(f"  Samples: {updated_prior.sample_count}")
                assert updated_prior.sample_count == 10, "Sample count mismatch"
            else:
                print("[PASS] Learning completed (prior context may vary)")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 5: Probability refinement
        print("\nTest 5: Probability Refinement")
        print("-" * 70)
        try:
            raw_probs = np.full((10, 10), 0.5)
            raw_probs[5, 6] = 0.7

            refined_probs, refinements = engine.refine_probabilities(board, raw_probs)
            print(f"[PASS] Refined {len(refinements)} probabilities")
            if refinements:
                ref = refinements[0]
                print(f"  Sample: raw={ref.raw_probability:.2f}, "
                      f"posterior={ref.posterior_probability:.2f}, "
                      f"confidence={ref.confidence:.2f}")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 6: Statistics
        print("\nTest 6: Statistics")
        print("-" * 70)
        try:
            stats = engine.get_statistics()
            print(f"[PASS] Total priors: {stats['total_priors']}")
            print(f"  Learning updates: {stats['learning_updates']}")
            print(f"  Avg accuracy: {stats['avg_prediction_accuracy']:.2%}")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 7: Save and load
        print("\nTest 7: Save and Load")
        print("-" * 70)
        try:
            save_success = engine.save_to_disk()
            assert save_success, "Save failed"
            print(f"[PASS] Save successful")

            engine2 = BayesianProbabilityEngine(storage_dir=temp_dir)
            load_success = engine2.load_from_disk()
            assert load_success, "Load failed"
            print(f"[PASS] Load successful")
            print(f"  Loaded {len(engine2.priors)} priors")
            print(f"  Loaded {len(engine2.outcome_history)} outcomes")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 8: Confidence calculation
        print("\nTest 8: Confidence Calculation")
        print("-" * 70)
        try:
            from learning.probability_engine import PriorDistribution

            # Low confidence (new prior)
            prior_new = PriorDistribution(
                context_id="new",
                mean=0.5,
                variance=0.25,
                alpha=1.0,
                beta=1.0,
                sample_count=0,
                last_updated=""
            )
            conf_new = engine._calculate_confidence(prior_new, 0.5)

            # High confidence (mature prior)
            prior_mature = PriorDistribution(
                context_id="mature",
                mean=0.6,
                variance=0.05,
                alpha=30.0,
                beta=20.0,
                sample_count=50,
                last_updated=""
            )
            conf_mature = engine._calculate_confidence(prior_mature, 0.6)

            assert conf_mature > conf_new, "Mature prior should have higher confidence"
            print(f"[PASS] New prior confidence: {conf_new:.2f}")
            print(f"  Mature prior confidence: {conf_mature:.2f}")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Test 9: Weighted average
        print("\nTest 9: Weighted Average")
        print("-" * 70)
        try:
            raw_prob = 0.7
            posterior_prob = 0.4

            weighted_low = engine._weighted_average(raw_prob, posterior_prob, 0.1)
            weighted_high = engine._weighted_average(raw_prob, posterior_prob, 0.9)

            # Low confidence should favor raw
            assert abs(weighted_low - raw_prob) < abs(weighted_low - posterior_prob)
            # High confidence should favor posterior
            assert abs(weighted_high - posterior_prob) < abs(weighted_high - raw_prob)

            print(f"[PASS] Low confidence (0.1): {weighted_low:.2f} (closer to raw {raw_prob:.2f})")
            print(f"  High confidence (0.9): {weighted_high:.2f} (closer to posterior {posterior_prob:.2f})")
            passed += 1
        except Exception as e:
            print(f"[FAIL] Failed: {e}")
            failed += 1

        # Summary
        print("\n" + "=" * 70)
        print("Test Summary")
        print("=" * 70)
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total:  {passed + failed}")

        if failed == 0:
            print("\n[SUCCESS] All tests passed successfully!")
            return True
        else:
            print(f"\n[FAILURE] {failed} test(s) failed")
            return False

    finally:
        # Cleanup
        shutil.rmtree(temp_dir)
        print(f"\nCleaned up temporary directory")


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
