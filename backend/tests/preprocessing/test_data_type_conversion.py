
import pandas as pd

from app.services.preprocessing_service import (
    create_working_copy,
    convert_data_type,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Data Type Conversion Test")
    print("=" * 50)

    df = create_working_copy("sales_dirty.csv")
    original = df.copy(deep=True)

    # Test 1: Integer Conversion
    print("\n1. Integer Conversion")

    result = convert_data_type(
        df, "quantity", "integer"
    )

    assert str(result["quantity"].dtype) == "Int64"
    assert result.loc[0, "quantity"] == 2
    assert pd.isna(result.loc[2, "quantity"])

    print(result["quantity"].dtype)

    # Test 2: Float Conversion
    print("\n2. Float Conversion")

    result = convert_data_type(
        df, "price", "float"
    )

    assert str(result["price"].dtype) == "Float64"
    assert result.loc[0, "price"] == 8500000.0
    assert pd.isna(result.loc[3, "price"])

    print(result["price"].dtype)

    # Test 3: String Conversion
    print("\n3. String Conversion")

    result = convert_data_type(
        df, "quantity", "string"
    )

    assert str(result["quantity"].dtype) == "string"
    assert isinstance(result.loc[0, "quantity"], str)
    assert pd.isna(result.loc[2, "quantity"])

    print(result["quantity"].dtype)

    # Test 4: Datetime Conversion
    print("\n4. Datetime Conversion")

    result = convert_data_type(
        df,
        "date",
        "datetime",
        date_format="%Y-%m-%d"
    )

    assert pd.api.types.is_datetime64_any_dtype(
        result["date"]
    )

    assert result.loc[0, "date"] == pd.Timestamp(
        "2026-01-01"
    )

    print(result["date"].dtype)

    # Test 5: Boolean Conversion
    print("\n5. Boolean Conversion")

    sample = pd.DataFrame({
        "active": [
            "yes", "no", "true", "false",
            "1", "0", None
        ]
    })

    result = convert_data_type(
        sample, "active", "boolean"
    )

    expected = pd.Series(
        [True, False, True, False, True, False, pd.NA],
        dtype="boolean",
        name="active"
    )

    pd.testing.assert_series_equal(
        result["active"],
        expected
    )

    print(result)

    # Test 6: Invalid Value - Raise
    print("\n6. Invalid Value - Raise")

    sample = pd.DataFrame({
        "amount": ["100", "abc", "200"]
    })

    try:
        convert_data_type(
            sample, "amount", "integer"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid value accepted.")

    # Test 7: Invalid Value - Coerce
    print("\n7. Invalid Value - Coerce")

    result = convert_data_type(
        sample,
        "amount",
        "integer",
        errors="coerce"
    )

    assert result.loc[0, "amount"] == 100
    assert pd.isna(result.loc[1, "amount"])
    assert result.loc[2, "amount"] == 200

    print(result)

    # Test 8: Invalid Target Type
    print("\n8. Invalid Target Type")

    try:
        convert_data_type(
            df, "quantity", "invalid"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid type accepted.")

    # Test 9: Invalid Column
    print("\n9. Invalid Column")

    try:
        convert_data_type(
            df, "salary", "integer"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid column accepted.")

    # Test 10: Fractional Integer Conversion
    print("\n10. Fractional Integer Conversion")

    sample = pd.DataFrame({
        "amount": [10.0, 20.5, 30.0]
    })

    try:
        convert_data_type(
            sample, "amount", "integer"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Fractional value accepted.")

    result = convert_data_type(
        sample,
        "amount",
        "integer",
        errors="coerce"
    )

    assert pd.isna(result.loc[1, "amount"])

    print("Fractional value handling successful.")

    # Test 11: Original Data Protection
    print("\n11. Original Data Protection")

    pd.testing.assert_frame_equal(df, original)

    print("Original DataFrame remains unchanged.")

    print("\n" + "=" * 50)
    print("All data type conversion tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
