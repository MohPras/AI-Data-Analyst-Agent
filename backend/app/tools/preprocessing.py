
from langchain_core.tools import tool

from app.services.preprocessing_context import (
    PreprocessingContext,
)

from app.services import preprocessing_service as service


def create_data_cleaning_tools(
    context: PreprocessingContext
) -> list:
    """Membuat data cleaning tools untuk satu context."""

    @tool
    def remove_duplicates(
        columns: list[str] | None = None,
        keep: str = "first"
    ) -> dict:
        """
        Menghapus baris duplikat dari working dataset.

        columns:
            Kolom yang digunakan untuk mendeteksi
            duplikat. Jika None, gunakan semua kolom.

        keep:
            first, last, atau all.
            all menghapus seluruh anggota kelompok duplikat.
        """

        df = context.get_dataframe()

        before = context.get_summary()

        result = service.remove_duplicates(
            df,
            columns=columns,
            keep=keep
        )

        context.update_dataframe(
            result,
            "remove_duplicates"
        )

        after = context.get_summary()

        return {
            "status": "success",
            "operation": "remove_duplicates",
            "parameters": {
                "columns": columns,
                "keep": keep
            },
            "rows_removed": (
                before["total_rows"]
                - after["total_rows"]
            ),
            "before": before,
            "after": after
        }

    @tool
    def handle_missing_values(
        columns: list[str],
        strategy: str,
        fill_value: str | int | float | None = None
    ) -> dict:
        """
        Menangani missing values pada working dataset.

        columns:
            Daftar kolom yang akan diproses.

        strategy:
            drop, mean, median, mode,
            constant, ffill, atau bfill.

        fill_value:
            Nilai pengganti untuk strategi constant.
        """

        df = context.get_dataframe()

        before = context.get_summary()

        result = service.handle_missing_values(
            df,
            columns=columns,
            strategy=strategy,
            fill_value=fill_value
        )

        context.update_dataframe(
            result,
            "handle_missing_values"
        )

        after = context.get_summary()

        return {
            "status": "success",
            "operation": "handle_missing_values",
            "parameters": {
                "columns": columns,
                "strategy": strategy,
                "fill_value": fill_value
            },
            "missing_values_removed": (
                before["total_missing_values"]
                - after["total_missing_values"]
            ),
            "before": before,
            "after": after
        }

    return [
        remove_duplicates,
        handle_missing_values
    ]


def create_data_type_column_tools(
    context: PreprocessingContext
) -> list:
    """Membuat tools tipe data dan operasi kolom untuk satu context."""

    @tool
    def convert_data_type(
        column: str,
        target_type: str,
        errors: str = "raise",
        date_format: str | None = None
    ) -> dict:
        """Mengubah tipe data sebuah kolom pada working dataset."""
        df = context.get_dataframe()
        before = context.get_summary()
        previous_type = str(df[column].dtype) if column in df.columns else None
        result = service.convert_data_type(
            df, column, target_type, errors, date_format
        )
        context.update_dataframe(result, "convert_data_type")
        after = context.get_summary()
        return {"status": "success", "operation": "convert_data_type", "parameters": {"column": column, "target_type": target_type, "errors": errors, "date_format": date_format}, "previous_type": previous_type, "current_type": str(result[column].dtype), "before": before, "after": after}

    @tool
    def rename_columns(mapping: dict[str, str]) -> dict:
        """Mengubah nama satu atau beberapa kolom."""
        df = context.get_dataframe()
        before = context.get_summary()
        result = service.rename_columns(df, mapping)
        context.update_dataframe(result, "rename_columns")
        after = context.get_summary()
        return {"status": "success", "operation": "rename_columns", "parameters": {"mapping": mapping}, "renamed_columns": mapping, "column_names": result.columns.tolist(), "before": before, "after": after}

    @tool
    def select_columns(columns: list[str]) -> dict:
        """Memilih kolom dengan urutan sesuai parameter."""
        df = context.get_dataframe()
        before = context.get_summary()
        result = service.select_columns(df, columns)
        context.update_dataframe(result, "select_columns")
        after = context.get_summary()
        return {"status": "success", "operation": "select_columns", "parameters": {"columns": columns}, "selected_columns": columns, "columns_removed": [column for column in df.columns if column not in columns], "before": before, "after": after}

    @tool
    def drop_columns(columns: list[str]) -> dict:
        """Menghapus kolom dari working dataset tanpa menghapus seluruh kolom."""
        df = context.get_dataframe()
        before = context.get_summary()
        result = service.drop_columns(df, columns)
        context.update_dataframe(result, "drop_columns")
        after = context.get_summary()
        return {"status": "success", "operation": "drop_columns", "parameters": {"columns": columns}, "dropped_columns": columns, "remaining_columns": result.columns.tolist(), "columns_removed": len(columns), "before": before, "after": after}

    return [convert_data_type, rename_columns, select_columns, drop_columns]


