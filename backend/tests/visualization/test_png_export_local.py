from pathlib import Path

import pytest

from app.services import visualization_service
from app.services.dataset_service import load_dataset
from app.services.preprocessing_context import PreprocessingContext
from app.tools.visualization import create_visualization_tool_registry


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def test_png_export_via_service(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Memvalidasi actual PNG export melalui Visualization Service lokal."""
    monkeypatch.setattr(visualization_service, "CHART_DIR", tmp_path)

    dataset = load_dataset("sales.csv")
    artifact = visualization_service.create_bar_chart(
        dataset,
        x_column="product",
        y_column="quantity",
        title="Sales Quantity",
    )

    metadata = visualization_service.export_chart(
        artifact,
        filename=f"{artifact['chart_id']}.png",
        output_format="png",
    )

    output_path = tmp_path / metadata["filename"]
    assert output_path.is_file()
    assert output_path.read_bytes()[:8] == PNG_SIGNATURE
    assert metadata["format"] == "png"
    assert metadata["file_size_bytes"] == output_path.stat().st_size
    assert metadata["file_size_bytes"] > len(PNG_SIGNATURE)


def test_png_export_via_langchain_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Memvalidasi actual PNG export melalui LangChain visualization tool lokal."""
    monkeypatch.setattr(visualization_service, "CHART_DIR", tmp_path)

    context = PreprocessingContext("sales.csv")
    registry = create_visualization_tool_registry(context)

    chart_response = registry["create_bar_chart"].invoke({
        "x_column": "product",
        "y_column": "quantity",
        "title": "Sales Quantity",
    })

    export_response = registry["export_chart"].invoke({
        "chart_id": chart_response["chart_id"],
        "output_format": "png",
        "filename": f"{chart_response['chart_id']}_tool.png",
    })

    metadata = export_response["metadata"]
    output_path = tmp_path / metadata["filename"]
    assert output_path.is_file()
    assert output_path.read_bytes()[:8] == PNG_SIGNATURE
    assert export_response["status"] == "success"
    assert metadata["chart_id"] == chart_response["chart_id"]
    assert metadata["format"] == "png"
    assert metadata["file_path"] == str(output_path.relative_to(tmp_path.parent.parent))
    assert metadata["file_size_bytes"] == output_path.stat().st_size
    assert metadata["file_size_bytes"] > len(PNG_SIGNATURE)
