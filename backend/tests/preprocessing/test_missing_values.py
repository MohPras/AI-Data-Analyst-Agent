
from math import isclose

import pandas as pd

from app.services.preprocessing_service import (
    create_working_copy,
    handle_missing_values,
    get_data_summary,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Missing Value Handling Test")
    print("=" * 50)

    df = create_working_copy("sales_dirty.csv")

    original = df.copy(deep=True)

    # Test 1: Drop
    print("\n1. Drop Missing Values")

    result = handle_missing_values(
        df,
        ["quantity", "price", "region"],
        "drop"
    )

    assert len(result) == 9
    assert result.isna().sum().sum() == 0

    print(f"Rows before: {len(df)}")
    print(f"Rows after: {len(result)}")

    # Test 2: Mean
    print("\n2. Mean Strategy")

    result = handle_missing_values(
        df,
        ["quantity"],
        "mean"
    )

    assert isclose(
        result.loc[2, "quantity"],
        df["quantity"].mean()
    )

    print(result.loc[2, "quantity"])

    # Test 3: Median
    print("\n3. Median Strategy")

    result = handle_missing_values(
        df,
        ["quantity", "price"],
        "median"
    )

    assert result.loc[2, "quantity"] == 3
    assert result.loc[3, "price"] == df["price"].median()

    print("Median strategy successful.")

    # Test 4: Mode
    print("\n4. Mode Strategy")

    result = handle_missing_values(
        df,
        ["region"],
        "mode"
    )

    assert result.loc[4, "region"] == "Jakarta"

    print(result.loc[4, "region"])

    # Test 5: Constant
    print("\n5. Constant Strategy")

    result = handle_missing_values(
        df,
        ["region"],
        "constant",
        fill_value="Unknown"
    )

    assert result.loc[4, "region"] == "Unknown"

    print(result.loc[4, "region"])

    # Test 6: Forward Fill
    print("\n6. Forward Fill Strategy")

    result = handle_missing_values(
        df,
        ["quantity"],
        "ffill"
    )

    assert result.loc[2, "quantity"] == 5

    print(result.loc[2, "quantity"])

    # Test 7: Backward Fill
    print("\n7. Backward Fill Strategy")

    result = handle_missing_values(
        df,
        ["quantity"],
        "bfill"
    )

    assert result.loc[2, "quantity"] == 2

    print(result.loc[2, "quantity"])

    # Test 8: Invalid Strategy
    print("\n8. Invalid Strategy")

    try:
        handle_missing_values(
            df,
            ["quantity"],
            "invalid"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid strategy accepted.")

    # Test 9: Invalid Data Type
    print("\n9. Invalid Data Type")

    try:
        handle_missing_values(
            df,
            ["region"],
            "mean"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid data type accepted.")

    # Test 10: Original Data Protection
    print("\n10. Original Data Protection")

    pd.testing.assert_frame_equal(df, original)

    summary = get_data_summary(df)

    assert summary["total_missing_values"] == 3

    print("Original DataFrame remains unchanged.")

    print("\n" + "=" * 50)
    print("All missing value handling tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()

