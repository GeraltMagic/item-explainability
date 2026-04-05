"""
Explainability for the Competitive Loyalty Score (CLS)
======================================================

Produces structured explanations for loyalty scores, including:
- Component contribution breakdown (faithful decomposition)
- Plain-language narratives for non-technical users
- Decision-context framing (percentiles, tags)

The CLS formula is:

    score = (w₁ × excess_loyalty + w₂ × repeat_intensity) × recency × confidence

Decomposition approach:
    The additive core (w₁·excess + w₂·intensity) represents the "potential"
    loyalty.  The multiplicative gates (recency, confidence) discount it.
    We show both the contribution of each additive component and the
    discount applied by each gate, so the breakdown is faithful — all
    pieces combine to reproduce the exact final score.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class LoyaltyExplanation:
    """Structured explanation for a single loyalty score."""

    # --- Identity ---
    customer_id: str
    item_id: str
    category: str

    # --- Final score ---
    score: float

    # --- Additive core breakdown ---
    # These represent the weighted contribution before multiplicative gates.
    # excess_contribution + intensity_contribution = blend_score
    excess_contribution: float    # w_excess × excess_loyalty
    intensity_contribution: float  # w_intensity × repeat_intensity
    blend_score: float             # sum of above ("potential" loyalty)

    # --- Multiplicative gates ---
    # blend_score × recency_multiplier × confidence_multiplier = score
    recency_multiplier: float
    confidence_multiplier: float

    # --- Raw component values (for detailed inspection) ---
    excess_loyalty: float
    repeat_intensity: float
    recency: float
    confidence: float
    n_purchases: int

    # --- Context ---
    category_percentile: float  # 0-100, where 100 = highest loyalty
    narrative: str              # One-sentence plain-language explanation
    tags: list[str] = field(default_factory=list)  # Actionable decision tags


def explain_loyalty_score(
    row: dict | pd.Series,
    all_scores: pd.DataFrame,
    w_excess: float = 0.6,
    w_intensity: float = 0.4,
) -> LoyaltyExplanation:
    """Generate an explanation for a single loyalty score row.

    Parameters
    ----------
    row : dict or Series
        A single row from the output of ``compute_loyalty_scores()``.
        Must contain: customer_id, item_id, category, n_purchases,
        excess_loyalty, repeat_intensity, recency, confidence, loyalty_score.
    all_scores : DataFrame
        The full scores DataFrame, used for percentile computation.
    w_excess, w_intensity : float
        Weights used in the loyalty formula (must match the config used).

    Returns
    -------
    LoyaltyExplanation
    """
    if isinstance(row, pd.Series):
        row = row.to_dict()

    score = float(row["loyalty_score"])
    excess = float(row["excess_loyalty"])
    intensity = float(row["repeat_intensity"])
    recency = float(row["recency"])
    confidence = float(row["confidence"])
    n_purchases = int(row["n_purchases"])
    customer_id = str(row["customer_id"])
    item_id = str(row["item_id"])
    category = str(row["category"])

    # --- Additive core ---
    excess_contrib = w_excess * excess
    intensity_contrib = w_intensity * intensity
    blend = excess_contrib + intensity_contrib

    # --- Percentile within category ---
    cat_scores = all_scores[all_scores["category"] == category]["loyalty_score"]
    if len(cat_scores) > 0:
        percentile = float((cat_scores < score).sum() / len(cat_scores) * 100)
    else:
        percentile = 50.0

    # --- Narrative ---
    narrative = _build_loyalty_narrative(
        customer_id, item_id, category, score, excess, intensity,
        recency, confidence, n_purchases, percentile,
    )

    # --- Decision tags ---
    tags = _build_loyalty_tags(score, excess, intensity, recency, confidence,
                               n_purchases, percentile)

    return LoyaltyExplanation(
        customer_id=customer_id,
        item_id=item_id,
        category=category,
        score=score,
        excess_contribution=round(excess_contrib, 4),
        intensity_contribution=round(intensity_contrib, 4),
        blend_score=round(blend, 4),
        recency_multiplier=recency,
        confidence_multiplier=confidence,
        excess_loyalty=excess,
        repeat_intensity=intensity,
        recency=recency,
        confidence=confidence,
        n_purchases=n_purchases,
        category_percentile=round(percentile, 1),
        narrative=narrative,
        tags=tags,
    )


def explain_loyalty_scores(
    scores: pd.DataFrame,
    w_excess: float = 0.6,
    w_intensity: float = 0.4,
) -> list[LoyaltyExplanation]:
    """Generate explanations for all rows in a loyalty scores DataFrame.

    Parameters
    ----------
    scores : DataFrame
        Output of ``compute_loyalty_scores()``.
    w_excess, w_intensity : float
        Weights used in the loyalty formula.

    Returns
    -------
    list of LoyaltyExplanation
    """
    explanations = []
    for _, row in scores.iterrows():
        explanations.append(
            explain_loyalty_score(row, scores, w_excess, w_intensity)
        )
    return explanations


# ---------------------------------------------------------------------------
# Narrative generation
# ---------------------------------------------------------------------------

def _build_loyalty_narrative(
    customer_id: str,
    item_id: str,
    category: str,
    score: float,
    excess: float,
    intensity: float,
    recency: float,
    confidence: float,
    n_purchases: int,
    percentile: float,
) -> str:
    """Build a one-sentence narrative explaining why the score is what it is.

    Strategy: identify the dominant driver (highest contributor to the score)
    and the main limiter (lowest multiplicative gate), then compose a sentence
    that highlights both.
    """
    # Identify the dominant additive driver
    if excess > intensity:
        driver = f"buys {item_id} significantly more than the average {category} buyer"
    elif intensity > excess:
        driver = f"has repurchased {item_id} {n_purchases} times, well above the category norm"
    else:
        driver = f"both buys {item_id} more than average and repurchases frequently"

    # Identify the main limiter (if any)
    limiters = []
    if recency < 0.5:
        limiters.append("hasn't purchased recently")
    if confidence < 0.7:
        limiters.append(f"has only {n_purchases} purchase{'s' if n_purchases != 1 else ''}")

    # Score-level framing
    if score >= 0.7:
        level = "highly loyal"
    elif score >= 0.4:
        level = "moderately loyal"
    elif score >= 0.15:
        level = "weakly loyal"
    else:
        level = "not significantly loyal"

    # Compose
    sentence = f"{customer_id} is {level} to {item_id} ({score:.2f})"

    if score < 0.01:
        sentence += " — insufficient purchase evidence in this category."
    elif limiters:
        sentence += f" — {driver}, but {' and '.join(limiters)}."
    else:
        sentence += f" — {driver}."

    return sentence


# ---------------------------------------------------------------------------
# Decision tags
# ---------------------------------------------------------------------------

def _build_loyalty_tags(
    score: float,
    excess: float,
    intensity: float,
    recency: float,
    confidence: float,
    n_purchases: int,
    percentile: float,
) -> list[str]:
    """Generate actionable decision tags based on score components."""
    tags = []

    # Loyalty tier
    if percentile >= 90:
        tags.append("top_10pct")
    elif percentile >= 75:
        tags.append("top_25pct")

    # Behavioral patterns
    if excess >= 0.7 and intensity >= 0.7:
        tags.append("brand_champion")
    elif excess >= 0.5 and recency < 0.3:
        tags.append("lapsed_loyalist")
    elif intensity >= 0.7 and excess < 0.3:
        tags.append("habitual_buyer")
    elif excess >= 0.5 and confidence < 0.6:
        tags.append("promising_trial")

    # Risk signals
    if recency < 0.3 and score > 0.1:
        tags.append("at_risk_churn")
    if n_purchases == 1:
        tags.append("single_purchase")

    # Opportunity signals
    if score >= 0.6:
        tags.append("retention_priority")
    if excess >= 0.6 and n_purchases >= 5:
        tags.append("ambassador_candidate")

    return tags
