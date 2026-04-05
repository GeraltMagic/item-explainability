"""Tests for loyalty score explanations."""

import pytest
from item_explainability.loyalty import explain_loyalty_score, explain_loyalty_scores


class TestComponentDecomposition:
    """Faithful decomposition: contributions must reconstruct the score."""

    def test_contributions_sum_to_blend(self, loyalty_scores):
        """excess_contribution + intensity_contribution = blend_score."""
        for _, row in loyalty_scores.iterrows():
            exp = explain_loyalty_score(row, loyalty_scores)
            total = exp.excess_contribution + exp.intensity_contribution
            assert abs(total - exp.blend_score) < 1e-3, (
                f"Contributions don't sum: {total} != {exp.blend_score}"
            )

    def test_blend_times_gates_equals_score(self, loyalty_scores):
        """blend × recency × confidence should approximate the final score."""
        for _, row in loyalty_scores.iterrows():
            exp = explain_loyalty_score(row, loyalty_scores)
            reconstructed = (
                exp.blend_score * exp.recency_multiplier * exp.confidence_multiplier
            )
            assert abs(reconstructed - exp.score) < 0.02, (
                f"Reconstruction error: {reconstructed:.4f} vs {exp.score:.4f}"
            )

    def test_high_loyalty_excess_dominates(self, loyalty_scores):
        """For Laura (high excess loyalty), excess contribution > intensity."""
        laura = loyalty_scores[loyalty_scores["customer_id"] == "Laura"].iloc[0]
        exp = explain_loyalty_score(laura, loyalty_scores)
        assert exp.excess_contribution > exp.intensity_contribution


class TestNarratives:
    """Narratives should be meaningful, not generic."""

    def test_high_loyalty_narrative_positive(self, loyalty_scores):
        """High-loyalty customer gets a positive narrative."""
        laura = loyalty_scores[loyalty_scores["customer_id"] == "Laura"].iloc[0]
        exp = explain_loyalty_score(laura, loyalty_scores)
        assert "highly loyal" in exp.narrative
        assert "Laura" in exp.narrative

    def test_lapsed_narrative_mentions_recency(self, loyalty_scores):
        """Lapsed loyalist narrative mentions recency problem."""
        mike = loyalty_scores[loyalty_scores["customer_id"] == "Mike"].iloc[0]
        exp = explain_loyalty_score(mike, loyalty_scores)
        assert "hasn't purchased recently" in exp.narrative or "recently" in exp.narrative.lower()

    def test_single_purchase_narrative(self, loyalty_scores):
        """Single-purchase customer narrative mentions limited evidence."""
        sam = loyalty_scores[loyalty_scores["customer_id"] == "Sam"].iloc[0]
        exp = explain_loyalty_score(sam, loyalty_scores)
        assert "1 purchase" in exp.narrative

    def test_narrative_is_deterministic(self, loyalty_scores):
        """Same input always produces the same narrative."""
        row = loyalty_scores.iloc[0]
        exp1 = explain_loyalty_score(row, loyalty_scores)
        exp2 = explain_loyalty_score(row, loyalty_scores)
        assert exp1.narrative == exp2.narrative


class TestDecisionTags:
    """Tags should flag actionable patterns."""

    def test_high_loyalty_gets_retention_tag(self, loyalty_scores):
        """High-loyalty customer tagged for retention."""
        laura = loyalty_scores[loyalty_scores["customer_id"] == "Laura"].iloc[0]
        exp = explain_loyalty_score(laura, loyalty_scores)
        assert "retention_priority" in exp.tags

    def test_lapsed_loyalist_gets_churn_tag(self, loyalty_scores):
        """Lapsed customer with history gets at-risk tag."""
        mike = loyalty_scores[loyalty_scores["customer_id"] == "Mike"].iloc[0]
        exp = explain_loyalty_score(mike, loyalty_scores)
        assert "lapsed_loyalist" in exp.tags or "at_risk_churn" in exp.tags

    def test_single_purchase_tagged(self, loyalty_scores):
        """Single-purchase customer gets appropriate tag."""
        sam = loyalty_scores[loyalty_scores["customer_id"] == "Sam"].iloc[0]
        exp = explain_loyalty_score(sam, loyalty_scores)
        assert "single_purchase" in exp.tags


class TestPercentiles:
    """Percentile computation should be ordinal-correct."""

    def test_highest_score_has_highest_percentile(self, loyalty_scores):
        """The highest-scoring customer should have the highest percentile."""
        explanations = explain_loyalty_scores(loyalty_scores)
        best = max(explanations, key=lambda e: e.score)
        assert best.category_percentile >= 80.0

    def test_percentile_range(self, loyalty_scores):
        """All percentiles should be in [0, 100]."""
        explanations = explain_loyalty_scores(loyalty_scores)
        for exp in explanations:
            assert 0.0 <= exp.category_percentile <= 100.0


class TestBatchExplanation:
    """explain_loyalty_scores should process all rows."""

    def test_returns_all_rows(self, loyalty_scores):
        """Should return one explanation per input row."""
        explanations = explain_loyalty_scores(loyalty_scores)
        assert len(explanations) == len(loyalty_scores)

    def test_all_have_narratives(self, loyalty_scores):
        """Every explanation should have a non-empty narrative."""
        explanations = explain_loyalty_scores(loyalty_scores)
        for exp in explanations:
            assert len(exp.narrative) > 0
