import pytest
import random
import pandas as pd
import numpy as np
from .main import swap_dates


@pytest.fixture
def datetime_df():
    """DataFrame with datetime columns suitable for swap_dates testing."""
    dates = pd.to_datetime([
        "2024-01-03",  # day=3, eligible (day <= 12)
        "2024-02-05",  # day=5, eligible
        "2024-03-08",  # day=8, eligible
        "2024-04-11",  # day=11, eligible
        "2024-05-12",  # day=12, eligible
        "2024-06-15",  # day=15, NOT eligible (day > 12)
        "2024-07-20",  # day=20, NOT eligible
        "2024-08-25",  # day=25, NOT eligible
        "2024-09-28",  # day=28, NOT eligible
        "2024-10-30",  # day=30, NOT eligible
    ])
    return pd.DataFrame({
        "event_date": dates,
        "backup_date": dates.copy(),
        "name": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"],
        "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    })


@pytest.fixture
def all_eligible_df():
    """DataFrame where all dates have day <= 12."""
    dates = pd.to_datetime([
        "2024-01-02",
        "2024-02-03",
        "2024-03-04",
        "2024-04-05",
        "2024-05-06",
        "2024-06-07",
        "2024-07-08",
        "2024-08-09",
        "2024-09-10",
        "2024-10-11",
    ])
    return pd.DataFrame({"date_col": dates})


@pytest.fixture
def no_eligible_df():
    """DataFrame where no dates have day <= 12."""
    dates = pd.to_datetime([
        "2024-01-13",
        "2024-02-14",
        "2024-03-15",
        "2024-04-16",
        "2024-05-17",
        "2024-06-18",
        "2024-07-19",
        "2024-08-20",
        "2024-09-21",
        "2024-10-22",
    ])
    return pd.DataFrame({"date_col": dates})


class TestSwapDatesBasicBehavior:
    """Tests for the core swap behavior of swap_dates."""

    def test_returns_dataframe(self, datetime_df):
        """swap_dates should return a DataFrame."""
        result = swap_dates(datetime_df, columns="event_date", sample_size=5)
        assert isinstance(result, pd.DataFrame)

    def test_output_column_is_datetime(self, datetime_df):
        """The output column should remain a datetime type."""
        result = swap_dates(datetime_df, columns="event_date", sample_size=5)
        assert pd.api.types.is_datetime64_any_dtype(result["event_date"])

    def test_swap_month_and_day(self):
        """When a date is swapped, month and day should be exchanged."""
        df = pd.DataFrame({
            "date": pd.to_datetime(["2024-01-03"]),  # Jan 3 -> should become Mar 1
        })
        random.seed(42)
        result = swap_dates(df, columns="date", sample_size=1)
        swapped_date = result["date"].iloc[0]
        assert swapped_date.month == 3
        assert swapped_date.day == 1

    def test_only_eligible_dates_swapped(self, datetime_df):
        """Only dates with day <= 12 should be swapped."""
        original = datetime_df.copy()
        result = swap_dates(datetime_df, columns="event_date", sample_size=10)
        for idx in result.index:
            orig_day = original.loc[idx, "event_date"].day
            if orig_day > 12:
                assert result.loc[idx, "event_date"] == original.loc[idx, "event_date"], \
                    f"Row {idx} with day={orig_day} should not have been swapped"

    def test_no_swaps_when_no_eligible_dates(self, no_eligible_df):
        """When no dates have day <= 12, none should be swapped."""
        original = no_eligible_df.copy()
        result = swap_dates(no_eligible_df, columns="date_col", sample_size=10)
        pd.testing.assert_frame_equal(result, original)

    def test_all_eligible_dates_can_be_swapped(self, all_eligible_df):
        """When all dates are eligible and sample_size covers all, all can be swapped."""
        original = all_eligible_df.copy()
        result = swap_dates(all_eligible_df, columns="date_col", sample_size=10)
        swapped_count = 0
        for idx in result.index:
            if result.loc[idx, "date_col"] != original.loc[idx, "date_col"]:
                swapped_count += 1
        assert swapped_count > 0


class TestSwapDatesSampleSize:
    """Tests for sample_size parameter behavior."""

    def test_sample_size_limits_rows_selected(self, all_eligible_df):
        """sample_size determines how many rows are randomly selected first."""
        random.seed(0)
        result = swap_dates(all_eligible_df, columns="date_col", sample_size=3)
        original = pd.DataFrame({
            "date_col": pd.to_datetime([
        "2024-01-02",
        "2024-02-03",
        "2024-03-04",
        "2024-04-05",
        "2024-05-06",
        "2024-06-07",
        "2024-07-08",
        "2024-08-09",
        "2024-09-10",
        "2024-10-11",
    ])
        })
        changed_count = 0
        for idx in result.index:
            if result.loc[idx, "date_col"] != original.loc[idx, "date_col"]:
                changed_count += 1
        assert changed_count <= 3

    def test_default_sample_size(self):
        """When sample_size is None, it should default to random.randint(len(df)//100, len(df)//10)."""
        dates = pd.to_datetime([f"2024-01-{str(d).zfill(2)}" for d in range(1, 11)] * 10)
        df = pd.DataFrame({"date": dates})
        result = swap_dates(df, columns="date")
        assert isinstance(result, pd.DataFrame)

    def test_sample_size_zero_swaps_nothing(self, all_eligible_df):
        """With sample_size=0, no rows should be swapped."""
        original = all_eligible_df.copy()
        result = swap_dates(all_eligible_df, columns="date_col", sample_size=0)
        pd.testing.assert_frame_equal(result, original)


class TestSwapDatesColumnSelection:
    """Tests for column parameter behavior."""

    def test_single_column_string(self, datetime_df):
        """Passing a single column name as a string should work."""
        result = swap_dates(datetime_df, columns="event_date", sample_size=5)
        assert pd.api.types.is_datetime64_any_dtype(result["event_date"])

    def test_multiple_columns_list(self, datetime_df):
        """Passing multiple datetime columns as a list should work."""
        result = swap_dates(datetime_df, columns=["event_date", "backup_date"], sample_size=5)
        assert pd.api.types.is_datetime64_any_dtype(result["event_date"])
        assert pd.api.types.is_datetime64_any_dtype(result["backup_date"])

    def test_columns_none_selects_all_datetime(self, datetime_df):
        """When columns=None, all datetime columns should be targeted."""
        result = swap_dates(datetime_df, sample_size=5)
        assert pd.api.types.is_datetime64_any_dtype(result["event_date"])
        assert pd.api.types.is_datetime64_any_dtype(result["backup_date"])

    def test_non_datetime_column_raises_error(self, datetime_df):
        """Passing a non-datetime column should raise a TypeError."""
        with pytest.raises(TypeError):
            swap_dates(datetime_df, columns="name", sample_size=5)

    def test_nonexistent_column_raises_error(self, datetime_df):
        """Passing a column that doesn't exist should raise a ValueError."""
        with pytest.raises(ValueError):
            swap_dates(datetime_df, columns="nonexistent", sample_size=5)


class TestSwapDatesEdgeCases:
    """Tests for edge cases."""

    def test_empty_dataframe(self):
        """swap_dates should handle an empty DataFrame."""
        empty_df = pd.DataFrame({"date": pd.to_datetime([])})
        result = swap_dates(empty_df, columns="date", sample_size=0)
        assert result.empty

    def test_non_dataframe_raises_error(self):
        """Passing a non-DataFrame should raise a TypeError."""
        with pytest.raises(TypeError):
            swap_dates("not_a_dataframe", columns="date", sample_size=5)

    def test_invalid_columns_type_raises_error(self, datetime_df):
        """Passing an invalid type for columns should raise a TypeError."""
        with pytest.raises(TypeError):
            swap_dates(datetime_df, columns=123, sample_size=5)

    def test_date_where_swap_would_be_invalid(self):
        """Dates like Jan 31 (day=31 > 12) should NOT be swapped."""
        df = pd.DataFrame({
            "date": pd.to_datetime(["2024-01-31"]),
        })
        original = df.copy()
        result = swap_dates(df, columns="date", sample_size=1)
        assert result["date"].iloc[0] == original["date"].iloc[0]

    def test_preserves_non_targeted_columns(self, datetime_df):
        """Non-date columns should be unaffected."""
        original_names = datetime_df["name"].copy()
        original_values = datetime_df["value"].copy()
        result = swap_dates(datetime_df, columns="event_date", sample_size=5)
        pd.testing.assert_series_equal(result["name"], original_names)
        pd.testing.assert_series_equal(result["value"], original_values)

    def test_same_month_and_day_date(self):
        """A date like March 3 (03-03) should look the same after swap."""
        df = pd.DataFrame({
            "date": pd.to_datetime(["2024-03-03"]),
        })
        original = df.copy()
        result = swap_dates(df, columns="date", sample_size=1)
        assert result["date"].iloc[0] == original["date"].iloc[0]
