
from pprint import pprint

import pandas as pd

from app.services.preprocessing_context import (
    PreprocessingContext,
)

from app.services.preprocessing_service import (
    create_working_copy,
)

from app.tools.preprocessing import (
    create_data_cleaning_tools,
)


def main():

    print("=" * 50)
    print("DataPilot AI - Data Cleaning Tools Test")
    print("=" * 50)

    context = PreprocessingContext(
        "sales_dirty.csv"
    )

    original = create_working_copy(
        "sales_dirty.csv"
    )

    tools = create_data_cleaning_tools(context)

    tool_map = {
        item.name: item
        for item in tools
    }

    # Test 1: Tool Registration
    print("\n1. Tool Registration")

    assert len(tools) == 2

    assert "remove_duplicates" in tool_map
    assert "handle_missing_values" in tool_map

    for item in tools:
        print(f"Tool: {item.name}")

    # Test 2: Tool Schema
    print("\n2. Tool Schema")

    for item in tools:

        print(f"\nTool: {item.name}")

        pprint(
            item.args_schema.model_json_schema()
        )

    # Test 3: Remove Duplicates Tool
    print("\n3. Remove Duplicates Tool")

    result = tool_map["remove_duplicates"].invoke({
        "keep": "first"
    })

    assert result["status"] == "success"
    assert result["rows_removed"] == 2

    assert result["before"]["total_rows"] == 12
    assert result["after"]["total_rows"] == 10
    assert result["after"]["duplicate_rows"] == 0

    pprint(result)

    # Test 4: Handle Numeric Missing Values
    print("\n4. Handle Numeric Missing Values")

    result = tool_map["handle_missing_values"].invoke({
        "columns": ["quantity", "price"],
        "strategy": "median"
    })

    assert result["status"] == "success"
    assert result["missing_values_removed"] == 2
    assert result["after"]["total_missing_values"] == 1

    pprint(result)

    # Test 5: Handle Region Missing Values
    print("\n5. Handle Region Missing Values")

    result = tool_map["handle_missing_values"].invoke({
        "columns": ["region"],
        "strategy": "mode"
    })

    assert result["status"] == "success"
    assert result["missing_values_removed"] == 1
    assert result["after"]["total_missing_values"] == 0

    pprint(result)

    # Test 6: Sequential Tool Execution
    print("\n6. Sequential Tool Execution")

    summary = context.get_summary()

    assert summary["total_rows"] == 10
    assert summary["total_columns"] == 7
    assert summary["total_missing_values"] == 0
    assert summary["duplicate_rows"] == 0

    pprint(summary)

    # Test 7: Execution History
    print("\n7. Execution History")

    history = context.get_history()

    assert len(history) == 3

    for item in history:
        print(f"Operation: {item['operation']}")

    # Test 8: Invalid Column
    print("\n8. Invalid Column")

    before_df = context.get_dataframe()
    before_history = context.get_history()

    try:

        tool_map["handle_missing_values"].invoke({
            "columns": ["salary"],
            "strategy": "mean"
        })

    except ValueError as error:
        print(f"Expected error: {error}")

    else:
        raise AssertionError(
            "Invalid column accepted."
        )

    pd.testing.assert_frame_equal(
        context.get_dataframe(),
        before_df
    )

    assert context.get_history() == before_history

    # Test 9: Invalid Strategy
    print("\n9. Invalid Strategy")

    try:

        tool_map["handle_missing_values"].invoke({
            "columns": ["quantity"],
            "strategy": "invalid"
        })

    except ValueError as error:
        print(f"Expected error: {error}")

    else:
        raise AssertionError(
            "Invalid strategy accepted."
        )

    pd.testing.assert_frame_equal(
        context.get_dataframe(),
        before_df
    )

    assert context.get_history() == before_history

    # Test 10: Tool Context Isolation
    print("\n10. Tool Context Isolation")

    context_b = PreprocessingContext(
        "sales_dirty.csv"
    )

    tools_b = create_data_cleaning_tools(
        context_b
    )

    tool_map_b = {
        item.name: item
        for item in tools_b
    }

    assert context_b.get_summary()["total_rows"] == 12

    tool_map_b["remove_duplicates"].invoke({
        "keep": "all"
    })

    assert context_b.get_summary()["total_rows"] == 8
    assert context.get_summary()["total_rows"] == 10

    print("Tool contexts are isolated.")

    # Test 11: Original Dataset Protection
    print("\n11. Original Dataset Protection")

    reloaded = create_working_copy(
        "sales_dirty.csv"
    )

    pd.testing.assert_frame_equal(
        reloaded,
        original
    )

    print("Original dataset remains unchanged.")

    print("\n" + "=" * 50)
    print("All data cleaning tools tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
