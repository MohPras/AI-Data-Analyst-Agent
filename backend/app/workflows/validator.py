"""Deterministic static validation for canonical workflow definitions."""

from __future__ import annotations

import re

from app.schemas.workflow import WorkflowDefinition
from app.services.analysis_service import NUMERIC_AGGREGATIONS, SUPPORTED_AGGREGATIONS
from app.services.visualization_service import validate_chart_configuration
from app.workflows.validation_rules import inspect_dataset_reference, inspect_structure
from app.workflows.schema_resolver import resolve_workflow_schemas
from app.workflows.registry import has_operator, get_operator
from app.workflows.validation_types import (
    ValidationCategory,
    ValidationIssue,
    ValidationSeverity,
    ValidationStatus,
    ValidationSummary,
    WorkflowValidationResult,
)


def validate_workflow(workflow: WorkflowDefinition) -> WorkflowValidationResult:
    """Run all static validation layers without executing workflow operators.

    A valid result means the workflow is eligible for a future approval step;
    it is neither human approval nor a guarantee of runtime execution success.
    """
    structure = inspect_structure(workflow)
    issues = list(structure.issues)
    dataset_fingerprint = None
    if not any(issue.category == ValidationCategory.STRUCTURAL for issue in issues):
        dataset_issues, initial_schema, dataset_fingerprint = inspect_dataset_reference(workflow)
        issues.extend(dataset_issues)
        if not any(issue.category == ValidationCategory.DATASET for issue in issues):
            if structure.execution_order:
                resolved = resolve_workflow_schemas(workflow, structure.execution_order, initial_schema or {})
                issues.extend(resolved.issues)
                issues.extend(_validate_operators_and_parameters(
                    workflow,
                    resolved.node_input_columns,
                    resolved.node_named_result_inputs,
                ))
                issues.extend(_validate_named_references(
                    workflow,
                    resolved.named_result_columns,
                    resolved.named_result_types,
                    structure.execution_order,
                ))
                issues.extend(_validate_output_readiness(workflow))
            else:
                issues.append(ValidationIssue(code="VALIDATION.ORDER_UNKNOWN", severity=ValidationSeverity.WARNING, category=ValidationCategory.UPSTREAM_SCHEMA, message="Execution order belum dapat ditentukan; schema validation menunggu graph yang valid."))
    errors = [issue for issue in issues if issue.severity == ValidationSeverity.ERROR]
    warnings = [issue for issue in issues if issue.severity == ValidationSeverity.WARNING]
    if errors:
        status = ValidationStatus.INVALID
    elif any(issue.code in {
        "PARAMETER.REQUIRED_MISSING",
        "PARAMETER.REQUIRED_EMPTY",
        "PARAMETER.REQUIRED_NESTED",
        "PARAMETER.CONDITIONAL_REQUIRED",
        "OUTPUT.FILENAME_REQUIRED",
        "OUTPUT.CHART_REFERENCE_REQUIRED",
        "RESULT.REFERENCE_REQUIRED",
        "CHART.REFERENCE_REQUIRED",
    } for issue in warnings):
        status = ValidationStatus.INCOMPLETE
    elif any(issue.code in {"VALIDATION.ORDER_UNKNOWN", "RESULT.SCHEMA_PENDING", "SCHEMA.PROPAGATION_PENDING"} for issue in warnings):
        status = ValidationStatus.PENDING
    else:
        status = ValidationStatus.VALID
    readiness_codes = {
        ValidationStatus.VALID: ("EXECUTION.APPROVAL_REQUIRED", "Workflow lolos validasi statis dan dapat diajukan untuk approval; hasil ini bukan approval atau izin eksekusi."),
        ValidationStatus.INVALID: ("EXECUTION.BLOCKED_BY_VALIDATION", "Workflow tidak dapat diajukan karena terdapat validation errors."),
        ValidationStatus.INCOMPLETE: ("EXECUTION.CONFIGURATION_INCOMPLETE", "Workflow belum lengkap untuk diajukan ke tahap approval."),
        ValidationStatus.PENDING: ("EXECUTION.VALIDATION_PENDING", "Kesiapan workflow belum dapat dipastikan secara statis."),
    }
    readiness_code, readiness_message = readiness_codes[status]
    warnings.append(ValidationIssue(
        code=readiness_code,
        severity=ValidationSeverity.WARNING,
        category=ValidationCategory.EXECUTION_READINESS,
        message=readiness_message,
    ))
    return WorkflowValidationResult(
        workflow_id=workflow.workflow_id,
        revision=workflow.revision,
        dataset_fingerprint=dataset_fingerprint,
        status=status,
        is_valid=status == ValidationStatus.VALID,
        errors=errors,
        warnings=warnings,
        summary=ValidationSummary(total_nodes=len(workflow.nodes), error_count=len(errors), warning_count=len(warnings)),
    )


