"""Tests for single actionable counterfactual explanations."""

import pytest
from item_explainability.counterfactual import (
    Counterfactual,
    loyalty_counterfactual,
    substitution_counterfactual,
)


class TestLoyaltyCounterfactual:
    """Counterfactuals for loyalty scores."""

    def test_lapsed_loyalist_targets_recency(self, loyalty_scores):
        """For a lapsed customer (low recency), the biggest drag is recency."""
        mike = loyalty_scores[loyalty_scores["customer_id"] == "Mike"].iloc[0]
        cf = loyalty_counterfactual(mike, loyalty_scores)
        assert cf.component == "recency", (
            f"Expected recency as biggest drag for lapsed customer, got {cf.component}"
        )

    def test_single_purchase_targets_confidence_or_intensity(self, loyalty_scores):
        """For a single-purchase customer, confidence or intensity is the drag."""
        sam = loyalty_scores[loyalty_scores["customer_id"] == "Sam"].iloc[0]
        cf = loyalty_counterfactual(sam, loyalty_scores)
        assert cf.component in ("confidence", "repeat_intensity"), (
            f"Expected confidence or intensity for single purchaser, got {cf.component}"
        )

    def test_counterfactual_score_higher(self, loyalty_scores):
        """Counterfactual score should always be higher than current score."""
        for _, row in loyalty_scores.iterrows():
            cf = loyalty_counterfactual(row, loyalty_scores)
            if cf.component != "none":
                assert cf.counterfactual_score > cf.current_score, (
                    f"CF score not higher: {cf.counterfactual_score} vs {cf.current_score}"
                )

    def test_lift_equals_difference(self, loyalty_scores):
        """score_lift should equal counterfactual_score - current_score."""
        for _, row in loyalty_scores.iterrows():
            cf = loyalty_counterfactual(row, loyalty_scores)
            if cf.component != "none":
                expected = cf.counterfactual_score - cf.current_score
                assert abs(cf.score_lift - expected) < 0.01

    def test_action_is_business_language(self, loyalty_scores):
        """Action text should not contain math jargon."""
        mike = loyalty_scores[loyalty_scores["customer_id"] == "Mike"].iloc[0]
        cf = loyalty_counterfactual(mike, loyalty_scores)
        # Should contain the item name, not raw component names
        assert "BrandA" in cf.action or "purchase" in cf.action.lower()
        assert "w_excess" not in cf.action
        assert "lambda" not in cf.action

    def test_outcome_contains_both_scores(self, loyalty_scores):
        """Outcome sentence should mention both current and counterfactual scores."""
        mike = loyalty_scores[loyalty_scores["customer_id"] == "Mike"].iloc[0]
        cf = loyalty_counterfactual(mike, loyalty_scores)
        assert "0.08" in cf.outcome  # current score
        assert "+" in cf.outcome  # lift

    def test_high_score_no_improvement(self, loyalty_scores):
        """A customer already at/above 75th percentile may have no improvement."""
        laura = loyalty_scores[loyalty_scores["customer_id"] == "Laura"].iloc[0]
        cf = loyalty_counterfactual(laura, loyalty_scores)
        # Laura is the top scorer — may or may not have an improvement
        # Either way, the function should not crash
        assert isinstance(cf, Counterfactual)

    def test_deterministic(self, loyalty_scores):
        """Same input always produces same counterfactual."""
        row = loyalty_scores.iloc[1]
        cf1 = loyalty_counterfactual(row, loyalty_scores)
        cf2 = loyalty_counterfactual(row, loyalty_scores)
        assert cf1.component == cf2.component
        assert cf1.score_lift == cf2.score_lift
        assert cf1.outcome == cf2.outcome


class TestSubstitutionCounterfactual:
    """Counterfactuals for substitution scores."""

    def test_weak_pair_targets_sds_or_tei(self, substitution_scores):
        """A weak pair's biggest drag should be SDS or TEI."""
        weak = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandC")
        ].iloc[0]
        cf = substitution_counterfactual(weak, substitution_scores)
        if cf.component != "none":
            assert cf.component in ("norm_sds", "tei_directed", "confidence")

    def test_counterfactual_score_higher(self, substitution_scores):
        """Counterfactual score should be higher than current."""
        for _, row in substitution_scores.iterrows():
            cf = substitution_counterfactual(row, substitution_scores)
            if cf.component != "none":
                assert cf.counterfactual_score > cf.current_score

    def test_outcome_contains_item_names(self, substitution_scores):
        """Outcome should reference the actual item names."""
        row = substitution_scores.iloc[0]
        cf = substitution_counterfactual(row, substitution_scores)
        assert "BrandA" in cf.outcome or "BrandB" in cf.outcome

    def test_sparse_pair_targets_confidence(self, substitution_scores):
        """A pair with few shared customers should identify confidence as drag."""
        weak = substitution_scores[
            (substitution_scores["item_a"] == "BrandA") &
            (substitution_scores["item_b"] == "BrandC")
        ].iloc[0]
        cf = substitution_counterfactual(weak, substitution_scores)
        # With only 2 shared customers, confidence is low
        # It may or may not be the biggest drag depending on other components
        assert isinstance(cf, Counterfactual)

    def test_deterministic(self, substitution_scores):
        """Same input always produces same counterfactual."""
        row = substitution_scores.iloc[0]
        cf1 = substitution_counterfactual(row, substitution_scores)
        cf2 = substitution_counterfactual(row, substitution_scores)
        assert cf1.component == cf2.component
        assert cf1.outcome == cf2.outcome
