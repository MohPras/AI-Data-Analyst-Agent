"""Local single-user Workflow API built on the existing workflow engine."""
from __future__ import annotations

from copy import deepcopy
from threading import RLock
from typing import Any
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from io import BytesIO
from app.graphs.types import GraphInvocationInput
from app.graphs.workflow_agent import LangGraphWorkflowAgent
from app.schemas.workflow_api import WorkflowAPIResponse, WorkflowApprovalRequest, WorkflowExecutionRequest, WorkflowGenerateRequest, WorkflowSubmitRequest
from app.services.preprocessing_context import PreprocessingContext
from app.workflows.execution_context import WorkflowExecutionContext, initialize_execution_context
from app.workflows.executor import ExecutionAuthorizationError, execute_workflow
from app.workflows.registry import get_operator_metadata, list_operators
from app.workflows.validator import validate_workflow
from app.workflows.regeneration import RegenerationRequest, regenerate_workflow

router = APIRouter(prefix="/workflows", tags=["Workflows"])
_lock = RLock()
_workflows: dict[tuple[str, int], Any] = {}
_validations: dict[tuple[str, int], Any] = {}
_contexts: dict[tuple[str, int], WorkflowExecutionContext] = {}

class _LocalApprovalVerifier:
    def verify(self, state, validation) -> bool:
        return state.approval_status.value == "approved" and state.workflow_id == validation.workflow_id and state.workflow_revision == validation.revision

def _key(workflow): return workflow.workflow_id, workflow.revision

def _store(workflow):
    validation = validate_workflow(workflow)
    if not validation.is_valid:
        raise HTTPException(status_code=422, detail={"message": "Workflow validation failed.", "validation": validation.model_dump(mode="json")})
    try:
        context = initialize_execution_context(workflow, validation)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Workflow is not execution-ready.") from exc
    with _lock:
        _workflows[_key(workflow)] = deepcopy(workflow)
        _validations[_key(workflow)] = validation
        _contexts[_key(workflow)] = context
    return {"workflow": workflow.model_dump(mode="json"), "validation": validation.model_dump(mode="json"), "status": context.state.status.value, "execution_id": context.state.execution_id}

@router.get("/operators", response_model=WorkflowAPIResponse)
def list_workflow_operators():
    return WorkflowAPIResponse(data={"operators": [item.as_dict() for item in list_operators()]})

