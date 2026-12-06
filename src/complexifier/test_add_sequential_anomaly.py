import pytest
import random
import pandas as pd
import numpy as np
from .main import add_sequential_anomaly, swap_dates


@pytest.fixture
def numeric_df():
    """DataFrame with numeric columns for sequential anomaly testing."""
    np.random.seed(42)
    return pd.DataFrame({
        "temperature": np.random.normal(20, 2, 200),
        "pressure": np.random.normal(1013, 5, 200),
        "humidity": np.random.normal(50, 10, 200),
        "label": [f"sensor_{i}" for i in range(200)],
    })


@pytest.fixture
def small_numeric_df():
    """Small DataFrame for edge case testing."""
    return pd.DataFrame({
        "values": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0],
        "other": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
    })


class TestAddSequentialAnomalyBasicBehavior:
    """Tests for the core behavior of add_sequential_anomaly."""

    def test_returns_dataframe(self, numeric_df):
        """add_sequential_anomaly should return a DataFrame."""
        result = add_sequential_anomaly(numeric_df, sequence_size=5, magnitude=3)
        assert isinstance(result, pd.DataFrame)

    def test_dataframe_shape_unchanged(self, numeric_df):
        """The shape of the DataFrame should not change."""
        original_shape = numeric_df.shape
        result = add_sequential_anomaly(numeric_df, sequence_size=5, magnitude=3)
        assert result.shape == original_shape

    def test_positive_direction_increases_values(self, small_numeric_df):
        """With direction='positive', the sequence values should increase."""
        original = small_numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            small_numeric_df, sequence_size=3, magnitude=3,
            columns="values", direction="positive"
        )
        changed_mask = result["values"] != original["values"]
        if changed_mask.any():
            for idx in result.index[changed_mask]:
                assert result.loc[idx, "values"] > original.loc[idx, "values"]

    def test_negative_direction_decreases_values(self, small_numeric_df):
        """With direction='negative', the sequence values should decrease."""
        original = small_numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            small_numeric_df, sequence_size=3, magnitude=3,
            columns="values", direction="negative"
        )
        changed_mask = result["values"] != original["values"]
        if changed_mask.any():
            for idx in result.index[changed_mask]:
                assert result.loc[idx, "values"] < original.loc[idx, "values"]

    def test_adjustment_amount_is_std_times_magnitude(self, small_numeric_df):
        """Each adjusted point should be shifted by std * magnitude."""
        original = small_numeric_df.copy()
        std_val = original["values"].std()
        magnitude = 3
        expected_shift = std_val * magnitude

        random.seed(42)
        result = add_sequential_anomaly(
            small_numeric_df, sequence_size=3, magnitude=magnitude,
            columns="values", direction="positive"
        )
        changed_mask = result["values"] != original["values"]
        if changed_mask.any():
            for idx in result.index[changed_mask]:
                actual_shift = result.loc[idx, "values"] - original.loc[idx, "values"]
                assert abs(actual_shift - expected_shift) < 1e-6

    def test_uniform_adjustment_across_sequence(self, numeric_df):
        """All points in the sequence should be adjusted by the same amount."""
        original = numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=10, magnitude=3,
            columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        nonzero_diffs = diffs[diffs.abs() > 1e-10]
        if len(nonzero_diffs) > 10:
            assert nonzero_diffs.nunique() == 1, \
                "All adjusted values should be shifted by the same amount"

    def test_sequence_is_consecutive(self, numeric_df):
        """The adjusted rows should be consecutive (contiguous block)."""
        original = numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=10, magnitude=3,
            columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        changed_indices = diffs[diffs.abs() > 1e-10].index.tolist()
        if len(changed_indices) > 1:
            for i in range(1, len(changed_indices)):
                assert changed_indices[i] == changed_indices[i - 1] + 1, \
                    "Changed indices should be consecutive"


class TestAddSequentialAnomalyParameters:
    """Tests for parameter handling."""

    def test_default_sequence_size(self, numeric_df):
        """Default sequence_size should be 10."""
        original = numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        changed_count = (diffs.abs() > 1e-10).sum()
        assert changed_count <= 10

    def test_default_magnitude(self, numeric_df):
        """Default magnitude should be 3."""
        original = numeric_df.copy()
        std_val = original["temperature"].std()
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=5, columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        nonzero_diffs = diffs[diffs.abs() > 1e-10]
        if len(nonzero_diffs) > 0:
            expected_shift = std_val * 3
            actual_shift = nonzero_diffs.iloc[0]
            assert abs(actual_shift - expected_shift) < 1e-6

    def test_default_direction_is_positive(self, small_numeric_df):
        """Default direction should be 'positive'."""
        original = small_numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            small_numeric_df, sequence_size=3, magnitude=3, columns="values"
        )
        changed_mask = result["values"] != original["values"]
        if changed_mask.any():
            for idx in result.index[changed_mask]:
                assert result.loc[idx, "values"] > original.loc[idx, "values"]

    def test_columns_none_selects_all_numeric(self, numeric_df):
        """When columns=None, all numeric columns should be affected."""
        original = numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(numeric_df, sequence_size=5, magnitude=3)
        numeric_cols = original.select_dtypes(include="number").columns
        for col in numeric_cols:
            diffs = result[col] - original[col]
            changed = (diffs.abs() > 1e-10).sum()
            assert changed > 0, f"Column {col} should have been modified"

    def test_single_column_string(self, numeric_df):
        """Passing a single column name as a string should work."""
        result = add_sequential_anomaly(
            numeric_df, sequence_size=5, magnitude=3, columns="temperature"
        )
        assert isinstance(result, pd.DataFrame)

    def test_multiple_columns_list(self, numeric_df):
        """Passing multiple columns as a list should work."""
        original = numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=5, magnitude=3,
            columns=["temperature", "pressure"]
        )
        for col in ["temperature", "pressure"]:
            diffs = result[col] - original[col]
            assert (diffs.abs() > 1e-10).any()


