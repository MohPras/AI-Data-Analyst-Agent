
from pprint import pprint

import pandas as pd

from app.services.preprocessing_context import (
    PreprocessingContext,
)

from app.services.preprocessing_service import (
    create_working_copy,
    remove_duplicates,
    handle_missing_values,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Preprocessing Context Test")
    print("=" * 50)

    context = PreprocessingContext(
        "sales_dirty.csv"
    )

    original = create_working_copy(
        "sales_dirty.csv"
    )

    # Test 1: Initialize Context
    print("\n1. Initialize Context")

    summary = context.get_summary()

    assert summary["total_rows"] == 12
    assert summary["total_missing_values"] == 3
    assert summary["duplicate_rows"] == 2

    pprint(summary)

    # Test 2: Remove Duplicates
    print("\n2. Remove Duplicates")

    df = context.get_dataframe()

    result = remove_duplicates(df)

    context.update_dataframe(
        result,
        "remove_duplicates"
    )

    summary = context.get_summary()

    assert summary["total_rows"] == 10
    assert summary["duplicate_rows"] == 0

    pprint(summary)

    # Test 3: Handle Numeric Missing Values
    print("\n3. Handle Numeric Missing Values")

    df = context.get_dataframe()

    result = handle_missing_values(
        df,
        ["quantity", "price"],
        "median"
    )

    context.update_dataframe(
        result,
        "handle_numeric_missing_values"
    )

    summary = context.get_summary()

    assert summary["total_missing_values"] == 1

    pprint(summary)

    # Test 4: Handle Region Missing Values
    print("\n4. Handle Region Missing Values")

    df = context.get_dataframe()

    result = handle_missing_values(
        df,
        ["region"],
        "mode"
    )

    context.update_dataframe(
        result,
        "handle_region_missing_values"
    )

    summary = context.get_summary()

    assert summary["total_rows"] == 10
    assert summary["total_missing_values"] == 0
    assert summary["duplicate_rows"] == 0

    pprint(summary)

    # Test 5: Execution History
    print("\n5. Execution History")

    history = context.get_history()

    assert len(history) == 3

    assert history[0]["operation"] == (
        "remove_duplicates"
    )

    assert history[0]["before"]["total_rows"] == 12
    assert history[0]["after"]["total_rows"] == 10

    for item in history:

        print(
            f"Operation: {item['operation']}"
        )

        print(
            f"Rows: "
            f"{item['before']['total_rows']} -> "
            f"{item['after']['total_rows']}"
        )

        print(
            f"Missing: "
            f"{item['before']['total_missing_values']} -> "
            f"{item['after']['total_missing_values']}"
        )

    # Test 6: Working DataFrame Protection
    print("\n6. Working DataFrame Protection")

    external_df = context.get_dataframe()

    external_df.loc[0, "quantity"] = 999

    current_df = context.get_dataframe()

    assert current_df.loc[0, "quantity"] == 2

    print("Working DataFrame is protected.")

    # Test 7: History Protection
    print("\n7. History Protection")

    external_history = context.get_history()

    external_history[0]["operation"] = "modified"

    assert context.get_history()[0]["operation"] == (
        "remove_duplicates"
    )

    print("Execution history is protected.")

    # Test 8: Reset Context
    print("\n8. Reset Context")

    context.reset()

    summary = context.get_summary()

    assert summary["total_rows"] == 12
    assert summary["total_missing_values"] == 3
    assert summary["duplicate_rows"] == 2
    assert len(context.get_history()) == 0

    pd.testing.assert_frame_equal(
        context.get_dataframe(),
        original
    )

    print("Context reset successfully.")

    # Test 9: Context Isolation
    print("\n9. Context Isolation")

    context_a = PreprocessingContext(
        "sales_dirty.csv"
    )

    context_b = PreprocessingContext(
        "sales_dirty.csv"
    )

    result = remove_duplicates(
        context_a.get_dataframe()
    )

    context_a.update_dataframe(
        result,
        "remove_duplicates"
    )

    assert context_a.get_summary()["total_rows"] == 10
    assert context_b.get_summary()["total_rows"] == 12

    print("Contexts are isolated.")

    # Test 10: Original Dataset Protection
    print("\n10. Original Dataset Protection")

    reloaded = create_working_copy(
        "sales_dirty.csv"
    )

    pd.testing.assert_frame_equal(
        reloaded,
        original
    )

    print("Original dataset remains unchanged.")

    print("\n" + "=" * 50)
    print("All preprocessing context tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