@router.get("/operators/{operator_id}", response_model=WorkflowAPIResponse)
def workflow_operator(operator_id: str):
    try:
        return WorkflowAPIResponse(data=get_operator_metadata(operator_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Unknown workflow operator.") from exc

@router.post("/generate", response_model=WorkflowAPIResponse)
def generate_workflow(request: WorkflowGenerateRequest):
    if not request.dataset_filename and request.existing_workflow is None:
        raise HTTPException(status_code=400, detail="dataset_filename is required.")
    try:
        result = LangGraphWorkflowAgent().invoke(GraphInvocationInput(**request.model_dump()))
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Workflow planner failed.") from exc
    data = result.model_dump(mode="json")
    if result.workflow is not None and result.validation is not None and result.validation.is_valid:
        data.update(_store(result.workflow))
    return WorkflowAPIResponse(data=data)

@router.post("/submit", response_model=WorkflowAPIResponse, status_code=201)
def submit_workflow(request: WorkflowSubmitRequest):
    return WorkflowAPIResponse(data=_store(request.workflow))

@router.post("/{workflow_id}/{revision}/regenerate", response_model=WorkflowAPIResponse)
def regenerate_workflow_endpoint(workflow_id: str, revision: int, request: WorkflowGenerateRequest):
    with _lock: base = _workflows.get((workflow_id, revision))
    if base is None: raise HTTPException(status_code=404, detail="Workflow revision not found.")
    result = regenerate_workflow(RegenerationRequest(base_workflow=base, expected_workflow_id=workflow_id, expected_revision=revision, instruction=request.message, dataset_filename=base.dataset.filename))
    data = result.model_dump(mode="json")
    if result.workflow is not None and result.validation is not None and result.validation.is_valid:
        data.update(_store(result.workflow))
    return WorkflowAPIResponse(data=data)

@router.post("/{workflow_id}/{revision}/approve", response_model=WorkflowAPIResponse)
def approve_workflow(workflow_id: str, revision: int, request: WorkflowApprovalRequest):
    with _lock: context = _contexts.get((workflow_id, revision))
    if context is None: raise HTTPException(status_code=404, detail="Workflow revision not found.")
    try: state = context.approve(authority_id=request.authority_id)
    except Exception as exc: raise HTTPException(status_code=409, detail="Workflow cannot be approved.") from exc
    return WorkflowAPIResponse(data={"execution_id": state.execution_id, "status": state.status.value, "approval_status": state.approval_status.value, "workflow_id": workflow_id, "revision": revision})

@router.post("/{workflow_id}/{revision}/execute", response_model=WorkflowAPIResponse)
def execute_workflow_endpoint(workflow_id: str, revision: int, request: WorkflowExecutionRequest):
    if request.expected_revision != revision: raise HTTPException(status_code=409, detail="Stale workflow revision.")
    with _lock:
        context, validation = _contexts.get((workflow_id, revision)), _validations.get((workflow_id, revision))
    if context is None or validation is None: raise HTTPException(status_code=404, detail="Workflow revision not found.")
    try:
        result = execute_workflow(context, validation, authorization_verifier=_LocalApprovalVerifier())
    except ExecutionAuthorizationError as exc: raise HTTPException(status_code=403, detail="Workflow approval is missing or stale.") from exc
    state = result.state
    return WorkflowAPIResponse(data={"execution_id": state.execution_id, "status": state.status.value, "node_states": [item.model_dump(mode="json") for item in state.node_states], "result_references": [item.model_dump(mode="json") for item in state.result_references], "artifact_references": [item.model_dump(mode="json") for item in state.artifact_references], "processed_datasets": [item.model_dump(mode="json") for item in state.processed_datasets], "error": state.error.model_dump(mode="json") if state.error else None, "summary": result.working_summary()})

@router.get("/{workflow_id}/{revision}/results", response_model=WorkflowAPIResponse)
def workflow_results(workflow_id: str, revision: int):
    with _lock: context = _contexts.get((workflow_id, revision))
    if context is None: raise HTTPException(status_code=404, detail="Workflow revision not found.")
    state = context.state
    frame = context.runtime_context.get_dataframe().head(20)
    preview = frame.astype(object).where(frame.notna(), None).to_dict(orient="records")
    return WorkflowAPIResponse(data={"status": state.status.value, "summary": context.working_summary(), "dataset_preview": preview, "analysis_results": _bounded(context.runtime_context.get_analysis_results()), "charts": _bounded(context.runtime_context.get_chart_artifacts()), "processed_datasets": [item.model_dump(mode="json") for item in state.processed_datasets], "result_references": [item.model_dump(mode="json") for item in state.result_references], "artifact_references": [item.model_dump(mode="json") for item in state.artifact_references]})

@router.get("/{workflow_id}/{revision}/charts/{chart_id}/download")
def download_chart(workflow_id: str, revision: int, chart_id: str):
    with _lock: context = _contexts.get((workflow_id, revision))
    if context is None: raise HTTPException(status_code=404, detail="Workflow revision not found.")
    try: artifact = context.runtime_context.get_chart_artifact(chart_id)
    except KeyError as exc: raise HTTPException(status_code=404, detail="Chart artifact not found.") from exc
    import json
    return StreamingResponse(BytesIO(json.dumps(artifact, allow_nan=False).encode()), media_type="application/json", headers={"Content-Disposition": f'attachment; filename="{chart_id}.json"', "X-Content-Type-Options": "nosniff"})

@router.get("/{workflow_id}/{revision}/processed/{filename}")
def download_processed(workflow_id: str, revision: int, filename: str):
    with _lock: context = _contexts.get((workflow_id, revision))
    if context is None: raise HTTPException(status_code=404, detail="Workflow revision not found.")
    refs = context.state.processed_datasets
    ref = next((item for item in refs if item.filename == filename), None)
    if ref is None: raise HTTPException(status_code=404, detail="Processed dataset artifact not found.")
    from app.services.preprocessing_service import PROCESSED_DATASET_DIR
    from pathlib import Path
    path = (PROCESSED_DATASET_DIR / filename).resolve()
    if path.parent != PROCESSED_DATASET_DIR.resolve() or not path.is_file(): raise HTTPException(status_code=404, detail="Processed dataset artifact not found.")
    from fastapi.responses import FileResponse
    media = "text/csv" if path.suffix.lower() == ".csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(path, media_type=media, filename=path.name, headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})

def _bounded(value: Any) -> Any:
    if hasattr(value, "head") and hasattr(value, "to_dict"):
        frame = value.head(20)
        return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")
    if isinstance(value, dict): return {str(k): _bounded(v) for k, v in list(value.items())[:32]}
    if isinstance(value, list): return [_bounded(v) for v in value[:20]]
    return value if isinstance(value, (str, int, float, bool)) or value is None else str(value)
