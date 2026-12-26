"""LangChain visualization tool wrappers."""
import pandas as pd
from langchain_core.tools import tool
from app.services import visualization_service as service
from app.services.preprocessing_context import PreprocessingContext


def _source(context, source_reference):
    if source_reference:
        result = context.get_analysis_result(source_reference)
        if not isinstance(result, pd.DataFrame):
            raise ValueError("Named result harus berupa DataFrame.")
        return result
    return context.get_dataframe()


def _register(context, artifact):
    context.save_chart_artifact(artifact)
    context.record_operation("create_chart", {"chart_id": artifact["chart_id"]}, {"chart_id": artifact["chart_id"], "chart_type": artifact["chart_type"]})
    return {"status":"success", "operation":"create_chart", "chart_id":artifact["chart_id"], "chart_type":artifact["chart_type"], "title":artifact["title"], "source_reference":artifact["metadata"]["source_reference"], "metadata":artifact["metadata"], "bounded_summary":{"trace_count":len(artifact["data"]),"row_count":artifact["metadata"]["plotted_row_count"]}}


def create_visualization_tools(context: PreprocessingContext):
    @tool
    def create_bar_chart(x_column: str, y_column: str, source_reference: str | None = None, title: str | None = None, aggregation: str | None = None, top_n: int | None = None, chart_config: dict | None = None) -> dict:
        """Membuat bar chart dari working DataFrame atau named result."""
        return _register(context, service.create_bar_chart(_source(context, source_reference), x_column, y_column, title=title, aggregation=aggregation, top_n=top_n, chart_config=chart_config))
    @tool
    def create_horizontal_bar_chart(x_column: str, y_column: str, source_reference: str | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat horizontal bar chart."""
        return _register(context, service.create_horizontal_bar_chart(_source(context, source_reference), x_column, y_column, title=title, chart_config=chart_config))
    @tool
    def create_line_chart(x_column: str, y_column: str, source_reference: str | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat line chart."""
        return _register(context, service.create_line_chart(_source(context, source_reference), x_column, y_column, title=title, chart_config=chart_config))
    @tool
    def create_area_chart(x_column: str, y_column: str, source_reference: str | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat area chart."""
        return _register(context, service.create_area_chart(_source(context, source_reference), x_column, y_column, title=title, chart_config=chart_config))
    @tool
    def create_pie_chart(names_column: str, values_column: str, source_reference: str | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat pie chart."""
        return _register(context, service.create_pie_chart(_source(context, source_reference), names_column, values_column, title=title, chart_config=chart_config))
    @tool
    def create_donut_chart(names_column: str, values_column: str, source_reference: str | None = None, title: str | None = None, hole_size: float = .5, chart_config: dict | None = None) -> dict:
        """Membuat donut chart."""
        return _register(context, service.create_donut_chart(_source(context, source_reference), names_column, values_column, title=title, hole_size=hole_size, chart_config=chart_config))
    @tool
    def create_scatter_plot(x_column: str, y_column: str, source_reference: str | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat scatter plot."""
        return _register(context, service.create_scatter_plot(_source(context, source_reference), x_column, y_column, title=title, chart_config=chart_config))
    @tool
    def create_histogram(column: str, source_reference: str | None = None, bins: int | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat histogram."""
        return _register(context, service.create_histogram(_source(context, source_reference), column, bins=bins, title=title, chart_config=chart_config))
    @tool
    def create_box_plot(value_column: str, source_reference: str | None = None, group_column: str | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat box plot."""
        return _register(context, service.create_box_plot(_source(context, source_reference), value_column, group_column=group_column, title=title, chart_config=chart_config))
    @tool
    def create_heatmap(mode: str = "correlation", source_reference: str | None = None, columns: list[str] | None = None, title: str | None = None, chart_config: dict | None = None) -> dict:
        """Membuat correlation atau matrix heatmap."""
        return _register(context, service.create_heatmap(_source(context, source_reference), mode=mode, columns=columns, title=title, chart_config=chart_config))
    @tool
    def update_chart_configuration(chart_id: str, chart_config: dict) -> dict:
        """Memperbarui konfigurasi chart tanpa mengubah dataset."""
        artifact = context.get_chart_artifact(chart_id); updated = service.update_chart_configuration(artifact, chart_config); context.update_chart_artifact(chart_id, updated); return {"status":"success","operation":"update_chart_configuration","chart_id":chart_id,"metadata":{"config":updated["config"]}}
    @tool
    def export_chart(chart_id: str, output_format: str = "json", filename: str | None = None) -> dict:
        """Mengekspor chart JSON atau PNG."""
        artifact = context.get_chart_artifact(chart_id); metadata = service.export_chart(artifact, filename, output_format); return {"status":"success","operation":"export_chart","chart_id":chart_id,"metadata":metadata}
    return [create_bar_chart, create_horizontal_bar_chart, create_line_chart, create_area_chart, create_pie_chart, create_donut_chart, create_scatter_plot, create_histogram, create_box_plot, create_heatmap, update_chart_configuration, export_chart]


def create_visualization_tool_registry(context: PreprocessingContext):
    tools = create_visualization_tools(context); registry = {tool.name: tool for tool in tools}
    if len(registry) != 12: raise ValueError("Visualization tool names harus unik.")
    return registry
