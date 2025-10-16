"""
Bayesian Probability Engine for Minesweeper.

This module implements Bayesian inference to refine probability estimates
from constraint satisfaction solvers using historical data and pattern learning.

Mathematical Approach:
- Prior probabilities: P(mine|context) from historical patterns
- Likelihood: P(constraints|mine) from CSP solver
- Posterior: P(mine|constraints,context) via Bayes' theorem
- Credible intervals: Bayesian confidence bounds

Key Features:
- Learn probability adjustments from historical outcomes
- Track base rates for different board configurations
- Update posteriors with constraint information
- Calculate confidence intervals for probabilities
- Weight adjustments by data quality and quantity
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import json
from pathlib import Path

from solver.board_state import BoardState, TileState, TileValue


@dataclass
class PriorDistribution:
    """Prior probability distribution for a tile context."""
    context_id: str
    mean: float  # Prior mean probability
    variance: float  # Prior variance
    alpha: float  # Beta distribution alpha parameter
    beta: float  # Beta distribution beta parameter
    sample_count: int  # Number of observations
    last_updated: str


@dataclass
class ProbabilityRefinement:
    """Result of Bayesian probability refinement."""
    position: Tuple[int, int]
    raw_probability: float  # From CSP solver
    prior_probability: float  # From historical data
    posterior_probability: float  # Bayesian posterior
    credible_interval: Tuple[float, float]  # 95% CI
    confidence: float  # Confidence in estimate (0-1)
    context_id: str  # Context identifier


@dataclass
class OutcomeRecord:
    """Record of a tile outcome for learning."""
    position: Tuple[int, int]
    predicted_probability: float
    actual_outcome: bool  # True = mine, False = safe
    context_id: str
    timestamp: str
    board_config: str  # Board configuration hash


class BayesianProbabilityEngine:
    """
    Bayesian inference engine for probability refinement.

    Uses historical outcomes to learn prior distributions and refine
    raw CSP probabilities using Bayes' theorem.

    Mathematical Framework:
    ----------------------
    Posterior = (Likelihood × Prior) / Evidence

    P(mine|constraints,context) = P(constraints|mine) × P(mine|context) / P(constraints)

    Where:
    - P(mine|context): Prior from historical patterns
    - P(constraints|mine): Likelihood from CSP solver
    - P(mine|constraints,context): Posterior probability

    Beta-Binomial Model:
    -------------------
    Prior: Beta(α, β)
    Likelihood: Binomial(n, p)
    Posterior: Beta(α + k, β + n - k)

    Where k = number of mines observed, n = total observations
    """

    def __init__(
        self,
        knowledge_base=None,
        pattern_engine=None,
        storage_dir: str = "learning_data"
    ):
        """
        Initialize Bayesian probability engine.

        Args:
            knowledge_base: KnowledgeBase instance for persistent storage
            pattern_engine: PatternRecognitionEngine for context detection
            storage_dir: Directory for persistent storage
        """
        self.logger = logging.getLogger(__name__)
        self.kb = knowledge_base
        self.pattern_engine = pattern_engine

        # Storage
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.priors_file = self.storage_dir / "bayesian_priors.json"
        self.outcomes_file = self.storage_dir / "outcome_history.json"

        # Prior distributions for different contexts
        self.priors: Dict[str, PriorDistribution] = {}

        # Historical outcomes for learning
        self.outcome_history: List[OutcomeRecord] = []

        # Configuration
        self.default_prior_mean = 0.5  # Uniform prior
        self.default_prior_variance = 0.25  # Maximum entropy
        self.min_samples_for_learning = 5  # Minimum samples to trust prior
        self.credible_interval_alpha = 0.05  # 95% CI (2.5% on each tail)
        self.learning_rate = 0.1  # Rate for exponential moving average
        self.max_history_size = 10000  # Maximum outcome records to keep

        # Statistics
        self.refinement_count = 0
        self.learning_updates = 0
        self.accuracy_history: List[float] = []

        self.logger.info("BayesianProbabilityEngine initialized")

    def load_from_disk(self) -> bool:
        """
        Load prior distributions and outcome history from disk.

        Returns:
            True if successful
        """
        try:
            # Load priors
            if self.priors_file.exists():
                with open(self.priors_file, 'r') as f:
                    priors_data = json.load(f)
                    self.priors = {
                        k: PriorDistribution(**v)
                        for k, v in priors_data.items()
                    }
                self.logger.info(f"Loaded {len(self.priors)} prior distributions")

            # Load outcome history
            if self.outcomes_file.exists():
                with open(self.outcomes_file, 'r') as f:
                    outcomes_data = json.load(f)
                    self.outcome_history = [
                        OutcomeRecord(**record)
                        for record in outcomes_data
                    ]
                self.logger.info(f"Loaded {len(self.outcome_history)} outcome records")

            return True

        except Exception as e:
            self.logger.error(f"Failed to load Bayesian data: {e}", exc_info=True)
            return False

    def save_to_disk(self) -> bool:
        """
        Save prior distributions and outcome history to disk.

        Returns:
            True if successful
        """
        try:
            # Save priors
            priors_data = {
                k: {
                    'context_id': v.context_id,
                    'mean': v.mean,
                    'variance': v.variance,
                    'alpha': v.alpha,
                    'beta': v.beta,
                    'sample_count': v.sample_count,
                    'last_updated': v.last_updated
                }
                for k, v in self.priors.items()
            }
            with open(self.priors_file, 'w') as f:
                json.dump(priors_data, f, indent=2)

            # Save outcome history (keep only recent records)
            if len(self.outcome_history) > self.max_history_size:
                self.outcome_history = self.outcome_history[-self.max_history_size:]

            outcomes_data = [
                {
                    'position': record.position,
                    'predicted_probability': record.predicted_probability,
                    'actual_outcome': record.actual_outcome,
                    'context_id': record.context_id,
                    'timestamp': record.timestamp,
                    'board_config': record.board_config
                }
                for record in self.outcome_history
            ]
            with open(self.outcomes_file, 'w') as f:
                json.dump(outcomes_data, f, indent=2)

            self.logger.info("Bayesian data saved successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to save Bayesian data: {e}", exc_info=True)
            return False

    def refine_probabilities(
        self,
        board: BoardState,
        raw_probabilities: np.ndarray
    ) -> Tuple[np.ndarray, List[ProbabilityRefinement]]:
        """
        Refine raw CSP probabilities using Bayesian inference.

        This is the main API method that takes raw probabilities from the
        CSP solver and refines them using learned priors and Bayesian updating.

        Args:
            board: Current board state
            raw_probabilities: Probabilities from CSP solver (rows × cols)

        Returns:
            Tuple of (refined_probabilities, refinement_details)
        """
        self.refinement_count += 1
        refined_probs = raw_probabilities.copy()
        refinements = []

        # Extract contexts for all covered tiles
        tile_contexts = self._extract_tile_contexts(board)

        # Refine each covered tile's probability
        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] != TileState.COVERED:
                    continue

                raw_prob = raw_probabilities[row, col]
                if raw_prob < 0:  # Skip uncalculated probabilities
                    continue

                # Get context for this tile
                context_id = tile_contexts.get((row, col), "default")

                # Get prior distribution
                prior_dist = self._get_or_create_prior(context_id)

                # Calculate posterior using Bayesian updating
                posterior_prob, ci_lower, ci_upper = self._calculate_posterior(
                    raw_prob,
                    prior_dist
                )

                # Calculate confidence based on sample count and variance
                confidence = self._calculate_confidence(prior_dist, raw_prob)

                # Weight refinement by confidence
                refined_prob = self._weighted_average(
                    raw_prob,
                    posterior_prob,
                    confidence
                )

                # Update refined probabilities
                refined_probs[row, col] = refined_prob

                # Record refinement details
                refinement = ProbabilityRefinement(
                    position=(row, col),
                    raw_probability=raw_prob,
                    prior_probability=prior_dist.mean,
                    posterior_probability=posterior_prob,
                    credible_interval=(ci_lower, ci_upper),
                    confidence=confidence,
                    context_id=context_id
                )
                refinements.append(refinement)

        self.logger.debug(
            f"Refined {len(refinements)} probabilities "
            f"(avg confidence: {np.mean([r.confidence for r in refinements]):.2f})"
        )

        return refined_probs, refinements

    def _extract_tile_contexts(self, board: BoardState) -> Dict[Tuple[int, int], str]:
        """
        Extract context identifiers for all tiles.

        Context includes:
        - Number of neighboring constraints
        - Pattern matches from pattern engine
        - Local configuration

        Args:
            board: Board state

        Returns:
            Dictionary mapping positions to context IDs
        """
        contexts = {}

        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] != TileState.COVERED:
                    continue

                # Count neighboring constraints (numbered tiles)
                constraint_neighbors = 0
                for n_row, n_col in board.get_neighbors(row, col):
                    if board.states[n_row, n_col] == TileState.UNCOVERED:
                        if 0 < board.grid[n_row, n_col] <= 8:
                            constraint_neighbors += 1

                # Check pattern matches if pattern engine available
                pattern_context = "none"
                if self.pattern_engine:
                    matches = self.pattern_engine.match_known_patterns(board)
                    for match in matches:
                        if (row, col) in match.safe_tiles + match.mine_tiles:
                            pattern_context = match.pattern_type
                            break

                # Create context ID
                context_id = f"cn{constraint_neighbors}_pat{pattern_context}"
                contexts[(row, col)] = context_id

        return contexts

    def _get_or_create_prior(self, context_id: str) -> PriorDistribution:
        """
        Get or create prior distribution for context.

        Args:
            context_id: Context identifier

        Returns:
            Prior distribution
        """
        if context_id in self.priors:
            return self.priors[context_id]

        # Create default uniform prior (Beta(1, 1))
        prior = PriorDistribution(
            context_id=context_id,
            mean=self.default_prior_mean,
            variance=self.default_prior_variance,
            alpha=1.0,
            beta=1.0,
            sample_count=0,
            last_updated=datetime.now().isoformat()
        )

        self.priors[context_id] = prior
        return prior

    def _calculate_posterior(
        self,
        likelihood: float,
        prior: PriorDistribution
    ) -> Tuple[float, float, float]:
        """
        Calculate posterior probability using Bayesian updating.

        Uses Beta-Binomial conjugate prior for efficient computation.

        P(mine|data) = (likelihood × prior) / evidence

        For Beta(α, β) prior and observed likelihood p:
        - Posterior mean ≈ weighted average of prior and likelihood
        - Weight depends on prior sample count (α + β)

        Args:
            likelihood: Probability from CSP solver (evidence)
            prior: Prior distribution

        Returns:
            Tuple of (posterior_mean, ci_lower, ci_upper)
        """
        # Convert likelihood to pseudo-observations
        # Higher sample count = stronger prior
        prior_weight = prior.alpha + prior.beta

        # Bayesian update using conjugate prior
        # Treat likelihood as a single observation
        if likelihood > 0.5:
            # More likely to be a mine
            alpha_post = prior.alpha + likelihood
            beta_post = prior.beta + (1 - likelihood)
        else:
            # More likely to be safe
            alpha_post = prior.alpha + likelihood
            beta_post = prior.beta + (1 - likelihood)

        # Posterior mean of Beta distribution
        posterior_mean = alpha_post / (alpha_post + beta_post)

        # Calculate credible interval using Beta quantiles
        # For 95% CI, use 2.5% and 97.5% quantiles
        # Approximation using normal approximation for large α, β
        n = alpha_post + beta_post
        p = alpha_post / n
        variance = (alpha_post * beta_post) / (n * n * (n + 1))
        std_dev = np.sqrt(variance)

        # 95% credible interval (approximately)
        z_score = 1.96  # For 95% CI
        ci_lower = max(0.0, p - z_score * std_dev)
        ci_upper = min(1.0, p + z_score * std_dev)

        return posterior_mean, ci_lower, ci_upper

    def _calculate_confidence(
        self,
        prior: PriorDistribution,
        likelihood: float
    ) -> float:
        """
        Calculate confidence in the probability estimate.

        Confidence increases with:
        - More samples (higher prior.sample_count)
        - Lower variance (more consistent outcomes)
        - Agreement between prior and likelihood

        Args:
            prior: Prior distribution
            likelihood: Likelihood from CSP

        Returns:
            Confidence score (0-1)
        """
        # Component 1: Sample size confidence
        # Sigmoid function: confidence increases with samples
        sample_conf = min(1.0, prior.sample_count / 50.0)

        # Component 2: Variance confidence
        # Lower variance = higher confidence
        variance_conf = 1.0 - min(1.0, prior.variance / 0.25)

        # Component 3: Agreement confidence
        # Higher when prior and likelihood agree
        agreement = 1.0 - abs(prior.mean - likelihood)

        # Weighted combination
        confidence = (
            0.4 * sample_conf +
            0.3 * variance_conf +
            0.3 * agreement
        )

        return max(0.0, min(1.0, confidence))

    def _weighted_average(
        self,
        raw_prob: float,
        posterior_prob: float,
        confidence: float
    ) -> float:
        """
        Compute weighted average of raw and posterior probabilities.

        Smooth transition from raw to posterior as confidence increases.

        Args:
            raw_prob: Raw probability from CSP
            posterior_prob: Bayesian posterior
            confidence: Confidence in posterior (0-1)

        Returns:
            Weighted probability
        """
        # Weight by confidence with smoothing
        # Low confidence: mostly use raw probability
        # High confidence: mostly use posterior
        weight = confidence ** 2  # Square for smoother transition

        refined_prob = (1 - weight) * raw_prob + weight * posterior_prob

        # Ensure valid probability
        return max(0.0, min(1.0, refined_prob))

    def get_probability_confidence(
        self,
        position: Tuple[int, int],
        board: BoardState
    ) -> float:
        """
        Get confidence score for a specific tile's probability.

        This is an API method for querying confidence in probability estimates.

        Args:
            position: Tile position (row, col)
            board: Board state

        Returns:
            Confidence score (0-1)
        """
        row, col = position

        if not board.is_valid_position(row, col):
            return 0.0

        if board.states[row, col] != TileState.COVERED:
            return 1.0  # Perfect confidence for revealed tiles

        # Extract context
        tile_contexts = self._extract_tile_contexts(board)
        context_id = tile_contexts.get(position, "default")

        # Get prior
        prior = self._get_or_create_prior(context_id)

        # Calculate confidence (without likelihood since we don't have it here)
        sample_conf = min(1.0, prior.sample_count / 50.0)
        variance_conf = 1.0 - min(1.0, prior.variance / 0.25)

        confidence = 0.6 * sample_conf + 0.4 * variance_conf

        return max(0.0, min(1.0, confidence))

    def learn_from_outcome(
        self,
        board: BoardState,
        position: Tuple[int, int],
        predicted_probability: float,
        actual_is_mine: bool
    ) -> None:
        """
        Update learning from revealed tile outcome.

        This is an API method for online learning from game outcomes.

        Args:
            board: Board state at time of prediction
            position: Position of revealed tile
            predicted_probability: Probability that was predicted
            actual_is_mine: True if tile was a mine, False if safe
        """
        self.learning_updates += 1

        row, col = position

        # Extract context for this tile
        tile_contexts = self._extract_tile_contexts(board)
        context_id = tile_contexts.get(position, "default")

        # Create outcome record
        board_hash = self._hash_board_config(board)
        outcome = OutcomeRecord(
            position=position,
            predicted_probability=predicted_probability,
            actual_outcome=actual_is_mine,
            context_id=context_id,
            timestamp=datetime.now().isoformat(),
            board_config=board_hash
        )

        # Add to history
        self.outcome_history.append(outcome)

        # Update prior distribution for this context
        self._update_prior_from_outcome(context_id, actual_is_mine)

        # Update accuracy tracking
        error = abs(predicted_probability - (1.0 if actual_is_mine else 0.0))
        accuracy = 1.0 - error
        self.accuracy_history.append(accuracy)

        # Keep only recent accuracy history
        if len(self.accuracy_history) > 1000:
            self.accuracy_history = self.accuracy_history[-1000:]

        self.logger.debug(
            f"Learned from outcome: {position}, "
            f"predicted={predicted_probability:.2f}, "
            f"actual={'mine' if actual_is_mine else 'safe'}, "
            f"context={context_id}"
        )

    def _update_prior_from_outcome(
        self,
        context_id: str,
        is_mine: bool
    ) -> None:
        """
        Update prior distribution with new outcome using Bayesian updating.

        Args:
            context_id: Context identifier
            is_mine: Whether outcome was a mine
        """
        prior = self._get_or_create_prior(context_id)

        # Update Beta distribution parameters
        if is_mine:
            prior.alpha += 1.0
        else:
            prior.beta += 1.0

        prior.sample_count += 1

        # Update mean and variance
        n = prior.alpha + prior.beta
        prior.mean = prior.alpha / n
        prior.variance = (prior.alpha * prior.beta) / (n * n * (n + 1))

        prior.last_updated = datetime.now().isoformat()

        self.priors[context_id] = prior

    def _hash_board_config(self, board: BoardState) -> str:
        """
        Create hash of board configuration.

        Args:
            board: Board state

        Returns:
            Hash string
        """
        import hashlib

        # Create string representation of uncovered tiles
        config_str = f"{board.rows}x{board.cols}_"
        for row in range(board.rows):
            for col in range(board.cols):
                if board.states[row, col] == TileState.UNCOVERED:
                    config_str += f"{row},{col}:{board.grid[row, col]};"

        return hashlib.md5(config_str.encode()).hexdigest()[:12]

    def get_statistics(self) -> Dict:
        """
        Get engine statistics.

        Returns:
            Dictionary with statistics
        """
        avg_accuracy = (
            np.mean(self.accuracy_history)
            if self.accuracy_history else 0.0
        )

        # Calculate prior statistics
        prior_sample_counts = [p.sample_count for p in self.priors.values()]
        avg_prior_samples = (
            np.mean(prior_sample_counts)
            if prior_sample_counts else 0
        )

        mature_priors = sum(
            1 for p in self.priors.values()
            if p.sample_count >= self.min_samples_for_learning
        )

        stats = {
            'total_priors': len(self.priors),
            'mature_priors': mature_priors,
            'avg_prior_samples': avg_prior_samples,
            'refinement_count': self.refinement_count,
            'learning_updates': self.learning_updates,
            'outcome_history_size': len(self.outcome_history),
            'avg_prediction_accuracy': avg_accuracy,
            'recent_accuracy': (
                np.mean(self.accuracy_history[-100:])
                if len(self.accuracy_history) >= 100 else avg_accuracy
            )
        }

        return stats

    def get_prior_summary(self, context_id: str) -> Optional[Dict]:
        """
        Get summary of prior distribution for context.

        Args:
            context_id: Context identifier

        Returns:
            Dictionary with prior information or None
        """
        if context_id not in self.priors:
            return None

        prior = self.priors[context_id]

        return {
            'context_id': prior.context_id,
            'mean': prior.mean,
            'variance': prior.variance,
            'alpha': prior.alpha,
            'beta': prior.beta,
            'sample_count': prior.sample_count,
            'last_updated': prior.last_updated,
            'confidence': min(1.0, prior.sample_count / 50.0)
        }

    def export_priors(self, output_file: Path) -> bool:
        """
        Export learned priors to file.

        Args:
            output_file: Output file path

        Returns:
            True if successful
        """
        try:
            export_data = {
                'schema_version': '1.0',
                'export_date': datetime.now().isoformat(),
                'total_priors': len(self.priors),
                'priors': {
                    k: {
                        'context_id': v.context_id,
                        'mean': v.mean,
                        'variance': v.variance,
                        'alpha': v.alpha,
                        'beta': v.beta,
                        'sample_count': v.sample_count,
                        'last_updated': v.last_updated
                    }
                    for k, v in self.priors.items()
                }
            }

            with open(output_file, 'w') as f:
                json.dump(export_data, f, indent=2)

            self.logger.info(f"Exported {len(self.priors)} priors to {output_file}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export priors: {e}", exc_info=True)
            return False


# Inline tests
if __name__ == "__main__":
    import tempfile
    import shutil

    # Configure logging
    logging.basicConfig(level=logging.INFO)

    print("Bayesian Probability Engine - Tests")
    print("=" * 60)

    # Create temporary directory
    temp_dir = tempfile.mkdtemp()
    print(f"\nUsing temporary directory: {temp_dir}")

    try:
        # Test 1: Initialization
        print("\nTest 1: Initialization")
        engine = BayesianProbabilityEngine(storage_dir=temp_dir)
        print(f"Engine initialized with {len(engine.priors)} priors")

        # Test 2: Prior creation
        print("\nTest 2: Prior Creation")
        prior = engine._get_or_create_prior("test_context")
        print(f"Created prior: mean={prior.mean:.2f}, variance={prior.variance:.2f}")
        assert prior.mean == 0.5
        assert prior.alpha == 1.0
        assert prior.beta == 1.0

        # Test 3: Posterior calculation
        print("\nTest 3: Bayesian Posterior Calculation")
        likelihood = 0.7
        posterior, ci_low, ci_high = engine._calculate_posterior(likelihood, prior)
        print(f"Likelihood: {likelihood:.2f}")
        print(f"Posterior: {posterior:.2f}")
        print(f"95% CI: [{ci_low:.2f}, {ci_high:.2f}]")
        assert 0.0 <= posterior <= 1.0
        assert ci_low < posterior < ci_high

        # Test 4: Learning from outcomes
        print("\nTest 4: Learning from Outcomes")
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
            print(f"Updated prior mean: {updated_prior.mean:.2f}")
            print(f"Samples: {updated_prior.sample_count}")
            assert updated_prior.sample_count == 10

        # Test 5: Probability refinement
        print("\nTest 5: Probability Refinement")
        raw_probs = np.full((10, 10), 0.5)
        raw_probs[5, 6] = 0.7

        refined_probs, refinements = engine.refine_probabilities(board, raw_probs)
        print(f"Refined {len(refinements)} probabilities")
        if refinements:
            ref = refinements[0]
            print(f"Sample refinement: raw={ref.raw_probability:.2f}, "
                  f"posterior={ref.posterior_probability:.2f}, "
                  f"confidence={ref.confidence:.2f}")

        # Test 6: Statistics
        print("\nTest 6: Statistics")
        stats = engine.get_statistics()
        print(f"Total priors: {stats['total_priors']}")
        print(f"Learning updates: {stats['learning_updates']}")
        print(f"Avg accuracy: {stats['avg_prediction_accuracy']:.2%}")

        # Test 7: Save and load
        print("\nTest 7: Save and Load")
        save_success = engine.save_to_disk()
        print(f"Save successful: {save_success}")

        engine2 = BayesianProbabilityEngine(storage_dir=temp_dir)
        load_success = engine2.load_from_disk()
        print(f"Load successful: {load_success}")
        print(f"Loaded {len(engine2.priors)} priors")
        print(f"Loaded {len(engine2.outcome_history)} outcomes")

        print("\nAll tests passed successfully!")

    finally:
        # Cleanup
        shutil.rmtree(temp_dir)
        print(f"\nCleaned up temporary directory")
