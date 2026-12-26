from pathlib import Path

from app.services.preprocessing_context import PreprocessingContext
from app.tools.preprocessing import create_preprocessing_tool_registry


def main():
    context = PreprocessingContext("sales_dirty.csv")
    registry = create_preprocessing_tool_registry(context)
    assert len(registry) == 9
    registry["remove_duplicates"].invoke({"keep": "first"})
    registry["handle_missing_values"].invoke({"columns": ["quantity", "price"], "strategy": "median"})
    registry["handle_missing_values"].invoke({"columns": ["region"], "strategy": "mode"})
    registry["convert_data_type"].invoke({"column": "quantity", "target_type": "integer"})
    registry["convert_data_type"].invoke({"column": "price", "target_type": "float"})
    registry["rename_columns"].invoke({"mapping": {"price": "unit_price"}})
    registry["select_columns"].invoke({"columns": ["product", "quantity", "unit_price", "region"]})
    registry["filter_dataset"].invoke({"column": "quantity", "operator": "gt", "value": 3})
    registry["sort_dataset"].invoke({"columns": ["quantity"], "ascending": False})
    registry["drop_columns"].invoke({"columns": ["region"]})
    csv_result = registry["save_processed_dataset"].invoke({"filename": "integration.csv"})
    xlsx_result = registry["save_processed_dataset"].invoke({"filename": "integration.xlsx"})
    paths = [Path(csv_result["metadata"]["file_path"]), Path(xlsx_result["metadata"]["file_path"])]
    try:
        final = context.get_dataframe()
        assert final.columns.tolist() == ["product", "quantity", "unit_price"]
        assert final.isna().sum().sum() == 0
        assert final["quantity"].is_monotonic_decreasing
        assert len(context.get_history()) == 12
        assert all(path.exists() for path in paths)
    finally:
        for path in paths:
            path.unlink(missing_ok=True)
    print("Preprocessing integration passed.")


if __name__ == "__main__":
    main()
