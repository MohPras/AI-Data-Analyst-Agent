"""LangChain wrappers untuk Analysis Service."""

import pandas as pd
from langchain_core.tools import tool

from app.services import analysis_service as service
from app.services.preprocessing_context import PreprocessingContext


def _frame_response(context, operation, parameters, result):
    if isinstance(result, pd.DataFrame):
        context.save_analysis_result(operation, result.copy(deep=True))
        records = result.astype(object).where(result.notna(), None).to_dict(orient="records")
        safe_records = [
            {
                key: service.to_json_safe(value)
                for key, value in record.items()
            }
            for record in records
        ]
        return {"status": "success", "operation": operation, "parameters": parameters, "result_type": "dataframe", "result": safe_records, "metadata": {"rows": len(result), "columns": result.columns.tolist()}}
    context.save_analysis_result(operation, result)
    return {"status": "success", "operation": operation, "parameters": parameters, "result_type": "structured", "result": result, "metadata": {"rows": int(context.get_dataframe().shape[0])}}


def create_analysis_tools(context: PreprocessingContext):
    @tool
    def descriptive_statistics(columns: list[str] | None = None, ddof: int = 0) -> dict:
        """Menghasilkan descriptive statistics dari working dataset."""
        return _frame_response(context, "descriptive_statistics", {"columns": columns, "ddof": ddof}, service.descriptive_statistics(context.get_dataframe(), columns, ddof))

    @tool
    def aggregate_dataset(aggregations: list[dict[str, str]], ddof: int = 0) -> dict:
        """Menjalankan aggregation terstruktur pada working dataset."""
        return _frame_response(context, "aggregate_dataset", {"aggregations": aggregations, "ddof": ddof}, service.aggregate_dataset(context.get_dataframe(), aggregations, ddof))

    @tool
    def group_by_analysis(group_columns: list[str], aggregations: list[dict[str, str]], dropna: bool = True, sort: bool = True, ddof: int = 0) -> dict:
        """Mengelompokkan dataset dan menjalankan multiple aggregations."""
        return _frame_response(context, "group_by_analysis", {"group_columns": group_columns, "aggregations": aggregations}, service.group_by_analysis(context.get_dataframe(), group_columns, aggregations, dropna, sort, ddof))

    @tool
    def create_calculated_column(new_column: str, operation: str, left: dict, right: dict | None = None, overwrite: bool = False, decimals: int | None = None) -> dict:
        """Membuat calculated column melalui operation allowlist."""
        before = service.get_analysis_summary(context.get_dataframe())
        result = service.create_calculated_column(context.get_dataframe(), new_column, operation, left, right, overwrite, decimals)
        context.update_dataframe(result, "create_calculated_column")
        return {"status":"success", "operation":"create_calculated_column", "parameters":{"new_column":new_column,"operation":operation}, "result_type":"dataframe", "result":result[[new_column]].to_dict(orient="records"), "before":before, "after":service.get_analysis_summary(result), "metadata":{"rows":len(result)}}

    @tool
    def correlation_analysis(columns: list[str] | None = None, method: str = "pearson", min_periods: int = 2) -> dict:
        """Menghitung correlation matrix dan pairwise observations."""
        return _frame_response(context, "correlation_analysis", {"columns":columns,"method":method}, service.correlation_analysis(context.get_dataframe(), columns, method, min_periods))

    @tool
    def trend_analysis(date_column: str, value_column: str, frequency: str, aggregation: str = "sum", date_format: str | None = None, include_change: bool = True) -> dict:
        """Menghasilkan agregasi trend berbasis waktu."""
        return _frame_response(context, "trend_analysis", {"date_column":date_column,"value_column":value_column,"frequency":frequency}, service.trend_analysis(context.get_dataframe(), date_column, value_column, frequency, aggregation, date_format, include_change))

    @tool
    def detect_outliers(columns: list[str], method: str = "iqr", iqr_multiplier: float = 1.5, zscore_threshold: float = 3.0) -> dict:
        """Mendeteksi outlier tanpa menghapus data."""
        return _frame_response(context, "detect_outliers", {"columns":columns,"method":method}, service.detect_outliers(context.get_dataframe(), columns, method, iqr_multiplier, zscore_threshold))

    @tool
    def ranking_analysis(column: str, top_n: int = 10, direction: str = "top", rank_method: str = "dense", include_rank: bool = True) -> dict:
        """Menghasilkan ranking top atau bottom dari numeric column."""
        return _frame_response(context, "ranking_analysis", {"column":column,"top_n":top_n,"direction":direction}, service.ranking_analysis(context.get_dataframe(), column, top_n, direction, rank_method, include_rank))

    @tool
    def frequency_analysis(column: str, dropna: bool = True, sort: bool = True, ascending: bool = False, top_n: int | None = None) -> dict:
        """Menghitung frequency, percentage, dan cumulative percentage."""
        return _frame_response(context, "frequency_analysis", {"column":column,"top_n":top_n}, service.frequency_analysis(context.get_dataframe(), column, dropna, sort, ascending, top_n))

    @tool
    def pivot_table_analysis(index: list[str], columns: list[str], values: list[str], aggregation: str = "sum", fill_value: int | float | None = None, margins: bool = False) -> dict:
        """Membuat pivot table dengan flat column names."""
        return _frame_response(context, "pivot_table_analysis", {"index":index,"columns":columns,"values":values}, service.pivot_table_analysis(context.get_dataframe(), index, columns, values, aggregation, fill_value, margins))

    return [descriptive_statistics, aggregate_dataset, group_by_analysis, create_calculated_column, correlation_analysis, trend_analysis, detect_outliers, ranking_analysis, frequency_analysis, pivot_table_analysis]


def create_analysis_tool_registry(context: PreprocessingContext):
    tools = create_analysis_tools(context)
    registry = {item.name: item for item in tools}
    if len(registry) != 10:
        raise ValueError("Analysis tool names harus unik.")
    return registry
