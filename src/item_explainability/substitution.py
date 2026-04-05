"""
Explainability for the Composite Substitution Score (CSS)
=========================================================

Produces structured explanations for substitution scores, including:
- Component contribution breakdown (faithful decomposition)
- Plain-language narratives for non-technical users
- Decision-context framing (percentiles, tags)

The CSS formula is:

    css = (w₁ × norm_sds + w₂ × tei_directed) × cat_proximity × confidence

Decomposition approach:
    Same as loyalty: the additive core (w₁·sds + w₂·tei) represents the
    "substitution signal", and the multiplicative gates (proximity,
    confidence) discount it.  We also explain the substitution type
    classification and the asymmetry between the A→B and B→A directions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class SubstitutionExplanation:
    """Structured explanation for a single substitution score."""

    # --- Identity ---
    item_a: str
    item_b: str
    category: str

    # --- Final score ---
    score: float

    # --- Additive core breakdown ---
    switching_contribution: float    # w_switching × norm_sds
    exclusivity_contribution: float  # w_exclusivity × tei_directed
    blend_score: float               # sum of above ("substitution signal")

    # --- Multiplicative gates ---
    proximity_multiplier: float
    confidence_multiplier: float

    # --- Raw component values ---
    sds: float
    norm_sds: float
    tei_symmetric: float
    tei_directed: float
    confidence: float
    n_shared_customers: int
    substitution_type: str

    # --- Reverse direction (for asymmetry context) ---
    reverse_score: float | None  # CSS(B→A), if available

    # --- Context ---
    category_percentile: float  # 0-100, where 100 = strongest substitution
    narrative: str
    tags: list[str] = field(default_factory=list)


def explain_substitution_score(
    row: dict | pd.Series,
    all_scores: pd.DataFrame,
    w_switching: float = 0.6,
    w_exclusivity: float = 0.4,
) -> SubstitutionExplanation:
    """Generate an explanation for a single substitution score row.

    Parameters
    ----------
    row : dict or Series
        A single row from the output of ``compute_substitution_scores()``.
    all_scores : DataFrame
        The full scores DataFrame, used for percentile and reverse lookup.
    w_switching, w_exclusivity : float
        Weights used in the CSS formula.

    Returns
    -------
    SubstitutionExplanation
    """
    if isinstance(row, pd.Series):
        row = row.to_dict()

    score = float(row["css"])
    sds = float(row["sds"])
    norm_sds = float(row["norm_sds"])
    tei_sym = float(row["tei_symmetric"])
    tei_dir = float(row["tei_directed"])
    confidence = float(row["confidence"])
    n_shared = int(row["n_shared_customers"])
    sub_type = str(row["substitution_type"])
    item_a = str(row["item_a"])
    item_b = str(row["item_b"])
    category = str(row["category"])

    # --- Additive core ---
    switching_contrib = w_switching * norm_sds
    exclusivity_contrib = w_exclusivity * tei_dir
    blend = switching_contrib + exclusivity_contrib

    # Category proximity (inferred from score: css / (blend × confidence))
    if blend > 0 and confidence > 0:
        proximity = score / (blend * confidence) if blend * confidence > 0 else 1.0
        proximity = min(1.0, max(0.0, proximity))
    else:
        proximity = 1.0

    # --- Reverse direction lookup ---
    reverse_rows = all_scores[
        (all_scores["item_a"] == item_b) & (all_scores["item_b"] == item_a)
    ]
    reverse_score = float(reverse_rows.iloc[0]["css"]) if len(reverse_rows) > 0 else None

    # --- Percentile within category ---
    cat_scores = all_scores[all_scores["category"] == category]["css"]
    if len(cat_scores) > 0:
        percentile = float((cat_scores < score).sum() / len(cat_scores) * 100)
    else:
        percentile = 50.0

    # --- Narrative ---
    narrative = _build_substitution_narrative(
        item_a, item_b, category, score, sds, tei_dir, confidence,
        n_shared, sub_type, reverse_score, percentile,
    )

    # --- Decision tags ---
    tags = _build_substitution_tags(
        score, sds, tei_dir, confidence, n_shared, sub_type,
        reverse_score, percentile,
    )

    return SubstitutionExplanation(
        item_a=item_a,
        item_b=item_b,
        category=category,
        score=score,
        switching_contribution=round(switching_contrib, 4),
        exclusivity_contribution=round(exclusivity_contrib, 4),
        blend_score=round(blend, 4),
        proximity_multiplier=round(proximity, 4),
        confidence_multiplier=confidence,
        sds=sds,
        norm_sds=norm_sds,
        tei_symmetric=tei_sym,
        tei_directed=tei_dir,
        confidence=confidence,
        n_shared_customers=n_shared,
        substitution_type=sub_type,
        reverse_score=reverse_score,
        category_percentile=round(percentile, 1),
        narrative=narrative,
        tags=tags,
    )


def explain_substitution_scores(
    scores: pd.DataFrame,
    w_switching: float = 0.6,
    w_exclusivity: float = 0.4,
) -> list[SubstitutionExplanation]:
    """Generate explanations for all rows in a substitution scores DataFrame.

    Parameters
    ----------
    scores : DataFrame
        Output of ``compute_substitution_scores()``.
    w_switching, w_exclusivity : float
        Weights used in the CSS formula.

    Returns
    -------
    list of SubstitutionExplanation
    """
    explanations = []
    for _, row in scores.iterrows():
        explanations.append(
            explain_substitution_score(row, scores, w_switching, w_exclusivity)
        )
    return explanations


# ---------------------------------------------------------------------------
# Narrative generation
# ---------------------------------------------------------------------------

_TYPE_DESCRIPTIONS = {
    "direct": "a direct competitor of",
    "trade_up": "a trade-up from",
    "trade_down": "a trade-down from",
    "functional": "a functional alternative to",
    "weak": "a weak substitute for",
}


def _build_substitution_narrative(
    item_a: str,
    item_b: str,
    category: str,
    score: float,
    sds: float,
    tei_dir: float,
    confidence: float,
    n_shared: int,
    sub_type: str,
    reverse_score: float | None,
    percentile: float,
) -> str:
    """Build a one-sentence narrative explaining the substitution relationship.

    Strategy: lead with the relationship type, then explain the dominant
    signal (switching vs exclusivity), and add asymmetry context if relevant.
    """
    type_desc = _TYPE_DESCRIPTIONS.get(sub_type, "related to")

    if score < 0.05:
        return (
            f"{item_b} shows no meaningful substitution signal for {item_a} "
            f"— too few shared customers or switching events."
        )

    # Identify dominant signal
    if sds > tei_dir * 1.5:
        signal = (
            f"driven primarily by switching behavior "
            f"({sds:.0%} of {item_a} exiters switched to {item_b})"
        )
    elif tei_dir > sds * 1.5:
        signal = (
            f"driven primarily by temporal exclusivity "
            f"(customers buy one or the other, rarely both at the same time)"
        )
    else:
        signal = "supported by both switching behavior and temporal exclusivity"

    # Score-level framing
    if score >= 0.6:
        strength = "strong"
    elif score >= 0.3:
        strength = "moderate"
    else:
        strength = "weak"

    sentence = (
        f"{item_b} is {type_desc} {item_a} "
        f"with {strength} substitutability ({score:.2f}), {signal}."
    )

    # Asymmetry context
    if reverse_score is not None and abs(score - reverse_score) > 0.1:
        if score > reverse_score:
            sentence += (
                f" Note: substitution is stronger in this direction "
                f"({item_a}→{item_b}: {score:.2f} vs "
                f"{item_b}→{item_a}: {reverse_score:.2f})."
            )
        else:
            sentence += (
                f" Note: the reverse direction is stronger "
                f"({item_b}→{item_a}: {reverse_score:.2f} vs "
                f"{item_a}→{item_b}: {score:.2f})."
            )

    return sentence


# ---------------------------------------------------------------------------
# Decision tags
# ---------------------------------------------------------------------------

def _build_substitution_tags(
    score: float,
    sds: float,
    tei_dir: float,
    confidence: float,
    n_shared: int,
    sub_type: str,
    reverse_score: float | None,
    percentile: float,
) -> list[str]:
    """Generate actionable decision tags for substitution pairs."""
    tags = []

    # Strength tier
    if percentile >= 90:
        tags.append("top_10pct")
    elif percentile >= 75:
        tags.append("top_25pct")

    # Substitution type tag
    if sub_type != "weak":
        tags.append(sub_type)

    # Confidence signals
    if confidence < 0.6:
        tags.append("low_confidence")
    if n_shared < 3:
        tags.append("sparse_evidence")

    # Actionable patterns
    if score >= 0.5 and sub_type == "direct":
        tags.append("delist_candidate_pair")
    if sub_type in ("trade_up", "trade_down") and score >= 0.3:
        tags.append("upsell_opportunity")
    if score >= 0.4:
        tags.append("oos_fallback")  # Good out-of-stock recommendation

    # Asymmetry signal
    if reverse_score is not None:
        if score > 0.1 and reverse_score < 0.05:
            tags.append("one_way_substitution")
        elif score > 0 and reverse_score > 0:
            ratio = min(score, reverse_score) / max(score, reverse_score)
            if ratio > 0.7:
                tags.append("symmetric_pair")

    return tags
