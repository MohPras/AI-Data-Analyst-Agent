
import pandas as pd

from app.services.preprocessing_service import (
    create_working_copy,
    remove_duplicates,
    get_data_summary,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Duplicate Removal Test")
    print("=" * 50)

    df = create_working_copy("sales_dirty.csv")

    original = df.copy(deep=True)

    # Test 1: Keep First
    print("\n1. Keep First")

    result = remove_duplicates(
        df,
        keep="first"
    )

    assert len(result) == 10
    assert result.duplicated().sum() == 0

    print(f"Rows before: {len(df)}")
    print(f"Rows after: {len(result)}")

    # Test 2: Keep Last
    print("\n2. Keep Last")

    result = remove_duplicates(
        df,
        keep="last"
    )

    assert len(result) == 10
    assert result.duplicated().sum() == 0
    assert result.iloc[-1]["order_id"] == "ORD002"

    print(f"Rows after: {len(result)}")
    print("Keep last successful.")

    # Test 3: Remove All Duplicates
    print("\n3. Remove All Duplicates")

    result = remove_duplicates(
        df,
        keep="all"
    )

    assert len(result) == 8
    assert result.duplicated().sum() == 0

    assert "ORD001" not in result["order_id"].values
    assert "ORD002" not in result["order_id"].values

    print(f"Rows after: {len(result)}")

    # Test 4: Duplicate by Column
    print("\n4. Duplicate by Column")

    result = remove_duplicates(
        df,
        columns=["order_id"],
        keep="first"
    )

    assert len(result) == 10
    assert result["order_id"].is_unique

    print("Column-based duplicate removal successful.")

    # Test 5: Different Rows with Same ID
    print("\n5. Different Rows with Same ID")

    sample = pd.DataFrame({
        "order_id": ["A", "A", "B"],
        "quantity": [10, 20, 30]
    })

    first = remove_duplicates(
        sample,
        columns=["order_id"],
        keep="first"
    )

    last = remove_duplicates(
        sample,
        columns=["order_id"],
        keep="last"
    )

    assert first.iloc[0]["quantity"] == 10
    assert last.iloc[0]["quantity"] == 20

    print("Keep first and keep last verified.")

    # Test 6: Invalid Strategy
    print("\n6. Invalid Strategy")

    try:
        remove_duplicates(
            df,
            keep="invalid"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid strategy accepted.")

    # Test 7: Invalid Column
    print("\n7. Invalid Column")

    try:
        remove_duplicates(
            df,
            columns=["salary"]
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid column accepted.")

    # Test 8: Clean Dataset
    print("\n8. Clean Dataset")

    clean_df = create_working_copy("sales.csv")

    result = remove_duplicates(clean_df)

    pd.testing.assert_frame_equal(clean_df, result)

    print("Clean dataset remains unchanged.")

    # Test 9: Original Data Protection
    print("\n9. Original Data Protection")

    pd.testing.assert_frame_equal(df, original)

    summary = get_data_summary(df)

    assert summary["total_rows"] == 12
    assert summary["duplicate_rows"] == 2

    print("Original DataFrame remains unchanged.")

    print("\n" + "=" * 50)
    print("All duplicate removal tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()



def convert_data_type(
    df: pd.DataFrame,
    column: str,
    target_type: str,
    errors: str = "raise",
    date_format: str | None = None
) -> pd.DataFrame:
    """Mengubah tipe data pada kolom dataset."""

    validate_columns(df, [column])

    supported_types = {
        "integer",
        "float",
        "string",
        "boolean",
        "datetime"
    }

    if target_type not in supported_types:
        raise ValueError(
            f"Tipe data '{target_type}' tidak didukung."
        )

    if errors not in {"raise", "coerce"}:
        raise ValueError(
            f"Error strategy '{errors}' tidak didukung."
        )

    result = df.copy(deep=True)

    series = result[column]

    if target_type in {"integer", "float"}:

        numeric = pd.to_numeric(
            series,
            errors=errors
        )

        invalid = numeric.isin(
            [float("inf"), float("-inf")]
        )

        if target_type == "integer":
            invalid = invalid | (
                numeric.notna() & (numeric % 1 != 0)
            )

        if invalid.any():

            if errors == "raise":
                raise ValueError(
                    f"Kolom '{column}' memiliki "
                    "nilai numerik yang tidak valid "
                    f"untuk tipe {target_type}."
                )

            numeric = numeric.mask(invalid)

        if target_type == "integer":
            result[column] = numeric.astype("Int64")
        else:
            result[column] = numeric.astype("Float64")

    elif target_type == "string":

        result[column] = series.astype("string")

    elif target_type == "boolean":

        boolean_mapping = {
            "true": True,
            "false": False,
            "1": True,
            "0": False,
            "1.0": True,
            "0.0": False,
            "yes": True,
            "no": False,
            "y": True,
            "n": False
        }

        normalized = (
            series.astype("string")
            .str.strip()
            .str.lower()
        )

        converted = normalized.map(boolean_mapping)

        invalid = (
            series.notna() & converted.isna()
        )

        if errors == "raise" and invalid.any():
            raise ValueError(
                f"Kolom '{column}' memiliki "
                "nilai boolean yang tidak valid."
            )

        result[column] = converted.astype("boolean")

    elif target_type == "datetime":

        result[column] = pd.to_datetime(
            series,
            format=date_format,
            errors=errors
        )

    return result
