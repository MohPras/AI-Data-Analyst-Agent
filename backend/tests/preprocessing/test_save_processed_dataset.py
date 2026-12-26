
from pprint import pprint

import pandas as pd

from app.services.preprocessing_service import (
    BACKEND_DIR,
    create_working_copy,
    remove_duplicates,
    handle_missing_values,
    save_processed_dataset,
    get_data_summary,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Save Processed Dataset Test")
    print("=" * 50)

    df = create_working_copy("sales_dirty.csv")
    original = df.copy(deep=True)

    original_path = (
        BACKEND_DIR
        / "storage"
        / "datasets"
        / "original"
        / "sales_dirty.csv"
    )

    original_bytes = original_path.read_bytes()

    # Test 1: Preprocessing Pipeline
    print("\n1. Preprocessing Pipeline")

    result = remove_duplicates(df)

    result = handle_missing_values(
        result,
        ["quantity", "price"],
        "median"
    )

    result = handle_missing_values(
        result,
        ["region"],
        "mode"
    )

    summary = get_data_summary(result)

    assert summary["total_rows"] == 10
    assert summary["total_columns"] == 7
    assert summary["total_missing_values"] == 0
    assert summary["duplicate_rows"] == 0

    pprint(summary)

    # Test 2: Save CSV
    print("\n2. Save CSV")

    csv_metadata = save_processed_dataset(
        result,
        "sales_cleaned.csv"
    )

    csv_path = (
        BACKEND_DIR / csv_metadata["file_path"]
    )

    assert csv_path.exists()
    assert csv_metadata["format"] == "csv"
    assert csv_metadata["rows"] == 10
    assert csv_metadata["columns"] == 7
    assert csv_metadata["file_size_bytes"] > 0

    pprint(csv_metadata)

    # Test 3: Save Excel
    print("\n3. Save Excel")

    excel_metadata = save_processed_dataset(
        result,
        "sales_cleaned.xlsx"
    )

    excel_path = (
        BACKEND_DIR / excel_metadata["file_path"]
    )

    assert excel_path.exists()
    assert excel_metadata["format"] == "xlsx"
    assert excel_metadata["rows"] == 10
    assert excel_metadata["columns"] == 7
    assert excel_metadata["file_size_bytes"] > 0

    pprint(excel_metadata)

    # Test 4: Validate CSV Content
    print("\n4. Validate CSV Content")

    csv_df = pd.read_csv(csv_path)

    pd.testing.assert_frame_equal(
        result.reset_index(drop=True),
        csv_df,
        check_dtype=False
    )

    print("CSV content is valid.")

    # Test 5: Validate Excel Content
    print("\n5. Validate Excel Content")

    excel_df = pd.read_excel(
        excel_path,
        engine="openpyxl"
    )

    pd.testing.assert_frame_equal(
        result.reset_index(drop=True),
        excel_df,
        check_dtype=False
    )

    print("Excel content is valid.")

    # Test 6: Unique Filename
    print("\n6. Unique Filename")

    second_metadata = save_processed_dataset(
        result,
        "sales_cleaned.csv"
    )

    second_path = (
        BACKEND_DIR / second_metadata["file_path"]
    )

    assert (
        csv_metadata["filename"]
        != second_metadata["filename"]
    )

    assert csv_path.exists()
    assert second_path.exists()

    print(csv_metadata["filename"])
    print(second_metadata["filename"])
    print("Existing file was not overwritten.")

    # Test 7: Invalid File Format
    print("\n7. Invalid File Format")

    try:
        save_processed_dataset(
            result,
            "sales_cleaned.json"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Invalid format accepted.")

    # Test 8: Path Traversal Protection
    print("\n8. Path Traversal Protection")

    try:
        save_processed_dataset(
            result,
            "../sales.csv"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Unsafe filename accepted.")

    # Test 9: Empty Dataset
    print("\n9. Empty Dataset")

    try:
        save_processed_dataset(
            pd.DataFrame(),
            "empty.csv"
        )
    except ValueError as error:
        print(f"Expected error: {error}")
    else:
        raise AssertionError("Empty dataset accepted.")

    # Test 10: Original Data Protection
    print("\n10. Original Data Protection")

    pd.testing.assert_frame_equal(
        df,
        original
    )

    reloaded = create_working_copy(
        "sales_dirty.csv"
    )

    pd.testing.assert_frame_equal(
        reloaded,
        original
    )

    assert original_path.read_bytes() == original_bytes

    print("Original DataFrame remains unchanged.")
    print("Original dataset file remains unchanged.")

    print("\n" + "=" * 50)
    print("All save processed dataset tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()

