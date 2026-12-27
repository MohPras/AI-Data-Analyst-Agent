"""Shared structural workflow contract for AI and manual drafts."""

from __future__ import annotations

import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
StoredFilename = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
type JsonValue = str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class DatasetReference(StrictModel):
    filename: StoredFilename


class NamedResultReference(StrictModel):
    name: Identifier
    producer_node_id: Identifier


class ChartArtifactReference(StrictModel):
    producer_node_id: Identifier
    chart_id: Identifier | None = None


class NodePresentation(StrictModel):
    x: float
    y: float

    @model_validator(mode="after")
    def finite_coordinates(self) -> NodePresentation:
        if not math.isfinite(self.x) or not math.isfinite(self.y):
            raise ValueError("Node position must be finite.")
        return self


class WorkflowPresentation(StrictModel):
    nodes: dict[Identifier, NodePresentation] = Field(default_factory=dict)


class WorkflowNode(StrictModel):
    id: Identifier
    operator_id: Identifier
    parameters: dict[str, JsonValue] = Field(default_factory=dict)
    result_reference: NamedResultReference | None = None
    chart_reference: ChartArtifactReference | None = None
    result_name: Identifier | None = None
    chart_name: Identifier | None = None

    @model_validator(mode="after")
    def json_parameters(self) -> WorkflowNode:
        def check(value: JsonValue) -> None:
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("Parameters must contain finite JSON numbers.")
            if isinstance(value, list):
                for item in value:
                    check(item)
            if isinstance(value, dict):
                for item in value.values():
                    check(item)

        for value in self.parameters.values():
            check(value)
        return self


class WorkflowEdge(StrictModel):
    source: Identifier
    target: Identifier


class WorkflowMetadata(StrictModel):
    name: Identifier
    description: str | None = None


class WorkflowDefinition(StrictModel):
    schema_version: Literal["1.0"]
    workflow_id: Identifier
    revision: int = Field(ge=1, strict=True)
    origin: Literal["ai", "manual"]
    metadata: WorkflowMetadata
    dataset: DatasetReference
    nodes: list[WorkflowNode] = Field(min_length=1)
    edges: list[WorkflowEdge] = Field(default_factory=list)
    presentation: WorkflowPresentation | None = None

    @model_validator(mode="after")
    def identity_and_references(self) -> WorkflowDefinition:
        ids = [node.id for node in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate node IDs.")
        known = set(ids)
        if any(edge.source not in known or edge.target not in known for edge in self.edges):
            raise ValueError("Edge references unknown node ID.")
        return self
