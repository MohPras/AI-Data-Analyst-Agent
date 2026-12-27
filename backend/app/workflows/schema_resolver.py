"""Static working and named-result schema propagation for workflow validation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.schemas.workflow import WorkflowDefinition
from app.workflows.registry import get_operator
from app.workflows.validation_types import ValidationCategory, ValidationIssue, ValidationSeverity


@dataclass(frozen=True)
class ResolvedSchemas:
    execution_order: tuple[str, ...]
    node_input_columns: dict[str, dict[str, str]]
    node_output_columns: dict[str, dict[str, str]]
    named_result_columns: dict[str, dict[str, str] | None]
    node_named_result_inputs: dict[str, dict[str, dict[str, str] | None]]
    named_result_types: dict[str, str]
    issues: tuple[ValidationIssue, ...]


NUMERIC_TYPES = {"int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64", "float16", "float32", "float64", "number", "int"}
DATETIME_TYPES = {"datetime", "datetime64[ns]", "date", "timestamp"}


def _issue(code: str, category: ValidationCategory, message: str, node_id: str, operator_id: str, path: str | None = None, severity: ValidationSeverity = ValidationSeverity.ERROR) -> ValidationIssue:
    return ValidationIssue(code=code, severity=severity, category=category, node_id=node_id, operator_id=operator_id, parameter_path=path, message=message)


def resolve_workflow_schemas(workflow: WorkflowDefinition, execution_order: tuple[str, ...], initial_columns: dict[str, str]) -> ResolvedSchemas:
    by_id = {node.id: node for node in workflow.nodes}
    working = dict(initial_columns)
    inputs: dict[str, dict[str, str]] = {}
    outputs: dict[str, dict[str, str]] = {}
    named: dict[str, dict[str, str] | None] = {}
    named_types: dict[str, str] = {}
    node_named_inputs: dict[str, dict[str, dict[str, str] | None]] = {}
    issues: list[ValidationIssue] = []
    for node_id in execution_order:
        node = by_id[node_id]
        params = node.parameters
        inputs[node_id] = dict(working)
        source_name = params.get("source_reference")
        node_named_inputs[node_id] = (
            {source_name: dict(named[source_name]) if named.get(source_name) is not None else None}
            if isinstance(source_name, str) and source_name in named
            else {}
        )
        out = dict(working)
        op = node.operator_id
        if op == "convert_data_type":
            col, target = params.get("column"), params.get("target_type")
            mapping = {"integer": "int64", "float": "float64", "string": "object", "boolean": "bool", "datetime": "datetime64[ns]"}
            if isinstance(col, str) and col in out and target in mapping:
                out[col] = mapping[target]
        elif op == "rename_columns":
            mapping = params.get("mapping")
            if isinstance(mapping, dict):
                valid_mapping = True
                for old, new in mapping.items():
                    if old not in out:
                        issues.append(_issue("SCHEMA.COLUMN_NOT_FOUND", ValidationCategory.UPSTREAM_SCHEMA, f"Kolom '{old}' tidak tersedia untuk rename.", node_id, op, f"mapping.{old}"))
                        valid_mapping = False
                    if not isinstance(new, str) or not new.strip():
                        issues.append(_issue("SCHEMA.INVALID_RENAME", ValidationCategory.PARAMETER, "Nama kolom baru harus berupa string non-empty.", node_id, op, f"mapping.{old}"))
                        valid_mapping = False
                renamed_names = [mapping.get(column, column) for column in out]
                if len(renamed_names) != len(set(renamed_names)):
                    issues.append(_issue("SCHEMA.COLUMN_CONFLICT", ValidationCategory.UPSTREAM_SCHEMA, "Rename menghasilkan nama kolom duplikat.", node_id, op, "mapping"))
                    valid_mapping = False
                if valid_mapping:
                    out = {mapping.get(column, column): dtype for column, dtype in out.items()}
        elif op == "select_columns":
            selected = params.get("columns")
            if isinstance(selected, list) and all(isinstance(col, str) and col in out for col in selected):
                out = {col: out[col] for col in selected}
        elif op == "drop_columns":
            dropped = params.get("columns")
            if isinstance(dropped, list):
                out = {col: dtype for col, dtype in out.items() if col not in dropped}
        elif op == "create_calculated_column":
            name, operation = params.get("new_column"), params.get("operation")
            if isinstance(name, str):
                if name in out and not params.get("overwrite", False):
                    issues.append(_issue("SCHEMA.COLUMN_CONFLICT", ValidationCategory.UPSTREAM_SCHEMA, f"Calculated column '{name}' sudah tersedia.", node_id, op, "new_column"))
                else:
                    operands = (params.get("left"), params.get("right"))
                    compatible = True
                    for operand_name, operand in zip(("left", "right"), operands):
                        if isinstance(operand, dict) and operand.get("type") == "column":
                            col = operand.get("value")
                            if col not in working:
                                issues.append(_issue("SCHEMA.COLUMN_NOT_FOUND", ValidationCategory.UPSTREAM_SCHEMA, f"Operand column '{col}' tidak tersedia.", node_id, op, operand_name))
                                compatible = False
                            elif working[col].lower() not in NUMERIC_TYPES:
                                issues.append(_issue("TYPE.NUMERIC_REQUIRED", ValidationCategory.DATA_TYPE, f"Operand column '{col}' harus numerik.", node_id, op, operand_name))
                                compatible = False
                    if compatible and operation in {"add", "subtract", "multiply", "divide", "floor_divide", "modulo", "power", "percentage", "absolute", "round", "square_root", "logarithm"}:
                        out[name] = "int64" if operation == "round" and all(not isinstance(operand, dict) or operand.get("type") == "constant" and isinstance(operand.get("value"), int) for operand in operands) else "float64"
        elif op in {"descriptive_statistics", "aggregate_dataset", "group_by_analysis", "correlation_analysis", "trend_analysis", "detect_outliers", "ranking_analysis", "frequency_analysis", "pivot_table_analysis"}:
            result_columns: dict[str, str] | None = None
            result_type = "structured"
            if op == "group_by_analysis":
                result_type = "dataframe"
                result_columns = {}
                result_columns.update({col: working[col] for col in params.get("group_columns", []) if col in working})
                aggregations = params.get("aggregations", [])
                if not isinstance(aggregations, list) or not aggregations or any(
                    not isinstance(agg, dict)
                    or not isinstance(agg.get("column"), str)
                    or not isinstance(agg.get("operation"), str)
                    for agg in aggregations
                ):
                    result_columns = None
                for agg in aggregations if isinstance(aggregations, list) else []:
                    if isinstance(agg, dict):
                        alias = agg.get("alias") if "alias" in agg else f"{agg.get('column')}_{agg.get('operation')}"
                        if result_columns is not None and isinstance(alias, str) and alias:
                            operation = agg.get("operation")
                            result_columns[alias] = "int64" if operation in {"count", "size", "nunique"} else "float64"
            elif op == "aggregate_dataset":
                # The service returns a structured summary object, not a frame.
                result_type = "structured"
            elif op == "trend_analysis":
                result_type = "dataframe"
                result_columns = {"period": "datetime64[ns]", "value": "float64"}
                if params.get("include_change", True):
                    result_columns.update({"absolute_change": "float64", "percentage_change": "float64"})
            elif op == "pivot_table_analysis":
                # Pivot output field names depend on values in the data. Do not
                # claim a complete static schema without executing the analysis.
                result_type = "dataframe"
                result_columns = None
            elif op in {"ranking_analysis", "frequency_analysis"}:
                result_type = "dataframe"
                result_columns = _tabular_result_columns(op, params, working)
            if node.result_name:
                named[node.result_name] = result_columns
                named_types[node.result_name] = result_type
            # Analysis is read-only with respect to working dataframe.
        elif op.startswith("create_") and node.chart_name:
            pass  # visualization consumes data/result and creates only an artifact reference
        outputs[node_id] = out
        working = out
    return ResolvedSchemas(execution_order, inputs, outputs, named, node_named_inputs, named_types, tuple(issues))


def _tabular_result_columns(operator_id: str, params: dict[str, Any], working: dict[str, str]) -> dict[str, str]:
    if operator_id == "ranking_analysis":
        result = dict(working)
        if params.get("include_rank", True):
            result["rank"] = "float64"
        return result
    return {"value": "object", "frequency": "int64", "percentage": "float64", "cumulative_percentage": "float64"}
