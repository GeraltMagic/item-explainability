"""Explainability layer for item loyalty and substitution metrics."""

from item_explainability.loyalty import explain_loyalty_score, explain_loyalty_scores
from item_explainability.substitution import explain_substitution_score, explain_substitution_scores
from item_explainability.counterfactual import (
    loyalty_counterfactual,
    substitution_counterfactual,
)

__all__ = [
    "explain_loyalty_score",
    "explain_loyalty_scores",
    "explain_substitution_score",
    "explain_substitution_scores",
    "loyalty_counterfactual",
    "substitution_counterfactual",
]