def create_filter_sort_tools(
    context: PreprocessingContext
) -> list:
    """Membuat filtering dan sorting tools untuk satu context."""

    @tool
    def filter_dataset(
        column: str,
        operator: str,
        value: str | int | float | bool | list | None = None
    ) -> dict:
        """Memfilter working dataset dengan operator yang tervalidasi."""
        df = context.get_dataframe()
        before = context.get_summary()
        result = service.filter_dataset(df, column, operator, value)
        context.update_dataframe(result, "filter_dataset")
        after = context.get_summary()
        return {"status": "success", "operation": "filter_dataset", "parameters": {"column": column, "operator": operator, "value": value}, "rows_before": before["total_rows"], "rows_after": after["total_rows"], "rows_removed": before["total_rows"] - after["total_rows"], "before": before, "after": after}

    @tool
    def sort_dataset(
        columns: list[str],
        ascending: bool | list[bool] = True,
        na_position: str = "last"
    ) -> dict:
        """Mengurutkan working dataset berdasarkan satu atau beberapa kolom."""
        df = context.get_dataframe()
        before = context.get_summary()
        result = service.sort_dataset(df, columns, ascending, na_position)
        context.update_dataframe(result, "sort_dataset")
        after = context.get_summary()
        return {"status": "success", "operation": "sort_dataset", "parameters": {"columns": columns, "ascending": ascending, "na_position": na_position}, "sorted_columns": columns, "before": before, "after": after}

    return [filter_dataset, sort_dataset]


def create_save_dataset_tools(
    context: PreprocessingContext
) -> list:
    """Membuat save dataset tool untuk satu context."""

    @tool
    def save_processed_dataset(filename: str) -> dict:
        """Menyimpan working dataset terbaru sebagai processed dataset."""
        df = context.get_dataframe()
        before = context.get_summary()
        metadata = service.save_processed_dataset(df, filename)
        context.record_operation(
            "save_processed_dataset",
            before,
            metadata=metadata
        )
        return {"status": "success", "operation": "save_processed_dataset", "parameters": {"filename": filename}, "metadata": metadata, "summary": before}

    return [save_processed_dataset]


def create_preprocessing_tools(
    context: PreprocessingContext
) -> list:
    """Menggabungkan sembilan preprocessing tools untuk satu context."""
    tools = (
        create_data_cleaning_tools(context)
        + create_data_type_column_tools(context)
        + create_filter_sort_tools(context)
        + create_save_dataset_tools(context)
    )
    names = [item.name for item in tools]
    if len(names) != len(set(names)):
        raise ValueError("Nama preprocessing tool harus unik.")
    return tools


def create_preprocessing_tool_registry(
    context: PreprocessingContext
) -> dict:
    """Membuat registry preprocessing tools berdasarkan nama tool."""
    tools = create_preprocessing_tools(context)
    return {item.name: item for item in tools}
