"""
Single Actionable Counterfactual
=================================

For each score, identifies the single component change that would produce
the largest improvement in the final score, expressed in business language.

Approach:
    For each component (both additive and multiplicative), compute the
    score that *would* result if that component were at a target value
    (its category 75th percentile).  The component producing the largest
    lift is selected as the counterfactual.

    The counterfactual is then translated from raw component values into
    business-friendly language:
    - recency 0.15 → 0.95 becomes "purchase within the next 30 days"
    - excess_loyalty 0.25 → 0.60 becomes "increase share of coffee purchases
      to BrandA from 25% to 60%"
    - confidence 0.50 → 0.83 becomes "make 4 more purchases"

Key design choices:
    - Target = 75th percentile (not max) to keep counterfactuals realistic
    - Only suggest improvements the merchant/customer can plausibly influence
    - One counterfactual per score — avoids cognitive overload
    - Express the change in business terms, not math terms
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Counterfactual dataclass
# ---------------------------------------------------------------------------

@dataclass
class Counterfactual:
    """A single actionable counterfactual for a score."""

    # Which component to change
    component: str

    # Current and target values of that component
    current_value: float
    target_value: float

    # Score impact
    current_score: float
    counterfactual_score: float
    score_lift: float  # counterfactual_score - current_score

    # Business-language description
    action: str  # What the user should do
    outcome: str  # Full sentence: "If X, score would increase from Y to Z"


# ---------------------------------------------------------------------------
# Loyalty counterfactuals
# ---------------------------------------------------------------------------

def loyalty_counterfactual(
    row: dict | pd.Series,
    all_scores: pd.DataFrame,
    w_excess: float = 0.6,
    w_intensity: float = 0.4,
    target_percentile: float = 75.0,
) -> Counterfactual:
    """Compute the single most impactful counterfactual for a loyalty score.

    For each component (excess_loyalty, repeat_intensity, recency, confidence),
    computes what the score *would be* if that component were at the category's
    target percentile.  Returns the component with the largest lift.

    Parameters
    ----------
    row : dict or Series
        A single row from ``compute_loyalty_scores()``.
    all_scores : DataFrame
        The full scores DataFrame for percentile computation.
    w_excess, w_intensity : float
        Weights from the loyalty formula.
    target_percentile : float
        Percentile to use as the counterfactual target (default: 75th).

    Returns
    -------
    Counterfactual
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

    # Compute category percentile targets
    cat_mask = all_scores["category"] == category
    cat_scores = all_scores[cat_mask]

    def pct(col: str) -> float:
        values = cat_scores[col].dropna()
        if len(values) == 0:
            return float(row[col])
        return float(np.percentile(values, target_percentile))

    targets = {
        "excess_loyalty": pct("excess_loyalty"),
        "repeat_intensity": pct("repeat_intensity"),
        "recency": pct("recency"),
        "confidence": pct("confidence"),
    }

    def compute_score(ex: float, inten: float, rec: float, conf: float) -> float:
        blend = w_excess * ex + w_intensity * inten
        return max(0.0, min(1.0, blend * rec * conf))

    # Evaluate each counterfactual
    candidates: list[tuple[str, float, float, float]] = []  # (component, target, cf_score, lift)

    for comp, target in targets.items():
        current = float(row[comp])
        if target <= current:
            # Component already at or above target — no improvement possible
            continue

        # Compute counterfactual score with this one component changed
        ex_cf = target if comp == "excess_loyalty" else excess
        in_cf = target if comp == "repeat_intensity" else intensity
        re_cf = target if comp == "recency" else recency
        co_cf = target if comp == "confidence" else confidence

        cf_score = compute_score(ex_cf, in_cf, re_cf, co_cf)
        lift = cf_score - score

        if lift > 0.001:
            candidates.append((comp, target, cf_score, lift))

    if not candidates:
        return Counterfactual(
            component="none",
            current_value=0.0,
            target_value=0.0,
            current_score=score,
            counterfactual_score=score,
            score_lift=0.0,
            action="No single component change would significantly improve this score.",
            outcome=f"Score is already at {score:.2f} with no clear improvement path.",
        )

    # Select the component with the largest lift
    best = max(candidates, key=lambda c: c[3])
    comp, target, cf_score, lift = best
    current = float(row[comp])

    # Translate to business language
    action = _loyalty_action(comp, current, target, n_purchases, item_id, category)
    outcome = (
        f"If {customer_id} {action}, their loyalty score for {item_id} "
        f"would increase from {score:.2f} to {cf_score:.2f} (+{lift:.2f})."
    )

    return Counterfactual(
        component=comp,
        current_value=round(current, 4),
        target_value=round(target, 4),
        current_score=score,
        counterfactual_score=round(cf_score, 4),
        score_lift=round(lift, 4),
        action=action,
        outcome=outcome,
    )


