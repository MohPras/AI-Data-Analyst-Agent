
from pprint import pprint

import pandas as pd
import pytest

from app.services.dataset_service import load_dataset

from app.services.analysis_service import (
    validate_dataframe,
    validate_columns,
    validate_numeric_columns,
    get_numeric_columns,
    get_categorical_columns,
    get_analysis_summary,
)


def test_validate_dataframe():
    df = load_dataset("sales.csv")

    validate_dataframe(df)


def test_empty_dataframe():
    df = pd.DataFrame()

    with pytest.raises(ValueError):
        validate_dataframe(df)


def test_invalid_dataframe():
    with pytest.raises(TypeError):
        validate_dataframe([1, 2, 3])


def test_duplicate_column_names():
    df = pd.DataFrame(
        [[1, 2]],
        columns=["price", "price"]
    )

    with pytest.raises(ValueError):
        validate_dataframe(df)


def test_validate_columns():
    df = load_dataset("sales.csv")

    validate_columns(
        df,
        ["quantity", "price"]
    )


def test_invalid_column():
    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        validate_columns(df, ["salary"])


def test_validate_numeric_columns():
    df = load_dataset("sales.csv")

    validate_numeric_columns(
        df,
        ["quantity", "price"]
    )


def test_invalid_numeric_column():
    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        validate_numeric_columns(
            df,
            ["product"]
        )


def test_empty_numeric_columns():
    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        validate_numeric_columns(df, [])


def test_get_numeric_columns():
    df = load_dataset("sales.csv")

    result = get_numeric_columns(df)

    assert result == [
        "quantity",
        "price"
    ]


def test_get_categorical_columns():
    df = load_dataset("sales.csv")

    result = get_categorical_columns(df)

    assert result == [
        "order_id",
        "date",
        "product",
        "category",
        "region"
    ]


def test_boolean_column():
    df = pd.DataFrame({
        "quantity": [1, 2],
        "active": [True, False]
    })

    assert get_numeric_columns(df) == ["quantity"]
    assert "active" in get_categorical_columns(df)

    with pytest.raises(ValueError):
        validate_numeric_columns(df, ["active"])


def test_analysis_summary():
    df = load_dataset("sales.csv")

    result = get_analysis_summary(df)

    assert result["total_rows"] == 10
    assert result["total_columns"] == 7
    assert result["total_missing_values"] == 0
    assert result["duplicate_rows"] == 0

    pprint(result)


def test_dirty_dataset_summary():
    df = load_dataset("sales_dirty.csv")

    result = get_analysis_summary(df)

    assert result["total_rows"] == 12
    assert result["total_columns"] == 7
    assert result["total_missing_values"] == 3
    assert result["duplicate_rows"] == 2

    pprint(result)


def test_datetime_columns():
    df = load_dataset("sales.csv")

    df["date"] = pd.to_datetime(df["date"])

    result = get_analysis_summary(df)

    assert result["datetime_columns"] == ["date"]
    assert "date" not in result["categorical_columns"]


def test_dataframe_protection():
    df = load_dataset("sales_dirty.csv")

    original = df.copy(deep=True)

    get_numeric_columns(df)
    get_categorical_columns(df)
    get_analysis_summary(df)

    pd.testing.assert_frame_equal(
        df,
        original
    )
