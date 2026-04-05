# Item Explainability

An explainability layer for the [Item Loyalty Metric](https://github.com/GeraltMagic/item-loyalty-metric) (CLS) and [Item Substitution Metric](https://github.com/GeraltMagic/item-substitution-metric) (CSS). Produces structured, deterministic explanations that help merchants and assortment analysts understand *why* a score is high or low — not just the number.

## What It Produces

For every score, the explainability layer generates three outputs:

### 1. Component Contribution Breakdown

A faithful decomposition that reconstructs the exact final score:

```
Loyalty score for Laura → BrandA (0.72):
  Excess loyalty contribution:  0.468  (raw: 0.78)
  Repeat intensity contribution: 0.360  (raw: 0.90)
  ─── Blend (potential):        0.828
  × Recency gate:              0.950
  × Confidence gate:           0.909
  ═══ Final score:             0.720
```

### 2. Plain-Language Narrative

One sentence a non-technical user can act on:

> "Laura is highly loyal to BrandA (0.72) — has repurchased BrandA 10 times, well above the category norm."

> "BrandB is a direct competitor of BrandA with strong substitutability (0.66), driven primarily by switching behavior (65% of BrandA exiters switched to BrandB)."

### 3. Decision Tags

Actionable labels for filtering and prioritization:

| Tag | Meaning |
|-----|---------|
| `brand_champion` | High excess loyalty + high repeat intensity |
| `lapsed_loyalist` | Strong historical loyalty but poor recency |
| `at_risk_churn` | Low recency on a previously loyal customer |
| `single_purchase` | Only one purchase — score is discounted |
| `retention_priority` | Score ≥ 0.6 — prioritize for retention |
| `ambassador_candidate` | High excess + 5+ purchases |
| `delist_candidate_pair` | Strong direct substitutes — review for delisting |
| `upsell_opportunity` | Trade-up substitution detected |
| `oos_fallback` | Good out-of-stock recommendation |
| `one_way_substitution` | Substitution works in one direction only |

## Quick Start

```bash
pip install -e .
```

```python
from item_explainability import explain_loyalty_score, explain_substitution_score

# From your loyalty scores DataFrame (output of compute_loyalty_scores)
explanation = explain_loyalty_score(scores.iloc[0], scores)

print(explanation.narrative)
# → "Laura is highly loyal to BrandA (0.72) — has repurchased BrandA 10 times..."

print(explanation.tags)
# → ['brand_champion', 'retention_priority', 'ambassador_candidate']

print(f"Excess contributes {explanation.excess_contribution:.3f}")
print(f"Intensity contributes {explanation.intensity_contribution:.3f}")
print(f"Recency discounts by {explanation.recency_multiplier:.0%}")
```

See [`examples/quickstart.py`](examples/quickstart.py) for a full worked example.

## How Decomposition Works

Both CLS and CSS share the same formula structure:

```
score = (w₁ × ComponentA + w₂ × ComponentB) × Gate₁ × Gate₂
```

The explainability layer decomposes this faithfully:

- **Additive core:** Each weighted component's contribution is shown separately. These sum to the "potential" score (the blend).
- **Multiplicative gates:** Recency, confidence, and category proximity are shown as multipliers that discount the potential. The product of blend × all gates = the final score.

This is not an approximation — the decomposition is exact.

## Supported Metrics

| Metric | Function | Input |
|--------|----------|-------|
| CLS (Loyalty) | `explain_loyalty_score()` | Row from `compute_loyalty_scores()` |
| CLS (Batch) | `explain_loyalty_scores()` | Full loyalty DataFrame |
| CSS (Substitution) | `explain_substitution_score()` | Row from `compute_substitution_scores()` |
| CSS (Batch) | `explain_substitution_scores()` | Full substitution DataFrame |

## Validation

```bash
pip install -e ".[dev]"
pytest -v
```

27 tests across both metrics covering:
- **Faithful decomposition** — contributions reconstruct the score exactly
- **Narrative quality** — correct framing for each archetype (loyal, lapsed, single-purchase, direct competitor, trade-up, weak)
- **Decision tags** — correct tags for actionable patterns
- **Percentiles** — ordinal correctness
- **Determinism** — same input always produces same output

## Design Constraints

- **Deterministic:** Same input always produces the same explanation
- **No additional data:** Works with the output DataFrames from the metrics — no extra queries needed
- **Faithful:** Component contributions sum to the total score (not approximate)
- **Plain language:** Narratives avoid statistical jargon

## License

MIT
