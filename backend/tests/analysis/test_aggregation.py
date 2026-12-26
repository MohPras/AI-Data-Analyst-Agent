
import json

import pandas as pd
import pytest

from app.services.dataset_service import load_dataset
from app.services.analysis_service import (
    aggregate_dataset,
)


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "value": [10, 20, 30, 40, 50],
        "category": ["A", "B", "A", "C", "B"]
    })


@pytest.mark.parametrize(
    "operation, expected",
    [
        ("sum", 150),
        ("count", 5),
        ("size", 5),
        ("mean", 30),
        ("median", 30),
        ("min", 10),
        ("max", 50),
        ("std", 14.1421356237),
        ("var", 200),
        ("nunique", 5),
        ("first", 10),
        ("last", 50)
    ]
)
def test_supported_aggregations(
    sample_df,
    operation,
    expected
):
    result = aggregate_dataset(
        sample_df,
        [{
            "column": "value",
            "operation": operation
        }]
    )

    assert result["results"][
        f"value_{operation}"
    ] == pytest.approx(expected)


def test_multiple_aggregations():

    df = load_dataset("sales.csv")

    result = aggregate_dataset(
        df,
        [
            {
                "column": "quantity",
                "operation": "sum",
                "alias": "total_quantity"
            },
            {
                "column": "quantity",
                "operation": "mean",
                "alias": "average_quantity"
            },
            {
                "column": "product",
                "operation": "nunique",
                "alias": "unique_products"
            }
        ]
    )

    assert result["total_aggregations"] == 3

    assert result["results"] == {
        "total_quantity": 38,
        "average_quantity": 3.8,
        "unique_products": 5
    }


def test_missing_values():

    df = load_dataset("sales_dirty.csv")

    result = aggregate_dataset(
        df,
        [
            {
                "column": "quantity",
                "operation": "count"
            },
            {
                "column": "quantity",
                "operation": "size"
            }
        ]
    )

    assert result["results"] == {
        "quantity_count": 11,
        "quantity_size": 12
    }


def test_categorical_aggregation(sample_df):

    result = aggregate_dataset(
        sample_df,
        [
            {
                "column": "category",
                "operation": "nunique"
            },
            {
                "column": "category",
                "operation": "first"
            },
            {
                "column": "category",
                "operation": "last"
            }
        ]
    )

    assert result["results"] == {
        "category_nunique": 3,
        "category_first": "A",
        "category_last": "B"
    }


def test_sample_variance(sample_df):

    result = aggregate_dataset(
        sample_df,
        [{
            "column": "value",
            "operation": "var"
        }],
        ddof=1
    )

    assert result["results"]["value_var"] == 250


def test_all_missing_values():

    df = pd.DataFrame({
        "value": [float("nan"), float("nan")]
    })

    result = aggregate_dataset(
        df,
        [
            {
                "column": "value",
                "operation": "sum"
            },
            {
                "column": "value",
                "operation": "mean"
            },
            {
                "column": "value",
                "operation": "count"
            }
        ]
    )

    assert result["results"] == {
        "value_sum": None,
        "value_mean": None,
        "value_count": 0
    }


def test_invalid_operation(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(
            sample_df,
            [{
                "column": "value",
                "operation": "invalid"
            }]
        )


def test_invalid_column(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(
            sample_df,
            [{
                "column": "salary",
                "operation": "sum"
            }]
        )


def test_non_numeric_column(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(
            sample_df,
            [{
                "column": "category",
                "operation": "mean"
            }]
        )


def test_duplicate_alias(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(
            sample_df,
            [
                {
                    "column": "value",
                    "operation": "sum",
                    "alias": "result"
                },
                {
                    "column": "value",
                    "operation": "mean",
                    "alias": "result"
                }
            ]
        )


def test_empty_alias(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(
            sample_df,
            [{
                "column": "value",
                "operation": "sum",
                "alias": ""
            }]
        )


def test_empty_aggregations(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(sample_df, [])


def test_invalid_ddof(sample_df):

    with pytest.raises(ValueError):
        aggregate_dataset(
            sample_df,
            [{
                "column": "value",
                "operation": "std"
            }],
            ddof=2
        )


def test_infinite_values():

    df = pd.DataFrame({
        "value": [10, float("inf"), 20]
    })

    with pytest.raises(ValueError):
        aggregate_dataset(
            df,
            [{
                "column": "value",
                "operation": "sum"
            }]
        )


def test_datetime_aggregation():

    df = pd.DataFrame({
        "date": pd.to_datetime([
            "2026-01-01",
            "2026-01-02"
        ])
    })

    result = aggregate_dataset(
        df,
        [{
            "column": "date",
            "operation": "min"
        }]
    )

    assert result["results"]["date_min"] == (
        "2026-01-01T00:00:00"
    )


def test_json_serialization(sample_df):

    result = aggregate_dataset(
        sample_df,
        [{
            "column": "value",
            "operation": "mean"
        }]
    )

    serialized = json.dumps(
        result,
        allow_nan=False
    )

    assert isinstance(serialized, str)


def test_dataframe_protection(sample_df):

    original = sample_df.copy(deep=True)

    aggregate_dataset(
        sample_df,
        [{
            "column": "value",
            "operation": "sum"
        }]
    )

    pd.testing.assert_frame_equal(
        sample_df,
        original
    )
