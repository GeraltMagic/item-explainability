# Research Survey: Explainability for Composite Scoring Metrics

A survey of explainability techniques applicable to composite metrics (weighted additive + multiplicative gates), with a focus on serving non-technical ecommerce analysts.

## 1. Additive Component Decomposition / Shapley-Style Attribution

**How it works:** Decompose the final score into each component's marginal contribution, averaged over all orderings. For our formulas (`score = (w₁A + w₂B) × C × D`), the proportional attribution approach works:

```
contribution(A) = (w₁ × A / blend) × score
contribution(B) = (w₂ × B / blend) × score
```

This preserves the sum-to-total property: all contributions add up to the final score.

**Strengths:** Principled, complete, handles complex formulas with closed-form solutions.

**Limitations:** Full Shapley computation is expensive for many components (2ⁿ evaluations). Non-technical users struggle with "marginal contribution" as a concept. For our 4-5 component formulas, closed-form proportional attribution is sufficient.

**Our approach:** We use a simpler, more interpretable variant — show additive contributions separately from multiplicative gates. This avoids the need to allocate gate effects across additive components.

---

## 2. Natural-Language Narrative Generation

**How it works:** Template-based sentences that identify the dominant driver and main limiter.

**Key technique — salience selection:** Rank components by normalized deviation from peer median: `salience(i) = (xi − peer_median) / IQR`. The highest-salience component drives the lead clause. A contrasting component (if it diverges in direction) drives a "but" clause.

**Anti-pattern: generic narratives.** Gate on a minimum salience threshold — if no component exceeds 1.5 IQR deviation, say "near the median" rather than fabricating a spurious driver.

**Strengths:** Highest accessibility for non-technical users. Scalable via templates.

**Limitations:** Templates can feel mechanical. Requires thresholding to avoid misleading emphasis.

**Our approach:** Dominant-driver + main-limiter strategy. The narrative identifies what's pushing the score up (e.g., "buys 3× more than average") and what's holding it back (e.g., "but hasn't purchased recently").

---

## 3. Counterfactual Explanations

**How it works:** "Your score is 0.08. If you had purchased within the last 30 days, it would be 0.58."

**The biggest-drag approach:** For each component, compute the score with that component at a target value (median, 75th percentile, or maximum). The component producing the largest lift is the "biggest drag" — the single most impactful thing that could change.

**Handling multiplicative gates:** This is the key challenge. When a gate (like recency = 0.15) is suppressing the score, varying additive components barely moves the needle because the gate squashes everything. The counterfactual should target the gate directly and translate it to business terms: "recency = 0.5" becomes "purchase within 30 days."

**Selection criteria:** (a) Largest absolute score lift, (b) actionability — can the merchant or customer influence this?, (c) realism — don't suggest "buy 100 more times."

**Strengths:** Highly actionable. Forward-looking ("what to do") rather than backward-looking ("what went wrong").

**Limitations:** Multiplicative gates create non-linear jumps that can seem counterintuitive. Showing multiple counterfactuals creates cognitive overload.

**Our approach:** One counterfactual per score — the single biggest-lift, most-actionable change. Expressed in business language, not math.

---

## 4. Benchmark-Relative / Percentile Framing

**How it works:** "Top 15% in the coffee category."

**Why it works:** Absolute scores (0.72) are meaningless without context. Percentiles provide instant grounding — everyone understands "top 10%."

**Skewness problem:** When distributions are heavy-tailed, the 90th percentile may be only 2× the median. Mitigation: use category-level peer groups rather than global percentiles.

**Our approach:** Category-level percentiles computed from the full scores DataFrame. Used as contextual framing alongside the narrative.

---

## 5. Contrastive Explanations

**How it works:** Compare to peers: "Higher than 90% of BrandA buyers *because* repeat intensity is in the top 5%, even though recency is average."

**Identifying the distinguishing component:** Compute z-scores per component against the peer distribution. Components with |z| > 1 are the distinguishing factors. Lead with the largest positive z (strength), acknowledge the largest negative z (weakness) if it exists.

**Strengths:** Mirrors natural human reasoning about comparisons. Very effective for "why is this customer different?"

**Our approach:** The narrative implicitly uses contrastive framing by comparing against category norms ("buys X more than the average Y buyer").

---

## 6. Decision Tags as Actionable Abstractions

**How it works:** Rather than explaining the math, map score patterns to pre-defined business actions: `brand_champion`, `lapsed_loyalist`, `at_risk_churn`, `delist_candidate_pair`.

**Why it works:** Merchants don't need to understand the score — they need to know what to *do*. Tags bridge the gap between statistical output and business action.

**Design principles:**
- Tags should be mutually informative (not redundant)
- Each tag should map to a concrete action or workflow
- Tags should be stable under small score perturbations

**Our approach:** Rule-based tags derived from component thresholds and score patterns. Each tag corresponds to a recognizable business persona or action.

---

## The Gap We Fill

Most XAI literature focuses on **ML model explainability** (SHAP, LIME, attention weights). Composite scoring metrics are simpler — the formula is known and deterministic — but existing tools don't help because:

1. **SHAP/LIME** assume a black-box model; our formulas are transparent
2. **Feature importance** explains model behavior, not individual scores
3. **No standard library** exists for "explain this weighted formula to a business user"

Our explainability layer fills this gap with a purpose-built toolkit for composite scoring metrics in ecommerce.

---

## Recommended Stack

| Layer | Technique | Purpose |
|-------|-----------|---------|
| **Anchor** | Percentile framing | Instant relative context |
| **Primary** | Contrastive narrative | What makes this score different |
| **Detail** | Component decomposition | Full breakdown for drill-down |
| **Action** | Decision tags | What to do about it |
| **Forward** | Counterfactual (biggest drag) | What would change the score most |

## References

- Wachter, S., Mittelstadt, B. & Russell, C. (2017). Counterfactual Explanations Without Opening the Black Box.
- Miller, T. (2019). Explanation in Artificial Intelligence: Insights from the Social Sciences.
- Molnar, C. (2022). Interpretable Machine Learning. Ch. 9: Counterfactual Explanations.
- Lundberg, S. & Lee, S.I. (2017). A Unified Approach to Interpreting Model Predictions (SHAP).
