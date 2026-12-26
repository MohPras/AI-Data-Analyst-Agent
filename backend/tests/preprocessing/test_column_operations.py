
import pandas as pd

from app.services.preprocessing_service import (
    create_working_copy,
    rename_columns,
    select_columns,
    drop_columns,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Column Operations Test")
    print("=" * 50)

    df = create_working_copy("sales_dirty.csv")
    original = df.copy(deep=True)

    # Test 1: Rename Single Column
    print("\n1. Rename Single Column")

    result = rename_columns(
        df,
        {"price": "unit_price"}
    )

    assert "unit_price" in result.columns
    assert "price" not in result.columns
    assert result.shape == df.shape

    print(result.columns.tolist())

    # Test 2: Rename Multiple Columns
    print("\n2. Rename Multiple Columns")

    result = rename_columns(
        df,
        {
            "quantity": "total_quantity",
            "price": "unit_price"
        }
    )

    assert "total_quantity" in result.columns
    assert "unit_price" in result.columns

    print(result.columns.tolist())

    # Test 3: Select Columns
    print("\n3. Select Columns")

    result = select_columns(
        df,
        ["product", "quantity", "price"]
    )

    assert result.columns.tolist() == [
        "product", "quantity", "price"
    ]

    assert result.shape == (12, 3)

    print(result.head())

    # Test 4: Select Column Order
    print("\n4. Select Column Order")

    result = select_columns(
        df,
        ["price", "product", "quantity"]
    )

    assert result.columns.tolist() == [
        "price", "product", "quantity"
    ]

    print(result.columns.tolist())

    # Test 5: Drop Columns
    print("\n5. Drop Columns")

    result = drop_columns(
        df,
        ["order_id", "region"]
    )

    assert "order_id" not in result.columns
    assert "region" not in result.columns
    assert result.shape == (12, 5)

    print(result.columns.tolist())

    # Test 6: Invalid Column
    print("\n6. Invalid Column")

    try:
        select_columns(df, ["salary"])
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid column accepted.")

    # Test 7: Duplicate Column Name
    print("\n7. Duplicate Column Name")

    try:
        rename_columns(
            df,
            {"price": "quantity"}
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Duplicate name accepted.")

    # Test 8: Empty Column Selection
    print("\n8. Empty Column Selection")

    try:
        select_columns(df, [])
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Empty selection accepted.")

    # Test 9: Drop All Columns
    print("\n9. Drop All Columns")

    try:
        drop_columns(
            df,
            df.columns.tolist()
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("All columns removed.")

    # Test 10: Chained Operations
    print("\n10. Chained Operations")

    result = rename_columns(
        df,
        {"price": "unit_price"}
    )

    result = select_columns(
        result,
        ["product", "quantity", "unit_price"]
    )

    result = drop_columns(
        result,
        ["quantity"]
    )

    assert result.shape == (12, 2)
    assert result.columns.tolist() == [
        "product", "unit_price"
    ]

    print(result.head())

    # Test 11: Original Data Protection
    print("\n11. Original Data Protection")

    pd.testing.assert_frame_equal(df, original)

    print("Original DataFrame remains unchanged.")

    print("\n" + "=" * 50)
    print("All column operations tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()

