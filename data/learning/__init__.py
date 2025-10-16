"""
learning module - Machine learning components for Minesweeper solver.
"""

import logging

__version__ = '1.0.0'
__schema_version__ = '2.0'

logger = logging.getLogger(__name__)

try:
    from learning.knowledge_base import (
        KnowledgeBase,
        LearnedPattern,
        ConstraintWeights,
        LearningStatistics
    )
    from learning.pattern_engine import (
        PatternRecognitionEngine,
        Pattern,
        PatternMatch
    )
    from learning.probability_engine import (
        BayesianProbabilityEngine,
        PriorDistribution,
        ProbabilityRefinement,
        OutcomeRecord
    )
    _components_available = True
except ImportError as e:
    logger.warning(f'Failed to import: {e}')
    _components_available = False

__all__ = [
    'KnowledgeBase',
    'LearnedPattern',
    'ConstraintWeights',
    'LearningStatistics',
    'PatternRecognitionEngine',
    'Pattern',
    'PatternMatch',
    'BayesianProbabilityEngine',
    'PriorDistribution',
    'ProbabilityRefinement',
    'OutcomeRecord',
    'get_version',
    'get_schema_version',
    'is_available',
]

def get_version():
    return __version__

def get_schema_version():
    return __schema_version__

def is_available():
    return _components_available

logger.info(f'Learning module loaded v{__version__}')
