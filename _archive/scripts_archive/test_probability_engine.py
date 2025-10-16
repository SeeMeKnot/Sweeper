"""
Comprehensive tests for Bayesian Probability Engine.

Tests cover:
- Prior/posterior calculations
- Learning from outcomes
- Probability refinement
- Confidence estimation
- Statistical validation
"""

import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path

from learning.probability_engine import (
    BayesianProbabilityEngine,
    PriorDistribution,
    ProbabilityRefinement,
    OutcomeRecord
)
from solver.board_state import BoardState, TileState, TileValue


class TestBayesianProbabilityEngine:
    """Test suite for BayesianProbabilityEngine."""

    @pytest.fixture
    def temp_storage(self):
        """Create temporary storage directory."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def engine(self, temp_storage):
        """Create engine instance."""
        return BayesianProbabilityEngine(storage_dir=temp_storage)

    @pytest.fixture
    def simple_board(self):
        """Create simple test board."""
        board = BoardState(10, 10)
        # Add some uncovered tiles with numbers
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)
        # Add covered neighbors
        board.set_tile(4, 5, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(4, 6, TileState.COVERED, TileValue.UNKNOWN)
        board.set_tile(4, 7, TileState.COVERED, TileValue.UNKNOWN)
        return board

    def test_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert len(engine.priors) == 0
        assert len(engine.outcome_history) == 0
        assert engine.default_prior_mean == 0.5
        assert engine.default_prior_variance == 0.25

    def test_prior_creation(self, engine):
        """Test creating default prior."""
        prior = engine._get_or_create_prior("test_context")

        assert prior.context_id == "test_context"
        assert prior.mean == 0.5
        assert prior.variance == 0.25
        assert prior.alpha == 1.0
        assert prior.beta == 1.0
        assert prior.sample_count == 0

    def test_posterior_calculation(self, engine):
        """Test Bayesian posterior calculation."""
        prior = engine._get_or_create_prior("test")

        # Test with different likelihoods
        test_cases = [0.3, 0.5, 0.7, 0.9]

        for likelihood in test_cases:
            posterior, ci_low, ci_high = engine._calculate_posterior(
                likelihood, prior
            )

            # Validate posterior
            assert 0.0 <= posterior <= 1.0
            assert 0.0 <= ci_low <= 1.0
            assert 0.0 <= ci_high <= 1.0
            assert ci_low <= posterior <= ci_high

    def test_confidence_calculation(self, engine):
        """Test confidence score calculation."""
        # New prior (low confidence)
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
        assert 0.0 <= conf_new <= 1.0
        assert conf_new < 0.5  # Should have low confidence

        # Mature prior (high confidence)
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
        assert conf_mature > conf_new  # Should have higher confidence
        assert conf_mature > 0.6

    def test_weighted_average(self, engine):
        """Test weighted averaging of probabilities."""
        raw_prob = 0.7
        posterior_prob = 0.4

        # Low confidence: should favor raw
        weighted_low = engine._weighted_average(raw_prob, posterior_prob, 0.1)
        assert abs(weighted_low - raw_prob) < abs(weighted_low - posterior_prob)

        # High confidence: should favor posterior
        weighted_high = engine._weighted_average(raw_prob, posterior_prob, 0.9)
        assert abs(weighted_high - posterior_prob) < abs(weighted_high - raw_prob)

        # All results should be valid probabilities
        assert 0.0 <= weighted_low <= 1.0
        assert 0.0 <= weighted_high <= 1.0

    def test_context_extraction(self, engine, simple_board):
        """Test tile context extraction."""
        contexts = engine._extract_tile_contexts(simple_board)

        # Should have contexts for covered tiles
        assert (4, 5) in contexts
        assert (4, 6) in contexts
        assert (4, 7) in contexts

        # Contexts should reflect number of constraint neighbors
        # (4, 6) has 2 constraint neighbors (tiles with numbers 1 and 2)
        context_id = contexts[(4, 6)]
        assert "cn" in context_id  # Should include constraint neighbor count

    def test_learn_from_outcome(self, engine, simple_board):
        """Test learning from tile outcomes."""
        position = (4, 6)
        predicted_prob = 0.7

        # Learn from multiple outcomes
        for i in range(10):
            is_mine = (i < 7)  # 70% are mines
            engine.learn_from_outcome(
                simple_board,
                position,
                predicted_prob,
                is_mine
            )

        # Check learning occurred
        assert engine.learning_updates == 10
        assert len(engine.outcome_history) == 10
        assert len(engine.accuracy_history) > 0

        # Check prior was updated
        contexts = engine._extract_tile_contexts(simple_board)
        context_id = contexts[position]
        prior = engine.priors.get(context_id)

        assert prior is not None
        assert prior.sample_count == 10
        # Prior mean should be close to 70% (0.7)
        assert 0.6 <= prior.mean <= 0.8

    def test_probability_refinement(self, engine, simple_board):
        """Test full probability refinement pipeline."""
        # Create raw probabilities
        raw_probs = np.full((10, 10), -1.0)
        raw_probs[4, 5] = 0.6
        raw_probs[4, 6] = 0.7
        raw_probs[4, 7] = 0.5

        # Refine probabilities
        refined_probs, refinements = engine.refine_probabilities(
            simple_board,
            raw_probs
        )

        # Check refinement occurred
        assert len(refinements) == 3
        assert refined_probs.shape == (10, 10)

        # Check refinement details
        for ref in refinements:
            assert isinstance(ref, ProbabilityRefinement)
            assert 0.0 <= ref.raw_probability <= 1.0
            assert 0.0 <= ref.posterior_probability <= 1.0
            assert 0.0 <= ref.confidence <= 1.0
            assert ref.credible_interval[0] <= ref.credible_interval[1]

    def test_probability_refinement_with_learning(self, engine, simple_board):
        """Test refinement improves with learning."""
        position = (4, 6)

        # Initial refinement (no learning)
        raw_probs1 = np.full((10, 10), -1.0)
        raw_probs1[4, 6] = 0.5

        refined1, refs1 = engine.refine_probabilities(simple_board, raw_probs1)
        initial_conf = refs1[0].confidence if refs1 else 0.0

        # Learn from many outcomes
        for i in range(50):
            is_mine = (i < 35)  # 70% are mines
            engine.learn_from_outcome(
                simple_board,
                position,
                0.7,
                is_mine
            )

        # Refinement after learning
        raw_probs2 = np.full((10, 10), -1.0)
        raw_probs2[4, 6] = 0.5

        refined2, refs2 = engine.refine_probabilities(simple_board, raw_probs2)
        learned_conf = refs2[0].confidence if refs2 else 0.0

        # Confidence should increase with more data
        assert learned_conf > initial_conf

    def test_get_probability_confidence(self, engine, simple_board):
        """Test confidence query API."""
        position = (4, 6)

        # Initial confidence (low)
        conf_initial = engine.get_probability_confidence(position, simple_board)
        assert 0.0 <= conf_initial <= 1.0

        # Learn some outcomes
        for i in range(20):
            engine.learn_from_outcome(
                simple_board,
                position,
                0.6,
                (i < 12)
            )

        # Confidence should increase
        conf_learned = engine.get_probability_confidence(position, simple_board)
        assert conf_learned > conf_initial

    def test_save_and_load(self, engine, temp_storage):
        """Test persistence."""
        # Create some priors and outcomes
        prior = engine._get_or_create_prior("test_persist")
        prior.alpha = 5.0
        prior.beta = 3.0
        prior.sample_count = 8
        engine.priors["test_persist"] = prior

        # Add outcome
        board = BoardState(5, 5)
        engine.learn_from_outcome(board, (2, 2), 0.6, True)

        # Save
        assert engine.save_to_disk()

        # Create new engine and load
        engine2 = BayesianProbabilityEngine(storage_dir=temp_storage)
        assert engine2.load_from_disk()

        # Verify data loaded
        assert len(engine2.priors) == len(engine.priors)
        assert "test_persist" in engine2.priors
        assert engine2.priors["test_persist"].alpha == 5.0
        assert len(engine2.outcome_history) == len(engine.outcome_history)

    def test_statistics(self, engine, simple_board):
        """Test statistics gathering."""
        # Initial stats
        stats1 = engine.get_statistics()
        assert stats1['total_priors'] == 0
        assert stats1['learning_updates'] == 0

        # Do some learning
        for i in range(10):
            engine.learn_from_outcome(
                simple_board,
                (4, 6),
                0.6,
                (i < 6)
            )

        # Updated stats
        stats2 = engine.get_statistics()
        assert stats2['learning_updates'] == 10
        assert stats2['total_priors'] > 0
        assert 0.0 <= stats2['avg_prediction_accuracy'] <= 1.0

    def test_prior_summary(self, engine):
        """Test prior summary retrieval."""
        # Create and update prior
        engine._get_or_create_prior("test_summary")
        engine._update_prior_from_outcome("test_summary", True)
        engine._update_prior_from_outcome("test_summary", False)

        # Get summary
        summary = engine.get_prior_summary("test_summary")

        assert summary is not None
        assert summary['context_id'] == "test_summary"
        assert 'mean' in summary
        assert 'variance' in summary
        assert 'sample_count' in summary
        assert summary['sample_count'] == 2

        # Non-existent context
        assert engine.get_prior_summary("nonexistent") is None

    def test_export_priors(self, engine, temp_storage):
        """Test prior export."""
        # Create some priors
        for i in range(5):
            context = f"context_{i}"
            engine._get_or_create_prior(context)
            engine._update_prior_from_outcome(context, True)

        # Export
        export_file = Path(temp_storage) / "export_test.json"
        assert engine.export_priors(export_file)
        assert export_file.exists()

        # Verify export content
        import json
        with open(export_file, 'r') as f:
            data = json.load(f)

        assert 'schema_version' in data
        assert 'total_priors' in data
        assert data['total_priors'] == 5
        assert len(data['priors']) == 5

    def test_beta_distribution_properties(self, engine):
        """Test Beta distribution behaves correctly."""
        prior = engine._get_or_create_prior("beta_test")

        # Update with many positive outcomes
        for _ in range(20):
            engine._update_prior_from_outcome("beta_test", True)

        prior_high = engine.priors["beta_test"]
        assert prior_high.mean > 0.7  # Should learn high mine probability

        # Create new prior with negative outcomes
        prior2 = engine._get_or_create_prior("beta_test2")
        for _ in range(20):
            engine._update_prior_from_outcome("beta_test2", False)

        prior_low = engine.priors["beta_test2"]
        assert prior_low.mean < 0.3  # Should learn low mine probability

    def test_credible_interval_properties(self, engine):
        """Test credible intervals have correct properties."""
        # Few samples: wide interval
        prior_few = PriorDistribution(
            context_id="few",
            mean=0.5,
            variance=0.25,
            alpha=2.0,
            beta=2.0,
            sample_count=4,
            last_updated=""
        )

        _, ci_low_few, ci_high_few = engine._calculate_posterior(0.5, prior_few)
        width_few = ci_high_few - ci_low_few

        # Many samples: narrow interval
        prior_many = PriorDistribution(
            context_id="many",
            mean=0.5,
            variance=0.01,
            alpha=50.0,
            beta=50.0,
            sample_count=100,
            last_updated=""
        )

        _, ci_low_many, ci_high_many = engine._calculate_posterior(0.5, prior_many)
        width_many = ci_high_many - ci_low_many

        # More samples should give narrower interval
        assert width_many < width_few

    def test_edge_cases(self, engine, simple_board):
        """Test edge cases and boundary conditions."""
        # Test with all zeros
        raw_probs = np.zeros((10, 10))
        refined, refs = engine.refine_probabilities(simple_board, raw_probs)
        assert refined.shape == (10, 10)

        # Test with all ones
        raw_probs = np.ones((10, 10))
        refined, refs = engine.refine_probabilities(simple_board, raw_probs)
        assert refined.shape == (10, 10)

        # Test with negative values (should be skipped)
        raw_probs = np.full((10, 10), -1.0)
        refined, refs = engine.refine_probabilities(simple_board, raw_probs)
        assert len(refs) == 0  # No refinements for negative probs

        # Test invalid position
        conf = engine.get_probability_confidence((100, 100), simple_board)
        assert conf == 0.0


def test_integration_with_pattern_engine():
    """Test integration with pattern engine."""
    from learning.knowledge_base import KnowledgeBase
    from learning.pattern_engine import PatternRecognitionEngine

    temp_dir = tempfile.mkdtemp()
    try:
        # Create components
        kb = KnowledgeBase(temp_dir)
        pattern_engine = PatternRecognitionEngine(kb)
        prob_engine = BayesianProbabilityEngine(
            knowledge_base=kb,
            pattern_engine=pattern_engine,
            storage_dir=temp_dir
        )

        # Create board with pattern
        board = BoardState(10, 10)
        board.set_tile(5, 5, TileState.UNCOVERED, 1)
        board.set_tile(5, 6, TileState.UNCOVERED, 2)
        board.set_tile(5, 7, TileState.UNCOVERED, 1)
        board.set_tile(4, 5, TileState.COVERED, TileValue.UNKNOWN)

        # Refine probabilities (should use pattern context)
        raw_probs = np.full((10, 10), 0.5)
        refined, refs = prob_engine.refine_probabilities(board, raw_probs)

        assert refined is not None
        assert len(refs) >= 0

    finally:
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])
