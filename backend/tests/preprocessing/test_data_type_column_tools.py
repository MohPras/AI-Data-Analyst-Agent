import pandas as pd

from app.services.preprocessing_context import PreprocessingContext
from app.services.preprocessing_service import create_working_copy
from app.tools.preprocessing import create_data_type_column_tools


def main():
    context = PreprocessingContext("sales_dirty.csv")
    original = create_working_copy("sales_dirty.csv")
    tools = create_data_type_column_tools(context)
    tool_map = {item.name: item for item in tools}
    assert len(tools) == 4
    assert set(tool_map) == {"convert_data_type", "rename_columns", "select_columns", "drop_columns"}
    for item in tools:
        assert item.args_schema.model_json_schema()["type"] == "object"

    result = tool_map["convert_data_type"].invoke({"column": "quantity", "target_type": "integer"})
    assert result["status"] == "success"
    assert result["current_type"] == "Int64"
    tool_map["convert_data_type"].invoke({"column": "price", "target_type": "float"})
    tool_map["rename_columns"].invoke({"mapping": {"price": "unit_price"}})
    selected = tool_map["select_columns"].invoke({"columns": ["product", "quantity", "unit_price", "region"]})
    assert selected["selected_columns"] == ["product", "quantity", "unit_price", "region"]
    dropped = tool_map["drop_columns"].invoke({"columns": ["region"]})
    assert dropped["remaining_columns"] == ["product", "quantity", "unit_price"]
    assert len(context.get_history()) == 5
    pd.testing.assert_frame_equal(create_working_copy("sales_dirty.csv"), original)

    before = context.get_dataframe()
    history = context.get_history()
    try:
        tool_map["drop_columns"].invoke({"columns": ["product", "quantity", "unit_price"]})
    except ValueError:
        pass
    else:
        raise AssertionError("All columns removed.")
    pd.testing.assert_frame_equal(context.get_dataframe(), before)
    assert context.get_history() == history
    print("Data type and column tools passed.")


if __name__ == "__main__":
    main()
