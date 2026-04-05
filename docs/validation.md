# Validation Strategy

## Philosophy

Explanations must be **faithful** (accurately reflect the score), **deterministic** (same input → same output), and **useful** (help non-technical users make decisions). The test suite validates all three properties.

## Test Categories

### 1. Faithful Decomposition

**Principle:** The component breakdown must reconstruct the exact final score.

| Test | Expected |
|------|----------|
| Contributions sum to blend | excess_contribution + intensity_contribution = blend_score |
| Blend × gates = score | blend_score × recency × confidence ≈ score (±0.02 rounding) |
| Dominant component correct | For high-excess customers, excess_contribution > intensity_contribution |
| Switching vs exclusivity | For high-SDS pairs, switching_contribution > exclusivity_contribution |

### 2. Narrative Quality

**Principle:** Narratives must be informative (not generic) and correctly frame the score.

| Test | Expected |
|------|----------|
| High loyalty → positive framing | Contains "highly loyal" |
| Lapsed → mentions recency | Contains "hasn't purchased recently" |
| Single purchase → mentions evidence | Contains "1 purchase" |
| Direct competitor → type in narrative | Contains "direct competitor" |
| Weak pair → honest framing | Contains "no meaningful" or "weak" |
| Trade-up → type in narrative | Contains "trade-up" |
| Asymmetric pair → direction noted | Mentions "direction" or "reverse" |
| Deterministic | Same input always produces same narrative |

### 3. Decision Tags

**Principle:** Tags must flag the correct actionable patterns for each archetype.

| Archetype | Expected Tags |
|-----------|--------------|
| High-loyalty customer | `retention_priority`, `brand_champion` |
| Lapsed loyalist | `lapsed_loyalist` or `at_risk_churn` |
| Single purchase | `single_purchase` |
| Strong direct pair | `delist_candidate_pair`, `oos_fallback` |
| Trade-up pair | `upsell_opportunity` |
| Weak pair | No actionable tags |

### 4. Percentiles

**Principle:** Percentile ranking must be ordinal-correct.

| Test | Expected |
|------|----------|
| Highest score → highest percentile | percentile ≥ 80 |
| All in range | 0 ≤ percentile ≤ 100 |

### 5. Batch Processing

| Test | Expected |
|------|----------|
| Returns all rows | len(explanations) = len(input) |
| All have narratives | Every explanation has non-empty narrative |

## Running Tests

```bash
pip install -e ".[dev]"
pytest -v                              # Full suite (27 tests)
pytest -k "loyalty"                    # Just loyalty explanations
pytest -k "substitution"              # Just substitution explanations
pytest -k "decomposition"             # Just faithfulness tests
pytest -k "narrative"                  # Just narrative tests
pytest -k "tag"                        # Just decision tag tests
```

## Extending the Tests

1. **Decomposition tests** should verify that the mathematical relationship holds exactly (within rounding tolerance)
2. **Narrative tests** should assert key phrases are present for each archetype — not exact string matches
3. **Tag tests** should assert presence/absence of specific tags for known archetypes
4. Avoid asserting exact narrative text — templates may be refined without changing correctness