def _loyalty_action(
    component: str,
    current: float,
    target: float,
    n_purchases: int,
    item_id: str,
    category: str,
) -> str:
    """Translate a component change into business-friendly language."""
    if component == "recency":
        # Recency is an exponential decay — translate back to "days since purchase"
        # recency = exp(-λ × days), so days = -ln(recency) / λ
        # We don't have λ here, so express relatively
        if current < 0.3:
            return f"purchased {item_id} again soon"
        else:
            return f"purchased {item_id} more recently"

    elif component == "confidence":
        # confidence = 1 - 1/(n+1), so n = 1/(1-confidence) - 1
        target_n = max(1, round(1.0 / (1.0 - target) - 1)) if target < 1.0 else 20
        additional = max(1, target_n - n_purchases)
        return f"made {additional} more purchase{'s' if additional > 1 else ''} of {item_id}"

    elif component == "excess_loyalty":
        return (
            f"increased their {item_id} share of {category} purchases "
            f"from {current:.0%} to {target:.0%}"
        )

    elif component == "repeat_intensity":
        return f"repurchased {item_id} more frequently"

    return f"improved their {component}"


# ---------------------------------------------------------------------------
# Substitution counterfactuals
# ---------------------------------------------------------------------------

def substitution_counterfactual(
    row: dict | pd.Series,
    all_scores: pd.DataFrame,
    w_switching: float = 0.6,
    w_exclusivity: float = 0.4,
    target_percentile: float = 75.0,
) -> Counterfactual:
    """Compute the single most impactful counterfactual for a substitution score.

    Parameters
    ----------
    row : dict or Series
        A single row from ``compute_substitution_scores()``.
    all_scores : DataFrame
        The full scores DataFrame.
    w_switching, w_exclusivity : float
        Weights from the CSS formula.
    target_percentile : float
        Percentile to use as target (default: 75th).

    Returns
    -------
    Counterfactual
    """
    if isinstance(row, pd.Series):
        row = row.to_dict()

    score = float(row["css"])
    norm_sds = float(row["norm_sds"])
    tei_dir = float(row["tei_directed"])
    confidence = float(row["confidence"])
    n_shared = int(row["n_shared_customers"])
    item_a = str(row["item_a"])
    item_b = str(row["item_b"])
    category = str(row["category"])

    # Compute category percentile targets
    cat_mask = all_scores["category"] == category
    cat_scores = all_scores[cat_mask]

    def pct(col: str) -> float:
        values = cat_scores[col].dropna()
        if len(values) == 0:
            return float(row[col])
        return float(np.percentile(values, target_percentile))

    targets = {
        "norm_sds": pct("norm_sds"),
        "tei_directed": pct("tei_directed"),
        "confidence": pct("confidence"),
    }

    def compute_score(sds: float, tei: float, conf: float) -> float:
        blend = w_switching * sds + w_exclusivity * tei
        # Category proximity is 1.0 for same-category pairs
        return max(0.0, min(1.0, blend * 1.0 * conf))

    candidates: list[tuple[str, float, float, float]] = []

    for comp, target in targets.items():
        current = float(row[comp])
        if target <= current:
            continue

        sds_cf = target if comp == "norm_sds" else norm_sds
        tei_cf = target if comp == "tei_directed" else tei_dir
        conf_cf = target if comp == "confidence" else confidence

        cf_score = compute_score(sds_cf, tei_cf, conf_cf)
        lift = cf_score - score

        if lift > 0.001:
            candidates.append((comp, target, cf_score, lift))

    if not candidates:
        return Counterfactual(
            component="none",
            current_value=0.0,
            target_value=0.0,
            current_score=score,
            counterfactual_score=score,
            score_lift=0.0,
            action="No single component change would significantly improve this score.",
            outcome=f"CSS({item_a}→{item_b}) is {score:.2f} with no clear improvement path.",
        )

    best = max(candidates, key=lambda c: c[3])
    comp, target, cf_score, lift = best
    current = float(row[comp])

    action = _substitution_action(comp, current, target, item_a, item_b, n_shared)
    outcome = (
        f"CSS({item_a}→{item_b}) would increase from {score:.2f} to {cf_score:.2f} "
        f"(+{lift:.2f}) if {action}."
    )

    return Counterfactual(
        component=comp,
        current_value=round(current, 4),
        target_value=round(target, 4),
        current_score=score,
        counterfactual_score=round(cf_score, 4),
        score_lift=round(lift, 4),
        action=action,
        outcome=outcome,
    )


def _substitution_action(
    component: str,
    current: float,
    target: float,
    item_a: str,
    item_b: str,
    n_shared: int,
) -> str:
    """Translate a substitution component change into business language."""
    if component == "norm_sds":
        return (
            f"more customers who stopped buying {item_a} "
            f"switched to {item_b}"
        )

    elif component == "tei_directed":
        return (
            f"customers showed stronger temporal exclusivity between "
            f"{item_a} and {item_b} (buying one or the other, not both)"
        )

    elif component == "confidence":
        target_n = max(1, round(1.0 / (1.0 - target) - 1)) if target < 1.0 else 20
        additional = max(1, target_n - n_shared)
        return (
            f"there were {additional} more shared customers "
            f"between {item_a} and {item_b}"
        )

    return f"{component} improved"