def _validate_operators_and_parameters(
    workflow: WorkflowDefinition,
    inputs: dict[str, dict[str, str]],
    named_inputs: dict[str, dict[str, dict[str, str] | None]],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for node in workflow.nodes:
        if not has_operator(node.operator_id):
            issues.append(ValidationIssue(code="OPERATOR.UNKNOWN", severity=ValidationSeverity.ERROR, category=ValidationCategory.OPERATOR, node_id=node.id, operator_id=node.operator_id, message="Operator tidak terdaftar."))
            continue
        definition = get_operator(node.operator_id)
        schema = {parameter.name: parameter for parameter in definition.parameters}
        for name, parameter in schema.items():
            if parameter.required and name not in node.parameters:
                issues.append(ValidationIssue(code="PARAMETER.REQUIRED_MISSING", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"Parameter wajib '{name}' belum diisi."))
                continue
            if name not in node.parameters:
                continue
            value = node.parameters[name]
            if not _matches_type(value, parameter.type):
                issues.append(ValidationIssue(code="PARAMETER.TYPE_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"Tipe parameter '{name}' tidak sesuai kontrak operator."))
            if parameter.allowed_values and value is not None and value not in parameter.allowed_values:
                issues.append(ValidationIssue(code="PARAMETER.VALUE_NOT_ALLOWED", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"Nilai parameter '{name}' tidak didukung."))
        for name in node.parameters.keys() - schema.keys():
            issues.append(ValidationIssue(code="PARAMETER.UNKNOWN", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"Parameter '{name}' tidak dikenal untuk operator."))
        for name, parameter in schema.items():
            if parameter.required and isinstance(node.parameters.get(name), (list, dict)) and not node.parameters[name]:
                issues.append(ValidationIssue(code="PARAMETER.REQUIRED_EMPTY", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"Parameter wajib '{name}' tidak boleh kosong."))
            if isinstance(node.parameters.get(name), list) and parameter.type.startswith("array["):
                values = node.parameters[name]
                if len(values) != len(set(map(repr, values))):
                    issues.append(ValidationIssue(code="PARAMETER.DUPLICATE_ITEMS", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"Parameter '{name}' tidak boleh memiliki item duplikat."))
        source_reference = node.parameters.get("source_reference")
        named_schema_known = True
        if isinstance(source_reference, str):
            # Explicit named sources are authoritative. An unknown or statically
            # opaque named result must never fall back to the working dataframe.
            named_schema = named_inputs.get(node.id, {}).get(source_reference)
            named_schema_known = named_schema is not None
            columns = named_schema or {}
        else:
            columns = inputs.get(node.id, {})
        for parameter_name in ("column", "date_column", "value_column", "x_column", "y_column", "names_column", "values_column", "group_column"):
            value = node.parameters.get(parameter_name)
            if named_schema_known and isinstance(value, str) and value not in columns:
                issues.append(ValidationIssue(code="SCHEMA.COLUMN_NOT_FOUND", severity=ValidationSeverity.ERROR, category=ValidationCategory.UPSTREAM_SCHEMA, node_id=node.id, operator_id=node.operator_id, parameter_path=parameter_name, message=f"Kolom '{value}' tidak tersedia pada input node."))
        for parameter_name in ("columns", "group_columns", "index", "values"):
            values = node.parameters.get(parameter_name)
            if isinstance(values, list):
                for index, value in enumerate(values):
                    if named_schema_known and isinstance(value, str) and value not in columns:
                        issues.append(ValidationIssue(code="SCHEMA.COLUMN_NOT_FOUND", severity=ValidationSeverity.ERROR, category=ValidationCategory.UPSTREAM_SCHEMA, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{parameter_name}[{index}]", message=f"Kolom '{value}' tidak tersedia pada input node."))
        if node.operator_id in {"aggregate_dataset", "group_by_analysis"}:
            _validate_aggregations(node, columns, issues)
        if node.operator_id == "create_calculated_column":
            _validate_operands(node, columns, issues)
        if node.operator_id == "filter_dataset":
            operator = node.parameters.get("operator")
            value = node.parameters.get("value")
            if isinstance(operator, str) and operator in {"in", "not_in"} and value is not None and not isinstance(value, list):
                issues.append(ValidationIssue(code="PARAMETER.FILTER_VALUE_TYPE", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="value", message="Operator in/not_in membutuhkan value berupa array."))
            elif isinstance(operator, str) and operator not in {"is_null", "not_null"} and value is None:
                issues.append(ValidationIssue(code="PARAMETER.CONDITIONAL_REQUIRED", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="value", message="Filter operator yang dipilih membutuhkan value."))
        if node.operator_id == "handle_missing_values" and node.parameters.get("strategy") == "constant" and node.parameters.get("fill_value") is None:
            issues.append(ValidationIssue(code="PARAMETER.CONDITIONAL_REQUIRED", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="fill_value", message="fill_value diperlukan untuk strategy constant."))
        if node.operator_id == "filter_dataset" and isinstance(node.parameters.get("operator"), str) and node.parameters.get("operator") in {"is_null", "not_null"} and node.parameters.get("value") is not None:
            issues.append(ValidationIssue(code="PARAMETER.CONDITIONAL_UNUSED", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="value", message="Operator null check tidak menerima value."))
        if node.operator_id == "rename_columns":
            mapping = node.parameters.get("mapping")
            if isinstance(mapping, dict):
                targets = list(mapping.values())
                if not mapping:
                    issues.append(ValidationIssue(code="PARAMETER.MAPPING_EMPTY", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="mapping", message="Mapping rename belum berisi kolom."))
                valid_targets = all(isinstance(value, str) and value.strip() for value in targets)
                if not valid_targets or (valid_targets and len(targets) != len(set(targets))):
                    issues.append(ValidationIssue(code="PARAMETER.MAPPING_INVALID", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="mapping", message="Nama kolom hasil rename harus non-empty dan unik."))
        if node.operator_id == "drop_columns" and isinstance(node.parameters.get("columns"), list) and columns and all(isinstance(column, str) for column in node.parameters["columns"]) and set(node.parameters["columns"]) >= set(columns):
            issues.append(ValidationIssue(code="SCHEMA.DROP_ALL_COLUMNS", severity=ValidationSeverity.ERROR, category=ValidationCategory.UPSTREAM_SCHEMA, node_id=node.id, operator_id=node.operator_id, parameter_path="columns", message="Drop Columns tidak boleh menghapus seluruh kolom."))
        if node.operator_id == "select_columns" and isinstance(node.parameters.get("columns"), list) and not node.parameters["columns"]:
            issues.append(ValidationIssue(code="PARAMETER.REQUIRED_EMPTY", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="columns", message="Select Columns membutuhkan setidaknya satu kolom."))
        if node.operator_id in {"remove_duplicates", "descriptive_statistics"} and isinstance(node.parameters.get("columns"), list) and not node.parameters["columns"]:
            issues.append(ValidationIssue(code="PARAMETER.REQUIRED_EMPTY", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="columns", message="Pilihan kolom yang dikirim tidak boleh berupa array kosong."))
        if node.operator_id == "sort_dataset":
            columns_parameter = node.parameters.get("columns")
            ascending = node.parameters.get("ascending", True)
            if isinstance(columns_parameter, list) and isinstance(ascending, list) and len(columns_parameter) != len(ascending):
                issues.append(ValidationIssue(code="PARAMETER.CROSS_FIELD_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="ascending", message="Jumlah nilai ascending harus sama dengan jumlah sort columns."))
        if node.operator_id == "create_calculated_column":
            decimals = node.parameters.get("decimals")
            if decimals is not None and (not isinstance(decimals, int) or isinstance(decimals, bool) or decimals < 0):
                issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="decimals", message="decimals harus integer non-negative."))
            if isinstance(node.parameters.get("operation"), str) and node.parameters.get("operation") in {"absolute", "square_root", "logarithm"} and node.parameters.get("right") is not None:
                issues.append(ValidationIssue(code="PARAMETER.CONDITIONAL_UNUSED", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="right", message="Operation unary tidak menerima right operand."))
        if node.operator_id == "correlation_analysis" and isinstance(node.parameters.get("min_periods", 2), int) and not isinstance(node.parameters.get("min_periods", 2), bool) and node.parameters.get("min_periods", 2) < 1:
            issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="min_periods", message="min_periods harus minimal 1."))
        if node.operator_id == "ranking_analysis" and isinstance(node.parameters.get("top_n", 10), int) and not isinstance(node.parameters.get("top_n", 10), bool) and node.parameters.get("top_n", 10) < 1:
            issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="top_n", message="top_n harus minimal 1."))
        if node.operator_id == "frequency_analysis" and isinstance(node.parameters.get("top_n"), int) and not isinstance(node.parameters.get("top_n"), bool) and node.parameters["top_n"] < 0:
            issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="top_n", message="top_n tidak boleh negatif."))
        if node.operator_id == "detect_outliers":
            for name in ("iqr_multiplier", "zscore_threshold"):
                value = node.parameters.get(name)
                if isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0:
                    issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=name, message=f"{name} harus lebih besar dari 0."))
        if node.operator_id == "create_donut_chart":
            hole_size = node.parameters.get("hole_size", 0.5)
            if isinstance(hole_size, (int, float)) and not isinstance(hole_size, bool) and not 0 <= hole_size < 1:
                issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="hole_size", message="hole_size harus berada pada rentang [0, 1)."))
        if node.operator_id == "create_histogram" and isinstance(node.parameters.get("bins"), int) and not isinstance(node.parameters.get("bins"), bool) and node.parameters["bins"] < 1:
            issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="bins", message="bins harus minimal 1."))
        if node.operator_id == "create_bar_chart" and isinstance(node.parameters.get("top_n"), int) and not isinstance(node.parameters.get("top_n"), bool) and node.parameters["top_n"] < 1:
            issues.append(ValidationIssue(code="PARAMETER.NUMERIC_CONSTRAINT", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="top_n", message="top_n harus minimal 1."))
        chart_config = node.parameters.get("chart_config")
        if chart_config is not None and isinstance(chart_config, dict) and definition.category == "visualization":
            try:
                validate_chart_configuration(chart_config)
            except ValueError:
                issues.append(ValidationIssue(code="PARAMETER.CHART_CONFIG_INVALID", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_config", message="Chart configuration tidak sesuai batas atau template yang didukung."))
        if node.operator_id in {"aggregate_dataset", "group_by_analysis"}:
            for index, aggregation in enumerate(node.parameters.get("aggregations", [])):
                if isinstance(aggregation, dict):
                    column = aggregation.get("column")
                    operation = aggregation.get("operation")
                    if operation in NUMERIC_AGGREGATIONS and isinstance(column, str) and column in columns and not _is_numeric_dtype(columns[column]):
                        issues.append(ValidationIssue(code="TYPE.NUMERIC_REQUIRED", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATA_TYPE, node_id=node.id, operator_id=node.operator_id, parameter_path=f"aggregations[{index}].column", message=f"Aggregation '{operation}' membutuhkan kolom numerik."))
        _validate_column_types(node, columns, named_schema_known, issues)
    return issues


def _matches_type(value, expected: str) -> bool:
    if expected.endswith("|null") and value is None:
        return True
    expected = expected.replace("|null", "")
    if expected == "json": return True
    if expected == "string" or expected == "stored_filename": return isinstance(value, str)
    if expected == "boolean": return isinstance(value, bool)
    if expected == "integer": return isinstance(value, int) and not isinstance(value, bool)
    if expected in {"number", "float"}: return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected.startswith("array["):
        if not isinstance(value, list):
            return False
        item_type = expected[6:-1]
        return all(_matches_type(item, item_type) for item in value)
    if expected == "object": return isinstance(value, dict)
    if expected == "operand": return isinstance(value, (dict, int, float)) and not isinstance(value, bool)
    if "|" in expected: return any(_matches_type(value, item) for item in expected.split("|"))
    return True


def _is_numeric_dtype(dtype: str) -> bool:
    lowered = dtype.lower()
    return lowered.startswith(("int", "uint", "float", "number", "double", "decimal")) and lowered != "bool"


def _validate_column_types(node, columns, schema_known, issues):
    if not schema_known:
        return
    operator_id = node.operator_id
    numeric_parameters: set[str] = set()
    if operator_id in {"descriptive_statistics", "correlation_analysis", "detect_outliers"}:
        numeric_parameters.add("columns")
    if operator_id == "ranking_analysis":
        numeric_parameters.add("column")
    if operator_id == "trend_analysis":
        numeric_parameters.add("value_column")
    numeric_parameters.update({
        "create_bar_chart": {"y_column"},
        "create_horizontal_bar_chart": {"y_column"},
        "create_line_chart": {"y_column"},
        "create_area_chart": {"y_column"},
        "create_pie_chart": {"values_column"},
        "create_donut_chart": {"values_column"},
        "create_scatter_plot": {"x_column", "y_column"},
        "create_histogram": {"column"},
        "create_box_plot": {"value_column"},
    }.get(operator_id, set()))
    for parameter in numeric_parameters:
        value = node.parameters.get(parameter)
        selected = value if isinstance(value, list) else [value]
        for index, column in enumerate(selected):
            if isinstance(column, str) and column in columns and not _is_numeric_dtype(columns[column]):
                path = f"{parameter}[{index}]" if isinstance(value, list) else parameter
                issues.append(ValidationIssue(code="TYPE.NUMERIC_REQUIRED", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATA_TYPE, node_id=node.id, operator_id=operator_id, parameter_path=path, message=f"Kolom '{column}' harus bertipe numerik untuk operator ini."))
    if operator_id == "handle_missing_values" and node.parameters.get("strategy") in {"mean", "median"}:
        for index, column in enumerate(node.parameters.get("columns", [])):
            if isinstance(column, str) and column in columns and not _is_numeric_dtype(columns[column]):
                issues.append(ValidationIssue(code="TYPE.NUMERIC_REQUIRED", severity=ValidationSeverity.ERROR, category=ValidationCategory.DATA_TYPE, node_id=node.id, operator_id=operator_id, parameter_path=f"columns[{index}]", message=f"Strategi {node.parameters['strategy']} membutuhkan kolom numerik."))
    if operator_id == "trend_analysis":
        date_column = node.parameters.get("date_column")
        if isinstance(date_column, str) and date_column in columns and columns[date_column].lower() in {"object", "string"}:
            issues.append(ValidationIssue(code="TYPE.DATE_PARSE_RUNTIME", severity=ValidationSeverity.WARNING, category=ValidationCategory.DATA_TYPE, node_id=node.id, operator_id=operator_id, parameter_path="date_column", message="Kolom tanggal berupa teks; parsing aktual tetap diperiksa saat runtime."))


def _validate_aggregations(node, columns, issues):
    items = node.parameters.get("aggregations")
    if not isinstance(items, list):
        return
    aliases = set()
    for index, item in enumerate(items):
        path = f"aggregations[{index}]"
        if not isinstance(item, dict):
            issues.append(ValidationIssue(code="PARAMETER.NESTED_TYPE", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=path, message="Aggregation harus berupa object."))
            continue
        unknown = set(item) - {"column", "operation", "alias"}
        for key in sorted(unknown):
            issues.append(ValidationIssue(code="PARAMETER.UNKNOWN", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.{key}", message="Field aggregation tidak dikenal."))
        if "column" not in item:
            issues.append(ValidationIssue(code="PARAMETER.REQUIRED_NESTED", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.column", message="Aggregation column wajib diisi."))
        elif not isinstance(item.get("column"), str) or not item.get("column"):
            issues.append(ValidationIssue(code="PARAMETER.NESTED_TYPE", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.column", message="Aggregation column wajib berupa non-empty string."))
        if "operation" not in item:
            issues.append(ValidationIssue(code="PARAMETER.REQUIRED_NESTED", severity=ValidationSeverity.WARNING, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.operation", message="Aggregation operation wajib diisi."))
        elif not isinstance(item.get("operation"), str) or item.get("operation") not in SUPPORTED_AGGREGATIONS:
            issues.append(ValidationIssue(code="PARAMETER.AGGREGATION_OPERATION", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.operation", message="Aggregation operation tidak didukung oleh analysis service."))
        if isinstance(item.get("column"), str) and item["column"] not in columns:
            issues.append(ValidationIssue(code="SCHEMA.COLUMN_NOT_FOUND", severity=ValidationSeverity.ERROR, category=ValidationCategory.UPSTREAM_SCHEMA, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.column", message=f"Kolom '{item['column']}' tidak tersedia pada input node."))
        alias = item.get("alias") if "alias" in item else f"{item.get('column')}_{item.get('operation')}"
        if not isinstance(alias, str) or not alias.strip() or alias in aliases:
            issues.append(ValidationIssue(code="PARAMETER.AGGREGATION_ALIAS", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.alias", message="Aggregation alias harus valid dan unik."))
        elif node.operator_id == "group_by_analysis" and alias in node.parameters.get("group_columns", []):
            issues.append(ValidationIssue(code="PARAMETER.AGGREGATION_ALIAS", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{path}.alias", message="Aggregation alias tidak boleh sama dengan group column."))
        else:
            aliases.add(alias)


def _validate_operands(node, columns, issues):
    for key in ("left", "right"):
        operand = node.parameters.get(key)
        operation = node.parameters.get("operation")
        if operand is None and key == "right" and isinstance(operation, str) and operation in {"absolute", "square_root", "logarithm", "round"}:
            continue
        if not isinstance(operand, dict) or operand.get("type") not in ("column", "constant"):
            issues.append(ValidationIssue(code="PARAMETER.OPERAND_INVALID", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=key, message="Operand harus berupa object column atau constant."))
            continue
        if operand["type"] == "column" and (not isinstance(operand.get("value"), str) or operand.get("value") not in columns):
            issues.append(ValidationIssue(code="SCHEMA.COLUMN_NOT_FOUND", severity=ValidationSeverity.ERROR, category=ValidationCategory.UPSTREAM_SCHEMA, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{key}.value", message="Calculated operand column tidak tersedia."))
        if operand["type"] == "constant" and (isinstance(operand.get("value"), bool) or not isinstance(operand.get("value"), (int, float))):
            issues.append(ValidationIssue(code="PARAMETER.OPERAND_INVALID", severity=ValidationSeverity.ERROR, category=ValidationCategory.PARAMETER, node_id=node.id, operator_id=node.operator_id, parameter_path=f"{key}.value", message="Operand constant harus berupa angka."))


def _validate_named_references(
    workflow: WorkflowDefinition,
    named_schemas: dict[str, dict[str, str] | None],
    named_types: dict[str, str],
    execution_order: tuple[str, ...],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    nodes = {node.id: node for node in workflow.nodes}
    order_index = {node_id: index for index, node_id in enumerate(execution_order)}
    result_producers: dict[str, str] = {}
    chart_producers: dict[str, str] = {}
    for node_id in execution_order:
        node = nodes[node_id]
        definition = get_operator(node.operator_id) if has_operator(node.operator_id) else None
        if node.result_name:
            if definition is None or not definition.produces_named_result:
                issues.append(ValidationIssue(code="RESULT.NOT_PRODUCED", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="result_name", message="Operator ini tidak menghasilkan named analysis result."))
            elif node.result_name in result_producers:
                issues.append(ValidationIssue(code="RESULT.DUPLICATE_NAME", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="result_name", message="Named result harus unik."))
            else:
                result_producers[node.result_name] = node.id
        if node.chart_name:
            if definition is None or not definition.produces_chart_artifact:
                issues.append(ValidationIssue(code="CHART.NOT_PRODUCED", severity=ValidationSeverity.ERROR, category=ValidationCategory.CHART_REFERENCE, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_name", message="Operator ini tidak menghasilkan chart artifact."))
            elif node.chart_name in chart_producers:
                issues.append(ValidationIssue(code="CHART.DUPLICATE_NAME", severity=ValidationSeverity.ERROR, category=ValidationCategory.CHART_REFERENCE, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_name", message="Chart reference harus unik."))
            else:
                chart_producers[node.chart_name] = node.id

    available_results: set[str] = set()
    available_charts: set[str] = set()
    for node_id in execution_order:
        node = nodes[node_id]
        ref = node.result_reference
        if ref:
            if ref.producer_node_id != node.id:
                issues.append(ValidationIssue(code="RESULT.PRODUCER_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="result_reference.producer_node_id", message="Producer result reference tidak sesuai node pemilik."))
            if ref.name != node.result_name:
                issues.append(ValidationIssue(code="RESULT.NAME_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="result_reference.name", message="Nama result reference tidak sesuai result_name."))
        elif node.result_name and has_operator(node.operator_id) and get_operator(node.operator_id).produces_named_result:
            issues.append(ValidationIssue(code="RESULT.REFERENCE_REQUIRED", severity=ValidationSeverity.WARNING, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="result_reference", message="Producer named result belum memiliki reference identity."))
        chart_ref = node.chart_reference
        if chart_ref and chart_ref.producer_node_id != node.id:
            issues.append(ValidationIssue(code="CHART.PRODUCER_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.CHART_REFERENCE, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_reference.producer_node_id", message="Chart reference tidak sesuai node pemilik."))
        if chart_ref and chart_ref.chart_id != node.chart_name:
            issues.append(ValidationIssue(code="CHART.NAME_MISMATCH", severity=ValidationSeverity.ERROR, category=ValidationCategory.CHART_REFERENCE, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_reference.chart_id", message="Chart reference tidak sesuai chart_name."))
        source = node.parameters.get("source_reference")
        if source is not None:
            producer_id = result_producers.get(source) if isinstance(source, str) else None
            if producer_id is None:
                issues.append(ValidationIssue(code="RESULT.UNKNOWN_REFERENCE", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="source_reference", message="Named result source tidak tersedia."))
            elif producer_id == node.id:
                issues.append(ValidationIssue(code="RESULT.SELF_REFERENCE", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="source_reference", message="Node tidak dapat menggunakan result yang dibuat oleh dirinya sendiri."))
            elif order_index[producer_id] >= order_index[node.id]:
                issues.append(ValidationIssue(code="RESULT.FORWARD_REFERENCE", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="source_reference", message="Named result producer harus tersedia lebih awal dalam execution order."))
            elif source not in available_results:
                pass  # The forward-reference issue above is authoritative.
            elif named_types.get(source) != "dataframe":
                issues.append(ValidationIssue(code="RESULT.NOT_TABULAR", severity=ValidationSeverity.ERROR, category=ValidationCategory.NAMED_RESULT, node_id=node.id, operator_id=node.operator_id, parameter_path="source_reference", message="Chart source harus berupa named result tabular."))
            elif named_schemas.get(source) is None:
                issues.append(ValidationIssue(code="RESULT.SCHEMA_PENDING", severity=ValidationSeverity.WARNING, category=ValidationCategory.UPSTREAM_SCHEMA, node_id=node.id, operator_id=node.operator_id, parameter_path="source_reference", message="Schema named result bergantung pada data runtime dan belum dapat dipastikan secara statis."))
        chart_id = node.parameters.get("chart_id")
        if chart_id is not None:
            producer_id = chart_producers.get(chart_id) if isinstance(chart_id, str) else None
            if producer_id is None:
                issues.append(ValidationIssue(code="CHART.UNKNOWN_REFERENCE", severity=ValidationSeverity.ERROR, category=ValidationCategory.CHART_REFERENCE, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_id", message="Chart artifact tidak tersedia."))
            elif producer_id == node.id or order_index[producer_id] >= order_index[node.id]:
                issues.append(ValidationIssue(code="CHART.FORWARD_REFERENCE", severity=ValidationSeverity.ERROR, category=ValidationCategory.CHART_REFERENCE, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_id", message="Chart producer harus tersedia lebih awal dalam execution order."))
            elif chart_id not in available_charts:
                pass
        if node.result_name and node.result_name in result_producers and result_producers[node.result_name] == node.id:
            available_results.add(node.result_name)
        if node.chart_name and node.chart_name in chart_producers and chart_producers[node.chart_name] == node.id:
            available_charts.add(node.chart_name)
    return issues


def _validate_output_readiness(workflow: WorkflowDefinition) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for node in workflow.nodes:
        if node.operator_id == "save_processed_dataset":
            filename = node.parameters.get("filename")
            if not isinstance(filename, str) or not filename.strip():
                issues.append(ValidationIssue(code="OUTPUT.FILENAME_REQUIRED", severity=ValidationSeverity.WARNING, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="filename", message="Nama file output wajib diisi."))
            elif any(character in filename for character in ("/", "\\", ":")) or any(ord(character) < 32 for character in filename):
                issues.append(ValidationIssue(code="OUTPUT.UNSAFE_FILENAME", severity=ValidationSeverity.ERROR, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="filename", message="Nama file output tidak aman."))
            elif not filename.lower().endswith((".csv", ".xlsx")):
                issues.append(ValidationIssue(code="OUTPUT.UNSUPPORTED_FORMAT", severity=ValidationSeverity.ERROR, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="filename", message="Format output harus CSV atau XLSX."))
            elif not re.fullmatch(r"[A-Za-z0-9_-]+\.(csv|xlsx)", filename, re.I):
                issues.append(ValidationIssue(code="OUTPUT.UNSAFE_FILENAME", severity=ValidationSeverity.ERROR, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="filename", message="Nama file output tidak aman."))
        if node.operator_id == "export_chart":
            if not node.parameters.get("chart_id"):
                issues.append(ValidationIssue(code="OUTPUT.CHART_REFERENCE_REQUIRED", severity=ValidationSeverity.WARNING, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="chart_id", message="Export Chart membutuhkan chart_id yang tersedia."))
            output_format = node.parameters.get("output_format", "json")
            if not isinstance(output_format, str) or output_format not in {"json", "png"}:
                issues.append(ValidationIssue(code="OUTPUT.UNSUPPORTED_FORMAT", severity=ValidationSeverity.ERROR, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="output_format", message="Format export chart tidak didukung."))
            filename = node.parameters.get("filename")
            if filename is not None and (not isinstance(filename, str) or not re.fullmatch(r"[A-Za-z0-9_-]+\.(json|png)", filename, re.I) or filename.rsplit(".", 1)[-1].lower() != output_format):
                issues.append(ValidationIssue(code="OUTPUT.UNSAFE_FILENAME", severity=ValidationSeverity.ERROR, category=ValidationCategory.OUTPUT, node_id=node.id, operator_id=node.operator_id, parameter_path="filename", message="Nama file export tidak aman atau formatnya tidak didukung."))
    return issues
