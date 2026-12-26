
import pandas as pd

from app.services.preprocessing_service import (
    create_working_copy,
    filter_dataset,
    sort_dataset,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Filtering & Sorting Test")
    print("=" * 50)

    df = create_working_copy("sales_dirty.csv")
    original = df.copy(deep=True)

    # Test 1: Numeric Filtering
    print("\n1. Numeric Filtering")

    result = filter_dataset(
        df, "quantity", "gt", 3
    )

    assert len(result) == 5
    assert (result["quantity"] > 3).all()

    print(result[["product", "quantity"]])

    # Test 2: Equality Filtering
    print("\n2. Equality Filtering")

    result = filter_dataset(
        df, "region", "eq", "Jakarta"
    )

    assert len(result) == 5
    assert (result["region"] == "Jakarta").all()

    print(f"Rows after: {len(result)}")

    # Test 3: Contains Filtering
    print("\n3. Contains Filtering")

    result = filter_dataset(
        df, "product", "contains", "lap"
    )

    assert len(result) == 3
    assert (result["product"] == "Laptop").all()

    print(result["product"].tolist())

    # Test 4: List Filtering
    print("\n4. List Filtering")

    result = filter_dataset(
        df,
        "region",
        "in",
        ["Jakarta", "Bandung"]
    )

    assert len(result) == 8

    assert result["region"].isin(
        ["Jakarta", "Bandung"]
    ).all()

    print(f"Rows after: {len(result)}")
    print(result["region"].value_counts())

    # Test 5: Missing Value Filtering
    print("\n5. Missing Value Filtering")

    result = filter_dataset(
        df, "quantity", "is_null"
    )

    assert len(result) == 1
    assert result["quantity"].isna().all()

    print(result[["order_id", "quantity"]])

    # Test 6: Not Null Filtering
    print("\n6. Not Null Filtering")

    result = filter_dataset(
        df, "quantity", "not_null"
    )

    assert len(result) == 11
    assert result["quantity"].notna().all()

    print(f"Rows after: {len(result)}")

    # Test 7: Ascending Sorting
    print("\n7. Ascending Sorting")

    result = sort_dataset(
        df,
        ["quantity"],
        ascending=True
    )

    assert result["quantity"].dropna().is_monotonic_increasing
    assert pd.isna(result.iloc[-1]["quantity"])

    print(result["quantity"].tolist())

    # Test 8: Descending Sorting
    print("\n8. Descending Sorting")

    result = sort_dataset(
        df,
        ["price"],
        ascending=False
    )

    assert result["price"].dropna().is_monotonic_decreasing
    assert result.iloc[0]["price"] == 8500000

    print(result["price"].tolist())

    # Test 9: Multiple Column Sorting
    print("\n9. Multiple Column Sorting")

    result = sort_dataset(
        df,
        ["category", "price"],
        ascending=[True, False]
    )

    assert result["category"].is_monotonic_increasing

    for _, group in result.groupby("category"):
        assert group["price"].dropna().is_monotonic_decreasing

    print(result[["category", "price"]])

    # Test 10: Invalid Operator
    print("\n10. Invalid Operator")

    try:
        filter_dataset(
            df, "quantity", "invalid", 3
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid operator accepted.")

    # Test 11: Invalid Sorting Parameter
    print("\n11. Invalid Sorting Parameter")

    try:
        sort_dataset(
            df,
            ["category", "price"],
            ascending=[True]
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid sorting accepted.")

    # Test 12: Chained Operations
    print("\n12. Chained Operations")

    result = filter_dataset(
        df, "quantity", "gt", 3
    )

    result = sort_dataset(
        result,
        ["quantity"],
        ascending=False
    )

    assert len(result) == 5
    assert result.iloc[0]["quantity"] == 10
    assert result["quantity"].is_monotonic_decreasing

    print(result[["product", "quantity"]])

    # Test 13: Empty Result
    print("\n13. Empty Result")

    result = filter_dataset(
        df, "quantity", "gt", 100
    )

    assert result.empty
    assert result.columns.tolist() == df.columns.tolist()

    print("Empty result handled successfully.")

    # Test 14: Original Data Protection
    print("\n14. Original Data Protection")

    pd.testing.assert_frame_equal(df, original)

    print("Original DataFrame remains unchanged.")

    print("\n" + "=" * 50)
    print("All filtering and sorting tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
