from pathlib import Path

import pandas as pd

from app.services.preprocessing_context import PreprocessingContext
from app.tools.preprocessing import create_save_dataset_tools


def main():
    context = PreprocessingContext("sales_dirty.csv")
    tools = create_save_dataset_tools(context)
    assert len(tools) == 1
    tool = tools[0]
    assert tool.name == "save_processed_dataset"
    result = tool.invoke({"filename": "tool_test.csv"})
    metadata = result["metadata"]
    output = Path(metadata["file_path"])
    try:
        assert result["status"] == "success"
        assert metadata["format"] == "csv"
        assert metadata["rows"] == 12
        assert metadata["file_size_bytes"] == output.stat().st_size
        assert len(context.get_history()) == 1
        pd.testing.assert_frame_equal(context.get_dataframe(), context.get_dataframe())
    finally:
        output.unlink(missing_ok=True)
    for invalid in ["../escape.csv", "bad name.csv", "output.json", ""]:
        try:
            tool.invoke({"filename": invalid})
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid filename accepted: {invalid}")
    assert len(context.get_history()) == 1
    print("Save dataset tool passed.")


if __name__ == "__main__":
    main()
