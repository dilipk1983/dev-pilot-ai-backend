import logging

from fastapi import APIRouter, Depends, HTTPException
from app.services.chat_service import ChatService
from app.services.sync_service import SyncService
from app.schemas.chat import ChatRequest, ChatResponse, ChatSession, ChatSessionDetail, ChatSessionSummary, SaveResponse
from fastapi.responses import JSONResponse


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/chat",
    tags=["chat"],
)


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, chat_service: ChatService = Depends(ChatService)):
    return chat_service.chat(payload)
   
@router.post("/save", response_model=SaveResponse)
def save(chat_session: ChatSession, chat_service: ChatService = Depends(ChatService)):
    return chat_service.save(chat_session)


@router.get("/sessions", response_model=list[ChatSessionSummary])
def list_sessions(chat_service: ChatService = Depends(ChatService)):
    return chat_service.list_saved_sessions()


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
def get_session(session_id: int, chat_service: ChatService = Depends(ChatService)):
    return chat_service.get_saved_session(session_id)


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, chat_service: ChatService = Depends(ChatService)):
    return chat_service.delete_saved_session(session_id)

# --- SYNC DATA ENDPOINT ---
@router.post("/sync-data")
def sync_data(sync_service: SyncService = Depends(SyncService)):
    logger.info(
        "Sync requested",
        extra={"user_id": sync_service.current_user_id, "user_name": sync_service.current_user_name},
    )

    try:
        sync_service.sync_cards()
    except HTTPException:
        logger.exception(
            "Sync failed with HTTPException",
            extra={"user_id": sync_service.current_user_id, "user_name": sync_service.current_user_name},
        )
        raise
    except RuntimeError as exc:
        logger.exception(
            "Sync configuration error",
            extra={"user_id": sync_service.current_user_id, "user_name": sync_service.current_user_name},
        )
        raise HTTPException(status_code=400, detail=f"Sync configuration error: {exc}") from exc
    except Exception as exc:
        logger.exception(
            "Sync failed with unexpected error",
            extra={"user_id": sync_service.current_user_id, "user_name": sync_service.current_user_name},
        )
        raise HTTPException(status_code=503, detail=f"Sync failed: {exc}") from exc

    logger.info(
        "Sync completed",
        extra={"user_id": sync_service.current_user_id, "user_name": sync_service.current_user_name},
    )

    return JSONResponse({"status": "success", "detail": f"Data synced for user {sync_service.current_user_name}"})
