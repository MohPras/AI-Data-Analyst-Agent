from pathlib import Path

import pandas as pd

from app.services import preprocessing_service as service
from app.services.preprocessing_context import PreprocessingContext
from app.tools.preprocessing import create_data_type_column_tools, create_filter_sort_tools, create_save_dataset_tools


def expect_error(callable_object, message: str) -> None:
    try:
        callable_object()
    except (ValueError, KeyError, OverflowError):
        return
    raise AssertionError(message)


def main():
    empty = pd.DataFrame(columns=["value"])
    expect_error(lambda: service.save_processed_dataset(empty, "empty.csv"), "Empty dataset accepted")

    single = pd.DataFrame({"value": [1]})
    assert service.get_data_summary(single)["total_rows"] == 1
    assert service.remove_duplicates(single).shape == (1, 1)

    clean = pd.DataFrame({"value": [1, 2]})
    assert service.handle_missing_values(clean, ["value"], "median").equals(clean)
    assert service.remove_duplicates(clean).equals(clean)

    context = PreprocessingContext("sales_dirty.csv")
    type_tools = {item.name: item for item in create_data_type_column_tools(context)}
    filter_tools = {item.name: item for item in create_filter_sort_tools(context)}
    before = context.get_dataframe()
    history = context.get_history()
    expect_error(lambda: type_tools["convert_data_type"].invoke({"column": "missing", "target_type": "integer"}), "Invalid column accepted")
    expect_error(lambda: type_tools["convert_data_type"].invoke({"column": "quantity", "target_type": "invalid"}), "Invalid type accepted")
    expect_error(lambda: filter_tools["filter_dataset"].invoke({"column": "quantity", "operator": "invalid", "value": 1}), "Invalid operator accepted")
    pd.testing.assert_frame_equal(context.get_dataframe(), before)
    assert context.get_history() == history

    conversion_context = PreprocessingContext("sales_dirty.csv")
    conversion = {item.name: item for item in create_data_type_column_tools(conversion_context)}
    boolean_frame = pd.DataFrame({"flag": [0, 1, 0]})
    boolean_result = service.convert_data_type(boolean_frame, "flag", "boolean")
    assert boolean_result["flag"].tolist() == [False, True, False]
    conversion_context.reset()
    expect_error(lambda: conversion["convert_data_type"].invoke({"column": "date", "target_type": "datetime", "date_format": "%Y/%m/%d"}), "Invalid datetime accepted")
    conversion_context.reset()
    fractional = pd.DataFrame({"amount": [1.5]})
    expect_error(lambda: service.convert_data_type(fractional, "amount", "integer"), "Fractional integer accepted")
    huge = pd.DataFrame({"amount": [10**100]})
    expect_error(lambda: service.convert_data_type(huge, "amount", "integer"), "Integer overflow accepted")

    filter_context = PreprocessingContext("sales_dirty.csv")
    filters = {item.name: item for item in create_filter_sort_tools(filter_context)}
    empty_result = filters["filter_dataset"].invoke({"column": "quantity", "operator": "gt", "value": 999999})
    assert empty_result["rows_after"] == 0
    filter_context.reset()
    sorted_result = filters["sort_dataset"].invoke({"columns": ["quantity"], "ascending": True, "na_position": "first"})
    assert sorted_result["after"]["total_rows"] == 12
    expect_error(lambda: filters["sort_dataset"].invoke({"columns": [], "ascending": True}), "Empty sort columns accepted")

    save_context = PreprocessingContext("sales_dirty.csv")
    save_tool = create_save_dataset_tools(save_context)[0]
    first = save_tool.invoke({"filename": "repeat_edge.csv"})
    second = save_tool.invoke({"filename": "repeat_edge.csv"})
    paths = [Path(first["metadata"]["file_path"]), Path(second["metadata"]["file_path"])]
    try:
        assert first["metadata"]["filename"] != second["metadata"]["filename"]
        assert len(save_context.get_history()) == 2
        for filename in ["../escape.csv", "/tmp/absolute.csv", "bad name.csv", "output.json"]:
            expect_error(lambda filename=filename: save_tool.invoke({"filename": filename}), f"Invalid filename accepted: {filename}")
    finally:
        for path in paths:
            path.unlink(missing_ok=True)

    print("Preprocessing edge cases passed.")


if __name__ == "__main__":
    main()
