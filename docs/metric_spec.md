# Explainability Layer Specification

## Overview

The explainability layer takes score output DataFrames from the loyalty (CLS) and substitution (CSS) metrics and produces structured explanation objects with three outputs: component decomposition, plain-language narrative, and decision tags.

## Input / Output

### Loyalty Explanations

**Input:** One row from `compute_loyalty_scores()` + the full scores DataFrame (for percentiles).

**Output:** `LoyaltyExplanation` dataclass with:

| Field | Type | Description |
|-------|------|-------------|
| `score` | float | The loyalty score being explained |
| `excess_contribution` | float | w_excess × excess_loyalty |
| `intensity_contribution` | float | w_intensity × repeat_intensity |
| `blend_score` | float | Sum of contributions ("potential" loyalty) |
| `recency_multiplier` | float | Recency gate value |
| `confidence_multiplier` | float | Confidence gate value |
| `category_percentile` | float | 0-100 rank within category |
| `narrative` | str | One-sentence explanation |
| `tags` | list[str] | Actionable decision labels |

### Substitution Explanations

**Input:** One row from `compute_substitution_scores()` + the full scores DataFrame.

**Output:** `SubstitutionExplanation` dataclass with:

| Field | Type | Description |
|-------|------|-------------|
| `score` | float | The CSS score being explained |
| `switching_contribution` | float | w_switching × norm_sds |
| `exclusivity_contribution` | float | w_exclusivity × tei_directed |
| `blend_score` | float | Sum of contributions ("substitution signal") |
| `proximity_multiplier` | float | Category proximity gate |
| `confidence_multiplier` | float | Confidence gate value |
| `reverse_score` | float \| None | CSS in the reverse direction |
| `category_percentile` | float | 0-100 rank within category |
| `narrative` | str | One-sentence explanation |
| `tags` | list[str] | Actionable decision labels |

## Decomposition Method

Both CLS and CSS share the same formula structure:

```
score = (w₁ × ComponentA + w₂ × ComponentB) × Gate₁ × Gate₂
```

### Additive Core

The weighted components are shown as separate contributions that sum to the blend:

```
excess_contribution = w_excess × excess_loyalty
intensity_contribution = w_intensity × repeat_intensity
blend_score = excess_contribution + intensity_contribution
```

### Multiplicative Gates

Gates are shown as multipliers applied to the blend:

```
score = blend_score × recency × confidence
```

### Faithfulness Property

The decomposition is exact — not an approximation:

```
excess_contribution + intensity_contribution = blend_score
blend_score × recency_multiplier × confidence_multiplier = score  (±rounding)
```

## Narrative Generation

### Strategy: Dominant Driver + Main Limiter

1. **Identify the dominant additive driver:** Compare excess_loyalty vs repeat_intensity (for CLS) or norm_sds vs tei_directed (for CSS). The larger one drives the lead clause.

2. **Identify the main limiter:** Check multiplicative gates. If recency < 0.5, that's a limiter. If confidence < 0.7, that's a limiter.

3. **Compose:** "[Customer] is [level] to [item] ([score]) — [driver], but [limiter]."

### Score-Level Framing

| Score Range | Label |
|-------------|-------|
| ≥ 0.7 | "highly loyal" / "strong substitutability" |
| 0.4 – 0.7 | "moderately loyal" / "moderate substitutability" |
| 0.15 – 0.4 | "weakly loyal" / "weak substitutability" |
| < 0.15 | "not significantly loyal" / "no meaningful signal" |

### Substitution-Specific: Type Awareness

Substitution narratives use the type classification to frame the relationship:

| Type | Narrative Phrase |
|------|-----------------|
| direct | "a direct competitor of" |
| trade_up | "a trade-up from" |
| trade_down | "a trade-down from" |
| functional | "a functional alternative to" |
| weak | "a weak substitute for" |

### Substitution-Specific: Asymmetry

When CSS(A→B) and CSS(B→A) differ by more than 0.1, the narrative appends a note about directional asymmetry.

## Decision Tags

### Loyalty Tags

| Tag | Condition | Action |
|-----|-----------|--------|
| `brand_champion` | excess ≥ 0.7 AND intensity ≥ 0.7 | Feature in loyalty program |
| `lapsed_loyalist` | excess ≥ 0.5 AND recency < 0.3 | Re-engagement campaign |
| `habitual_buyer` | intensity ≥ 0.7 AND excess < 0.3 | Cross-sell opportunities |
| `promising_trial` | excess ≥ 0.5 AND confidence < 0.6 | Nurture to repeat |
| `at_risk_churn` | recency < 0.3 AND score > 0.1 | Retention intervention |
| `single_purchase` | n_purchases = 1 | Awaiting second purchase |
| `retention_priority` | score ≥ 0.6 | High-value retention |
| `ambassador_candidate` | excess ≥ 0.6 AND n ≥ 5 | Referral/advocacy program |
| `top_10pct` | percentile ≥ 90 | Elite tier |
| `top_25pct` | percentile ≥ 75 | Premium tier |

### Substitution Tags

| Tag | Condition | Action |
|-----|-----------|--------|
| `delist_candidate_pair` | score ≥ 0.5 AND type = direct | Review for assortment reduction |
| `upsell_opportunity` | score ≥ 0.3 AND type = trade_up/down | Promote higher-margin item |
| `oos_fallback` | score ≥ 0.4 | Recommend during stockouts |
| `one_way_substitution` | score > 0.1 AND reverse < 0.05 | Asymmetric dependency |
| `symmetric_pair` | min/max ratio > 0.7 | True mutual substitutes |
| `low_confidence` | confidence < 0.6 | Insufficient evidence |
| `sparse_evidence` | n_shared < 3 | Too few shared customers |

## Design Decisions

### Why show gates separately from additive contributions?

Allocating multiplicative gate effects across additive components (Shapley-style) produces numbers that are harder to interpret. "Recency discounts your score by 85%" is clearer than "recency reduced your excess loyalty contribution from 0.47 to 0.07 and your intensity contribution from 0.36 to 0.05."

### Why one narrative sentence, not a paragraph?

Analysts scanning hundreds of scores need glanceable summaries. A paragraph forces them to read; a sentence lets them scan. The full decomposition is available for drill-down.

### Why rule-based tags instead of clustering?

Tags must be stable, interpretable, and auditable. Cluster-based labels shift when the data changes, making them unreliable for business workflows. Rule-based tags are deterministic and directly tied to component thresholds.
