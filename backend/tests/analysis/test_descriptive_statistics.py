
import json

import pandas as pd
import pytest

from app.services.dataset_service import load_dataset
from app.services.analysis_service import (
    descriptive_statistics,
)


def test_all_numeric_columns():

    df = load_dataset("sales.csv")

    result = descriptive_statistics(df)

    assert result["analyzed_columns"] == [
        "quantity",
        "price"
    ]


def test_single_column():

    df = load_dataset("sales.csv")

    result = descriptive_statistics(
        df,
        columns=["quantity"]
    )

    assert result["analyzed_columns"] == [
        "quantity"
    ]


def test_basic_statistics():

    df = load_dataset("sales.csv")

    result = descriptive_statistics(
        df,
        columns=["quantity"]
    )

    stats = result["statistics"]["quantity"]

    assert stats["count"] == 10
    assert stats["missing"] == 0
    assert stats["sum"] == 38
    assert stats["mean"] == pytest.approx(3.8)
    assert stats["median"] == 3
    assert stats["mode"] == [2]
    assert stats["min"] == 1
    assert stats["max"] == 10
    assert stats["range"] == 9


def test_quartiles():

    df = pd.DataFrame({
        "value": [10, 20, 30, 40, 50]
    })

    result = descriptive_statistics(df)

    stats = result["statistics"]["value"]

    assert stats["q1"] == 20
    assert stats["q2"] == 30
    assert stats["q3"] == 40
    assert stats["iqr"] == 20


def test_population_statistics():

    df = pd.DataFrame({
        "value": [10, 20, 30, 40, 50]
    })

    result = descriptive_statistics(
        df,
        ddof=0
    )

    stats = result["statistics"]["value"]

    assert stats["variance"] == pytest.approx(200)
    assert stats["std"] == pytest.approx(
        14.1421356237
    )


def test_sample_statistics():

    df = pd.DataFrame({
        "value": [10, 20, 30, 40, 50]
    })

    result = descriptive_statistics(
        df,
        ddof=1
    )

    stats = result["statistics"]["value"]

    assert stats["variance"] == pytest.approx(250)
    assert stats["std"] == pytest.approx(
        15.8113883008
    )


def test_missing_values():

    df = load_dataset("sales_dirty.csv")

    result = descriptive_statistics(
        df,
        columns=["quantity"]
    )

    stats = result["statistics"]["quantity"]

    assert stats["count"] == 11
    assert stats["missing"] == 1


def test_all_missing_values():

    df = pd.DataFrame({
        "value": [float("nan"), float("nan")]
    })

    result = descriptive_statistics(df)

    stats = result["statistics"]["value"]

    assert stats["count"] == 0
    assert stats["missing"] == 2
    assert stats["mean"] is None
    assert stats["median"] is None
    assert stats["sum"] is None
    assert stats["mode"] == []


def test_multiple_modes():

    df = pd.DataFrame({
        "value": [1, 1, 2, 2, 3]
    })

    result = descriptive_statistics(df)

    assert result["statistics"]["value"]["mode"] == [
        1, 2
    ]


def test_single_value():

    df = pd.DataFrame({
        "value": [10]
    })

    result = descriptive_statistics(
        df,
        ddof=1
    )

    stats = result["statistics"]["value"]

    assert stats["mean"] == 10
    assert stats["std"] is None
    assert stats["variance"] is None


def test_invalid_column():

    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        descriptive_statistics(
            df,
            columns=["salary"]
        )


def test_non_numeric_column():

    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        descriptive_statistics(
            df,
            columns=["product"]
        )


def test_invalid_ddof():

    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        descriptive_statistics(df, ddof=2)


def test_empty_columns():

    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        descriptive_statistics(df, columns=[])


def test_duplicate_columns():

    df = load_dataset("sales.csv")

    with pytest.raises(ValueError):
        descriptive_statistics(
            df,
            columns=["quantity", "quantity"]
        )


def test_infinite_values():

    df = pd.DataFrame({
        "value": [10, float("inf"), 20]
    })

    with pytest.raises(ValueError):
        descriptive_statistics(df)


def test_json_serialization():

    df = load_dataset("sales_dirty.csv")

    result = descriptive_statistics(df)

    serialized = json.dumps(
        result,
        allow_nan=False
    )

    assert isinstance(serialized, str)


def test_dataframe_protection():

    df = load_dataset("sales_dirty.csv")

    original = df.copy(deep=True)

    descriptive_statistics(df)

    pd.testing.assert_frame_equal(
        df,
        original
    )
