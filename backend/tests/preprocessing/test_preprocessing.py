
from pprint import pprint

import pandas as pd

from app.services.dataset_service import load_dataset
from app.services.preprocessing_service import (
    create_working_copy,
    validate_columns,
    get_data_summary,
)


def main():
    print("=" * 50)
    print("DataPilot AI - Preprocessing Service Test")
    print("=" * 50)

    filename = "sales_dirty.csv"

    # Test 1: Working Copy
    print("\n1. Create Working Copy")

    original_df = load_dataset(filename)
    working_df = create_working_copy(filename)

    pd.testing.assert_frame_equal(original_df, working_df)

    print("Working copy created successfully.")

    # Test 2: Validate Columns
    print("\n2. Validate Columns")

    validate_columns(
        working_df,
        ["quantity", "price", "region"]
    )

    print("Column validation successful.")

    # Test 3: Invalid Column
    print("\n3. Invalid Column Validation")

    try:
        validate_columns(working_df, ["salary"])
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid column was accepted.")

    # Test 4: Data Summary
    print("\n4. Data Summary")

    summary = get_data_summary(working_df)

    pprint(summary)

    assert summary["total_rows"] == 12
    assert summary["total_columns"] == 7
    assert summary["total_missing_values"] == 3
    assert summary["duplicate_rows"] == 2

    # Test 5: Original Dataset Protection
    print("\n5. Original Dataset Protection")

    working_df.loc[0, "quantity"] = 999

    reloaded_df = load_dataset(filename)

    pd.testing.assert_frame_equal(original_df, reloaded_df)

    assert original_df.loc[0, "quantity"] == 2
    assert working_df.loc[0, "quantity"] == 999

    print("Original dataset remains unchanged.")

    print("\n" + "=" * 50)
    print("All preprocessing service tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
