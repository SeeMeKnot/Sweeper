# Bayesian Probability Engine - Mathematical Framework

## Overview

The Bayesian Probability Engine refines raw probability estimates from Constraint Satisfaction Problem (CSP) solvers using Bayesian inference and historical learning. This document explains the mathematical foundation and implementation details.

---

## Table of Contents

1. [Core Concepts](#core-concepts)
2. [Mathematical Framework](#mathematical-framework)
3. [Prior Distribution Learning](#prior-distribution-learning)
4. [Posterior Calculation](#posterior-calculation)
5. [Confidence Estimation](#confidence-estimation)
6. [Probability Refinement](#probability-refinement)
7. [Statistical Validation](#statistical-validation)

---

## Core Concepts

### Problem Statement

Given:
- A board state with partial information
- Raw probabilities P(mine|constraints) from CSP solver
- Historical outcome data from previous games

Goal:
- Refine probabilities using Bayesian inference
- Provide confidence intervals for estimates
- Learn from outcomes to improve future predictions

### Key Innovation

Traditional CSP solvers treat each board independently. Our Bayesian approach:
1. **Learns patterns** from historical data
2. **Incorporates context** (neighboring constraints, board configuration)
3. **Provides confidence** scores based on data quality
4. **Adapts continuously** as more outcomes are observed

---

## Mathematical Framework

### Bayes' Theorem

The foundation of our approach is Bayes' theorem:

```
P(mine|constraints, context) = P(constraints|mine) × P(mine|context) / P(constraints)
```

Where:
- **P(mine|context)**: Prior probability from historical patterns
- **P(constraints|mine)**: Likelihood from CSP solver
- **P(constraints)**: Evidence (normalizing constant)
- **P(mine|constraints, context)**: Posterior probability (our refined estimate)

### Components

#### 1. Prior Distribution: P(mine|context)

Learned from historical data, representing base rates for different contexts.

**Context Definition:**
```python
context = {
    'constraint_neighbors': count of neighboring numbered tiles,
    'pattern_type': matched pattern from pattern engine,
    'board_config': hash of board configuration
}
```

#### 2. Likelihood: P(constraints|mine)

Provided by the CSP solver as raw probability estimates.

#### 3. Posterior: P(mine|constraints, context)

Our refined probability estimate combining prior knowledge with current evidence.

---

## Prior Distribution Learning

### Beta-Binomial Conjugate Prior

We use the Beta distribution as our prior because:
1. Natural for modeling probabilities (support on [0, 1])
2. Conjugate to Binomial likelihood (closed-form posterior)
3. Flexible (can represent various beliefs)
4. Interpretable parameters

### Beta Distribution

```
Beta(α, β) with PDF:
f(p; α, β) = [Γ(α+β) / (Γ(α)Γ(β))] × p^(α-1) × (1-p)^(β-1)
```

**Parameters:**
- α (alpha): "success" parameter (mines observed)
- β (beta): "failure" parameter (safe tiles observed)

**Properties:**
- Mean: μ = α / (α + β)
- Variance: σ² = (αβ) / [(α+β)²(α+β+1)]
- Mode: (α-1) / (α+β-2) for α, β > 1

### Initial Prior

**Uniform (uninformative):**
```python
Beta(1, 1)  # Uniform distribution on [0, 1]
mean = 0.5
variance = 1/12 ≈ 0.0833
```

### Updating Priors

After observing outcome y (1 = mine, 0 = safe):

```
Prior:     Beta(α, β)
Outcome:   y
Posterior: Beta(α + y, β + (1-y))
```

**Example:**
```python
# Start: Beta(1, 1) - uniform
# Observe mine: Beta(2, 1) - mean = 0.67
# Observe safe: Beta(2, 2) - mean = 0.50
# Observe mine: Beta(3, 2) - mean = 0.60
```

### Implementation

```python
def _update_prior_from_outcome(self, context_id: str, is_mine: bool) -> None:
    prior = self._get_or_create_prior(context_id)

    if is_mine:
        prior.alpha += 1.0
    else:
        prior.beta += 1.0

    prior.sample_count += 1

    # Update statistics
    n = prior.alpha + prior.beta
    prior.mean = prior.alpha / n
    prior.variance = (prior.alpha * prior.beta) / (n * n * (n + 1))
```

---

## Posterior Calculation

### Bayesian Updating

Given:
- Prior: Beta(α₀, β₀)
- Likelihood: p (from CSP solver)

We treat the likelihood as a pseudo-observation and update:

```python
# Weight likelihood as a fractional observation
if p > 0.5:  # More likely mine
    α_post = α₀ + p
    β_post = β₀ + (1 - p)
else:  # More likely safe
    α_post = α₀ + p
    β_post = β₀ + (1 - p)

# Posterior mean
posterior_mean = α_post / (α_post + β_post)
```

### Mathematical Justification

This approach is equivalent to:
1. **Weighted average** of prior and likelihood
2. Weight determined by **prior strength** (α₀ + β₀)
3. **Asymptotic consistency**: as data grows, posterior → truth

### Properties

**Prior Strength:**
- Weak prior (α₀ + β₀ small): posterior ≈ likelihood
- Strong prior (α₀ + β₀ large): posterior ≈ prior mean
- As samples increase, prior dominates less

**Example:**
```
Prior:      Beta(10, 10) - mean = 0.5, strength = 20
Likelihood: p = 0.8
Posterior:  ≈ (20×0.5 + 1×0.8) / 21 ≈ 0.52

Prior:      Beta(1, 1) - mean = 0.5, strength = 2
Likelihood: p = 0.8
Posterior:  ≈ (2×0.5 + 1×0.8) / 3 ≈ 0.6
```

---

## Confidence Estimation

### Credible Intervals

A 95% credible interval for probability p given Beta(α, β):

**Exact (using Beta quantiles):**
```
CI = [F^(-1)(0.025), F^(-1)(0.975)]
```
where F is the Beta CDF.

**Normal Approximation (for large α, β):**
```
n = α + β
p̂ = α / n
σ = sqrt[(αβ) / (n²(n+1))]

CI ≈ [p̂ - 1.96σ, p̂ + 1.96σ]
```

### Implementation

```python
def _calculate_posterior(
    self,
    likelihood: float,
    prior: PriorDistribution
) -> Tuple[float, float, float]:
    # Update parameters
    if likelihood > 0.5:
        alpha_post = prior.alpha + likelihood
        beta_post = prior.beta + (1 - likelihood)
    else:
        alpha_post = prior.alpha + likelihood
        beta_post = prior.beta + (1 - likelihood)

    # Posterior mean
    posterior_mean = alpha_post / (alpha_post + beta_post)

    # 95% credible interval (normal approximation)
    n = alpha_post + beta_post
    variance = (alpha_post * beta_post) / (n * n * (n + 1))
    std_dev = np.sqrt(variance)

    z = 1.96  # 95% CI
    ci_lower = max(0.0, posterior_mean - z * std_dev)
    ci_upper = min(1.0, posterior_mean + z * std_dev)

    return posterior_mean, ci_lower, ci_upper
```

### Confidence Score

We define confidence as a combination of:

1. **Sample size confidence** (more data = higher confidence)
2. **Variance confidence** (lower variance = higher confidence)
3. **Agreement confidence** (prior-likelihood agreement = higher confidence)

```python
def _calculate_confidence(
    self,
    prior: PriorDistribution,
    likelihood: float
) -> float:
    # Sample size component (sigmoid)
    sample_conf = min(1.0, prior.sample_count / 50.0)

    # Variance component (inverse)
    variance_conf = 1.0 - min(1.0, prior.variance / 0.25)

    # Agreement component
    agreement = 1.0 - abs(prior.mean - likelihood)

    # Weighted combination
    confidence = (
        0.4 * sample_conf +
        0.3 * variance_conf +
        0.3 * agreement
    )

    return max(0.0, min(1.0, confidence))
```

**Interpretation:**
- confidence = 0.0: No trust in estimate (use raw CSP)
- confidence = 0.5: Moderate trust (balance prior and CSP)
- confidence = 1.0: High trust (strong prior evidence)

---

## Probability Refinement

### Weighted Average

Final refined probability combines CSP and Bayesian posterior:

```
P_refined = (1 - w) × P_csp + w × P_posterior
```

Where weight w = confidence²

**Rationale:**
- Squaring confidence creates smoother transition
- Low confidence: mostly use CSP (w ≈ 0)
- High confidence: mostly use posterior (w ≈ 1)

### Implementation

```python
def _weighted_average(
    self,
    raw_prob: float,
    posterior_prob: float,
    confidence: float
) -> float:
    # Square confidence for smoother weighting
    weight = confidence ** 2

    refined_prob = (1 - weight) * raw_prob + weight * posterior_prob

    return max(0.0, min(1.0, refined_prob))
```

### Example Scenarios

**Scenario 1: New context (low confidence)**
```
raw_prob = 0.7 (CSP)
posterior = 0.5 (uniform prior)
confidence = 0.2
weight = 0.04

refined = 0.96 × 0.7 + 0.04 × 0.5 = 0.692
```
Result: Mostly trust CSP

**Scenario 2: Learned context (high confidence)**
```
raw_prob = 0.7 (CSP)
posterior = 0.4 (learned prior says safer)
confidence = 0.9
weight = 0.81

refined = 0.19 × 0.7 + 0.81 × 0.4 = 0.457
```
Result: Mostly trust learned prior (significant correction)

---

## Statistical Validation

### Accuracy Metrics

Track prediction accuracy over time:

```python
# For each revealed tile
error = abs(predicted_prob - actual_outcome)
accuracy = 1.0 - error

# Rolling average
avg_accuracy = mean(last_N_accuracies)
```

### Calibration

Good probabilities should be **well-calibrated**:
- Among tiles predicted at 70%, approximately 70% should be mines
- Calibration plot: predicted prob vs observed frequency

### Implementation

```python
def learn_from_outcome(
    self,
    board: BoardState,
    position: Tuple[int, int],
    predicted_probability: float,
    actual_is_mine: bool
) -> None:
    # Calculate error
    error = abs(predicted_probability - (1.0 if actual_is_mine else 0.0))
    accuracy = 1.0 - error

    # Update accuracy history
    self.accuracy_history.append(accuracy)

    # Update prior for this context
    self._update_prior_from_outcome(context_id, actual_is_mine)
```

### Evaluation Metrics

**Brier Score** (lower is better):
```
Brier = mean((predicted - actual)²)
```

**Log Loss** (lower is better):
```
LogLoss = -mean(actual×log(predicted) + (1-actual)×log(1-predicted))
```

---

## Advantages Over Pure CSP

### 1. Pattern Learning
- CSP: Each board independent
- Bayesian: Learns recurring patterns

### 2. Context Awareness
- CSP: Only uses current constraints
- Bayesian: Incorporates board configuration context

### 3. Confidence Quantification
- CSP: No confidence measure
- Bayesian: Credible intervals and confidence scores

### 4. Adaptive Refinement
- CSP: Static approach
- Bayesian: Improves with experience

### 5. Robustness
- CSP: Can be overconfident
- Bayesian: Smooths extreme estimates with priors

---

## Theoretical Guarantees

### Consistency
As n → ∞, posterior converges to true probability (under standard assumptions)

### Optimality
Bayesian approach is optimal under squared error loss for well-specified models

### Convergence Rate
With Beta-Binomial model: O(1/√n) convergence rate

---

## Practical Considerations

### Hyperparameters

```python
min_samples_for_learning = 5     # Minimum data to trust prior
credible_interval_alpha = 0.05   # 95% CI
learning_rate = 0.1              # For exponential moving average
max_history_size = 10000         # Limit memory usage
```

### Computational Complexity

- Prior lookup: O(1)
- Posterior calculation: O(1)
- Context extraction: O(neighbors)
- Overall: O(n) for n covered tiles

Very efficient - adds minimal overhead to CSP solver.

---

## References

### Bayesian Statistics
- Gelman et al., "Bayesian Data Analysis", 3rd ed.
- Robert, "The Bayesian Choice", 2nd ed.

### Beta-Binomial Model
- Bishop, "Pattern Recognition and Machine Learning"
- Murphy, "Machine Learning: A Probabilistic Perspective"

### Conjugate Priors
- Fink, "A Compendium of Conjugate Priors"

---

## Summary

The Bayesian Probability Engine implements a principled statistical framework for probability refinement:

1. **Prior Learning**: Beta-Binomial model learns from historical outcomes
2. **Bayesian Updating**: Combines learned priors with CSP likelihoods
3. **Confidence Scoring**: Quantifies uncertainty based on data quality
4. **Adaptive Refinement**: Weights by confidence for smooth transition
5. **Statistical Validation**: Tracks accuracy and calibration

Result: More accurate, confident, and interpretable probability estimates that improve with experience.
