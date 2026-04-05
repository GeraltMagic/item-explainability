"""
Quickstart: Explainability Layer
=================================

This example shows how to generate human-readable explanations
for both loyalty and substitution scores.

    python examples/quickstart.py
"""

import pandas as pd
from item_explainability import (
    explain_loyalty_score,
    explain_loyalty_scores,
    explain_substitution_score,
    explain_substitution_scores,
)


# ── 1. Loyalty Score Explanations ─────────────────────────────────────────

loyalty_scores = pd.DataFrame([
    {"customer_id": "Laura", "item_id": "BrandA", "category": "coffee",
     "n_purchases": 10, "smoothed_share": 0.85, "excess_loyalty": 0.78,
     "repeat_intensity": 0.90, "recency": 0.95, "confidence": 0.909,
     "loyalty_score": 0.72},
    {"customer_id": "Mike", "item_id": "BrandA", "category": "coffee",
     "n_purchases": 8, "smoothed_share": 0.70, "excess_loyalty": 0.65,
     "repeat_intensity": 0.75, "recency": 0.15, "confidence": 0.889,
     "loyalty_score": 0.08},
    {"customer_id": "Sam", "item_id": "BrandD", "category": "coffee",
     "n_purchases": 1, "smoothed_share": 0.40, "excess_loyalty": 0.30,
     "repeat_intensity": 0.00, "recency": 0.80, "confidence": 0.500,
     "loyalty_score": 0.07},
])

print("=" * 70)
print("LOYALTY EXPLANATIONS")
print("=" * 70)

for _, row in loyalty_scores.iterrows():
    exp = explain_loyalty_score(row, loyalty_scores)
    print(f"\n{'─' * 60}")
    print(f"  {exp.customer_id} → {exp.item_id}  (score: {exp.score:.2f})")
    print(f"  Percentile: {exp.category_percentile:.0f}th in {exp.category}")
    print(f"  Tags: {', '.join(exp.tags) if exp.tags else 'none'}")
    print(f"\n  Component breakdown:")
    print(f"    Excess loyalty contribution:  {exp.excess_contribution:.3f}"
          f"  (raw: {exp.excess_loyalty:.2f})")
    print(f"    Repeat intensity contribution: {exp.intensity_contribution:.3f}"
          f"  (raw: {exp.repeat_intensity:.2f})")
    print(f"    ─── Blend (potential):        {exp.blend_score:.3f}")
    print(f"    × Recency gate:              {exp.recency_multiplier:.3f}")
    print(f"    × Confidence gate:           {exp.confidence_multiplier:.3f}")
    print(f"    ═══ Final score:             {exp.score:.3f}")
    print(f"\n  Narrative: {exp.narrative}")


# ── 2. Substitution Score Explanations ────────────────────────────────────

substitution_scores = pd.DataFrame([
    {"item_a": "BrandA", "item_b": "BrandB", "category": "coffee",
     "sds": 0.65, "norm_sds": 0.90, "tei_symmetric": 0.50,
     "tei_directed": 0.45, "n_shared_customers": 12,
     "confidence": 0.923, "css": 0.66, "substitution_type": "direct"},
    {"item_a": "BrandB", "item_b": "BrandA", "category": "coffee",
     "sds": 0.45, "norm_sds": 0.62, "tei_symmetric": 0.50,
     "tei_directed": 0.50, "n_shared_customers": 12,
     "confidence": 0.923, "css": 0.53, "substitution_type": "direct"},
    {"item_a": "BrandD", "item_b": "BrandA", "category": "coffee",
     "sds": 0.55, "norm_sds": 0.76, "tei_symmetric": 0.40,
     "tei_directed": 0.42, "n_shared_customers": 8,
     "confidence": 0.889, "css": 0.55, "substitution_type": "trade_up"},
])

print(f"\n\n{'=' * 70}")
print("SUBSTITUTION EXPLANATIONS")
print("=" * 70)

for _, row in substitution_scores.iterrows():
    exp = explain_substitution_score(row, substitution_scores)
    print(f"\n{'─' * 60}")
    print(f"  {exp.item_a} → {exp.item_b}  (score: {exp.score:.2f}, "
          f"type: {exp.substitution_type})")
    if exp.reverse_score is not None:
        print(f"  Reverse: {exp.item_b} → {exp.item_a} = {exp.reverse_score:.2f}")
    print(f"  Percentile: {exp.category_percentile:.0f}th in {exp.category}")
    print(f"  Tags: {', '.join(exp.tags) if exp.tags else 'none'}")
    print(f"\n  Component breakdown:")
    print(f"    Switching contribution:    {exp.switching_contribution:.3f}"
          f"  (SDS: {exp.sds:.2f})")
    print(f"    Exclusivity contribution:  {exp.exclusivity_contribution:.3f}"
          f"  (TEI: {exp.tei_directed:.2f})")
    print(f"    ─── Blend (signal):       {exp.blend_score:.3f}")
    print(f"    × Confidence gate:        {exp.confidence_multiplier:.3f}")
    print(f"    ═══ Final score:          {exp.score:.3f}")
    print(f"\n  Narrative: {exp.narrative}")
