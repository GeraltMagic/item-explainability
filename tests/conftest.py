"""Fixtures providing sample score DataFrames for explanation tests."""

import pandas as pd
import pytest


@pytest.fixture
def loyalty_scores():
    """Sample loyalty scores DataFrame with clear archetypes."""
    return pd.DataFrame([
        # High loyalty — strong excess + high intensity + recent + confident
        {"customer_id": "Laura", "item_id": "BrandA", "category": "coffee",
         "n_purchases": 10, "smoothed_share": 0.85, "excess_loyalty": 0.78,
         "repeat_intensity": 0.90, "recency": 0.95, "confidence": 0.909,
         "loyalty_score": 0.72},
        # Lapsed loyalist — high excess but poor recency
        {"customer_id": "Mike", "item_id": "BrandA", "category": "coffee",
         "n_purchases": 8, "smoothed_share": 0.70, "excess_loyalty": 0.65,
         "repeat_intensity": 0.75, "recency": 0.15, "confidence": 0.889,
         "loyalty_score": 0.08},
        # Single purchaser ��� high excess but low confidence
        {"customer_id": "Sam", "item_id": "BrandD", "category": "coffee",
         "n_purchases": 1, "smoothed_share": 0.40, "excess_loyalty": 0.30,
         "repeat_intensity": 0.00, "recency": 0.80, "confidence": 0.500,
         "loyalty_score": 0.07},
        # Average buyer — moderate everything
        {"customer_id": "Fred", "item_id": "BrandA", "category": "coffee",
         "n_purchases": 4, "smoothed_share": 0.45, "excess_loyalty": 0.25,
         "repeat_intensity": 0.40, "recency": 0.70, "confidence": 0.800,
         "loyalty_score": 0.18},
        # Filler for percentile context
        {"customer_id": "Filler1", "item_id": "BrandB", "category": "coffee",
         "n_purchases": 3, "smoothed_share": 0.30, "excess_loyalty": 0.10,
         "repeat_intensity": 0.20, "recency": 0.60, "confidence": 0.750,
         "loyalty_score": 0.05},
    ])


@pytest.fixture
def substitution_scores():
    """Sample substitution scores DataFrame with clear patterns."""
    return pd.DataFrame([
        # Strong A→B (direct competitor)
        {"item_a": "BrandA", "item_b": "BrandB", "category": "coffee",
         "sds": 0.65, "norm_sds": 0.90, "tei_symmetric": 0.50,
         "tei_directed": 0.45, "n_shared_customers": 12,
         "confidence": 0.923, "css": 0.66, "substitution_type": "direct"},
        # Weaker B→A (asymmetric)
        {"item_a": "BrandB", "item_b": "BrandA", "category": "coffee",
         "sds": 0.45, "norm_sds": 0.62, "tei_symmetric": 0.50,
         "tei_directed": 0.50, "n_shared_customers": 12,
         "confidence": 0.923, "css": 0.53, "substitution_type": "direct"},
        # Weak pair
        {"item_a": "BrandA", "item_b": "BrandC", "category": "coffee",
         "sds": 0.05, "norm_sds": 0.07, "tei_symmetric": 0.10,
         "tei_directed": 0.08, "n_shared_customers": 2,
         "confidence": 0.667, "css": 0.05, "substitution_type": "weak"},
        # Reverse of weak pair
        {"item_a": "BrandC", "item_b": "BrandA", "category": "coffee",
         "sds": 0.10, "norm_sds": 0.14, "tei_symmetric": 0.10,
         "tei_directed": 0.12, "n_shared_customers": 2,
         "confidence": 0.667, "css": 0.09, "substitution_type": "weak"},
        # Trade-up pair
        {"item_a": "BrandD", "item_b": "BrandA", "category": "coffee",
         "sds": 0.55, "norm_sds": 0.76, "tei_symmetric": 0.40,
         "tei_directed": 0.42, "n_shared_customers": 8,
         "confidence": 0.889, "css": 0.55, "substitution_type": "trade_up"},
        {"item_a": "BrandA", "item_b": "BrandD", "category": "coffee",
         "sds": 0.20, "norm_sds": 0.28, "tei_symmetric": 0.40,
         "tei_directed": 0.35, "n_shared_customers": 8,
         "confidence": 0.889, "css": 0.27, "substitution_type": "trade_down"},
    ])