class TestAddSequentialAnomalySequenceSizeCap:
    """Tests for sequence_size capping at 10% of DataFrame length."""

    def test_sequence_size_capped_at_10_percent(self, numeric_df):
        """sequence_size should be silently capped at 10% of len(df)."""
        original = numeric_df.copy()
        max_allowed = len(numeric_df) // 10  # 20 for 200-row df
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=100, magnitude=3,
            columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        changed_count = (diffs.abs() > 1e-10).sum()
        assert changed_count <= max_allowed

    def test_sequence_size_at_exactly_10_percent(self, numeric_df):
        """sequence_size exactly at 10% should be allowed."""
        original = numeric_df.copy()
        cap = len(numeric_df) // 10
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=cap, magnitude=3,
            columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        changed_count = (diffs.abs() > 1e-10).sum()
        assert changed_count == cap


class TestAddSequentialAnomalyStartIndex:
    """Tests for random starting index selection."""

    def test_sequence_does_not_clip_end(self, numeric_df):
        """The sequence should not extend past the end of the DataFrame."""
        original = numeric_df.copy()
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=10, magnitude=3,
            columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        changed_indices = diffs[diffs.abs() > 1e-10].index.tolist()
        if changed_indices:
            assert max(changed_indices) < len(numeric_df)

    def test_start_index_range(self, numeric_df):
        """Starting index should be between 0 and n - sequence_size."""
        original = numeric_df.copy()
        seq_size = 10
        random.seed(42)
        result = add_sequential_anomaly(
            numeric_df, sequence_size=seq_size, magnitude=3,
            columns="temperature", direction="positive"
        )
        diffs = result["temperature"] - original["temperature"]
        changed_indices = diffs[diffs.abs() > 1e-10].index.tolist()
        if changed_indices:
            start_idx = min(changed_indices)
            assert start_idx >= 0
            assert start_idx <= len(numeric_df) - seq_size


class TestAddSequentialAnomalyColumnValidation:
    """Tests for column type validation."""

    def test_non_numeric_column_raises_error(self, numeric_df):
        """Passing a non-numeric column should raise an error."""
        with pytest.raises((TypeError, ValueError)):
            add_sequential_anomaly(
                numeric_df, sequence_size=5, magnitude=3,
                columns="label", direction="positive"
            )

    def test_nonexistent_column_raises_error(self, numeric_df):
        """Passing a nonexistent column should raise a ValueError."""
        with pytest.raises(ValueError):
            add_sequential_anomaly(
                numeric_df, sequence_size=5, magnitude=3,
                columns="nonexistent", direction="positive"
            )

    def test_invalid_columns_type_raises_error(self, numeric_df):
        """Passing an invalid type for columns should raise a TypeError."""
        with pytest.raises(TypeError):
            add_sequential_anomaly(
                numeric_df, sequence_size=5, magnitude=3,
                columns=123, direction="positive"
            )


class TestAddSequentialAnomalyEdgeCases:
    """Tests for edge cases."""

    def test_empty_dataframe(self):
        """add_sequential_anomaly should handle an empty DataFrame."""
        empty_df = pd.DataFrame({"values": pd.Series(dtype=float)})
        result = add_sequential_anomaly(empty_df, sequence_size=5, magnitude=3)
        assert result.empty

    def test_non_dataframe_raises_error(self):
        """Passing a non-DataFrame should raise a TypeError."""
        with pytest.raises(TypeError):
            add_sequential_anomaly("not_a_dataframe", sequence_size=5, magnitude=3)

    def test_preserves_non_targeted_columns(self, numeric_df):
        """Non-targeted columns should be unaffected."""
        original_labels = numeric_df["label"].copy()
        result = add_sequential_anomaly(
            numeric_df, sequence_size=5, magnitude=3,
            columns="temperature", direction="positive"
        )
        pd.testing.assert_series_equal(result["label"], original_labels)

    def test_direction_must_be_positive_or_negative(self, numeric_df):
        """Invalid direction values should raise an error."""
        with pytest.raises((ValueError, KeyError)):
            add_sequential_anomaly(
                numeric_df, sequence_size=5, magnitude=3,
                columns="temperature", direction="sideways"
            )
