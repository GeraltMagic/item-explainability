"""Tests for substitution score explanations."""

import pytest
from item_explainability.substitution import (
    explain_substitution_score,
    explain_substitution_scores,
)


class TestComponentDecomposition:
    """Faithful decomposition for substitution scores."""

    def test_contributions_sum_to_blend(self, substitution_scores):
        """switching_contribution + exclusivity_contribution = blend_score."""
        for _, row in substitution_scores.iterrows():
            exp = explain_substitution_score(row, substitution_scores)
            total = exp.switching_contribution + exp.exclusivity_contribution
            assert abs(total - exp.blend_score) < 1e-3

    def test_strong_pair_switching_dominates(self, substitution_scores):
        """For A→B (high SDS), switching contribution should dominate."""
        ab = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandB")
        ].iloc[0]
        exp = explain_substitution_score(ab, substitution_scores)
        assert exp.switching_contribution > exp.exclusivity_contribution


class TestAsymmetryContext:
    """Explanations should surface directional asymmetry."""

    def test_reverse_score_populated(self, substitution_scores):
        """Reverse score should be looked up from the full DataFrame."""
        ab = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandB")
        ].iloc[0]
        exp = explain_substitution_score(ab, substitution_scores)
        assert exp.reverse_score is not None
        assert exp.reverse_score == 0.53  # CSS(B→A)

    def test_asymmetry_mentioned_in_narrative(self, substitution_scores):
        """When scores differ significantly, narrative mentions asymmetry."""
        trade_up = substitution_scores[
            (substitution_scores["item_a"] == "BrandD") &
            (substitution_scores["item_b"] == "BrandA")
        ].iloc[0]
        exp = explain_substitution_score(trade_up, substitution_scores)
        # Score is 0.55 vs reverse 0.27 — >0.1 difference
        assert "direction" in exp.narrative.lower() or "reverse" in exp.narrative.lower()


class TestNarratives:
    """Substitution narratives should be type-aware and informative."""

    def test_direct_competitor_narrative(self, substitution_scores):
        """Direct competitor pair gets appropriate type description."""
        ab = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandB")
        ].iloc[0]
        exp = explain_substitution_score(ab, substitution_scores)
        assert "direct competitor" in exp.narrative

    def test_weak_pair_narrative(self, substitution_scores):
        """Weak pair gets a clear 'no signal' narrative."""
        ac = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandC")
        ].iloc[0]
        exp = explain_substitution_score(ac, substitution_scores)
        assert "no meaningful" in exp.narrative.lower() or "weak" in exp.narrative.lower()

    def test_trade_up_narrative(self, substitution_scores):
        """Trade-up pair gets appropriate framing."""
        trade = substitution_scores[
            (substitution_scores["item_a"] == "BrandD") &
            (substitution_scores["item_b"] == "BrandA")
        ].iloc[0]
        exp = explain_substitution_score(trade, substitution_scores)
        assert "trade-up" in exp.narrative

    def test_narrative_deterministic(self, substitution_scores):
        """Same input always produces same narrative."""
        row = substitution_scores.iloc[0]
        exp1 = explain_substitution_score(row, substitution_scores)
        exp2 = explain_substitution_score(row, substitution_scores)
        assert exp1.narrative == exp2.narrative


class TestDecisionTags:
    """Tags should surface actionable patterns."""

    def test_strong_direct_gets_delist_tag(self, substitution_scores):
        """Strong direct competitor pair should be flagged for delist review."""
        ab = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandB")
        ].iloc[0]
        exp = explain_substitution_score(ab, substitution_scores)
        assert "delist_candidate_pair" in exp.tags

    def test_trade_up_gets_upsell_tag(self, substitution_scores):
        """Trade-up pair should be tagged as upsell opportunity."""
        trade = substitution_scores[
            (substitution_scores["item_a"] == "BrandD") &
            (substitution_scores["item_b"] == "BrandA")
        ].iloc[0]
        exp = explain_substitution_score(trade, substitution_scores)
        assert "upsell_opportunity" in exp.tags

    def test_weak_pair_minimal_tags(self, substitution_scores):
        """Weak pair should not get actionable tags."""
        ac = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandC")
        ].iloc[0]
        exp = explain_substitution_score(ac, substitution_scores)
        assert "delist_candidate_pair" not in exp.tags
        assert "oos_fallback" not in exp.tags


class TestBatchExplanation:
    """Batch processing should work correctly."""

    def test_returns_all_rows(self, substitution_scores):
        explanations = explain_substitution_scores(substitution_scores)
        assert len(explanations) == len(substitution_scores)

    def test_all_have_narratives(self, substitution_scores):
        explanations = explain_substitution_scores(substitution_scores)
        for exp in explanations:
            assert len(exp.narrative) > 0
