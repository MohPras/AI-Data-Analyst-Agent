import pandas as pd

from app.services.preprocessing_context import PreprocessingContext
from app.tools.preprocessing import create_filter_sort_tools


def main():
    context = PreprocessingContext("sales_dirty.csv")
    tools = create_filter_sort_tools(context)
    tool_map = {item.name: item for item in tools}
    assert set(tool_map) == {"filter_dataset", "sort_dataset"}
    assert all(item.args_schema.model_json_schema()["type"] == "object" for item in tools)

    filtered = tool_map["filter_dataset"].invoke({"column": "region", "operator": "in", "value": ["Jakarta", "Bandung"]})
    assert filtered["rows_after"] == 8
    tool_map["filter_dataset"].invoke({"column": "product", "operator": "contains", "value": "top"})
    context.reset()
    tool_map["filter_dataset"].invoke({"column": "quantity", "operator": "gt", "value": 3})
    sorted_result = tool_map["sort_dataset"].invoke({"columns": ["quantity"], "ascending": False})
    assert sorted_result["sorted_columns"] == ["quantity"]
    assert context.get_dataframe()["quantity"].dropna().is_monotonic_decreasing
    before = context.get_dataframe()
    history = context.get_history()
    try:
        tool_map["filter_dataset"].invoke({"column": "quantity", "operator": "invalid", "value": 1})
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid operator accepted.")
    pd.testing.assert_frame_equal(context.get_dataframe(), before)
    assert context.get_history() == history
    print("Filter and sort tools passed.")


if __name__ == "__main__":
    main()
