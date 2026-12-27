from fastapi import APIRouter, HTTPException

from app.schemas.agent import AgentChatRequest, AgentChatResponse, AgentChatResponseEnvelope
from app.services.agent_service import chat
from app.services.dataset_service import get_dataset_path
from app.core.exceptions import ProviderUnavailableError


router = APIRouter(prefix="/agent", tags=["Agent"])


@router.post("/chat", response_model=AgentChatResponseEnvelope)
def agent_chat_endpoint(request: AgentChatRequest) -> AgentChatResponseEnvelope:
    if not request.message.strip():
        raise HTTPException(status_code=422, detail="Message tidak boleh kosong.")
    if request.dataset_filename:
        try:
            get_dataset_path(request.dataset_filename)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Dataset not found.") from exc
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail="Invalid dataset context.") from exc
    try:
        return AgentChatResponseEnvelope(data=AgentChatResponse(**chat(request.message, request.dataset_filename)))
    except ValueError as exc:
        if "API key" in str(exc):
            raise ProviderUnavailableError("Agent service is not configured.") from exc
        raise ProviderUnavailableError() from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Agent provider timed out.") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Agent provider request failed.") from exc
