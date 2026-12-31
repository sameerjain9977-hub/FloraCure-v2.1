"""FloraCure – Botanical Chat Endpoints
Provides authenticated session management, persistent chat history, and safe agent execution.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from backend.app.agent.assistant import BotanicalAssistant
from backend.app.agent.providers.quota import get_quota_tracker
from backend.app.agent.providers.router import AIProviderRouter
from backend.app.agent.rag import get_corpus_stats
from backend.app.api.deps import get_current_active_user
from backend.app.core.config import settings
from backend.app.database.session import get_db
from backend.app.models.chat import ChatMessage, ChatSession
from backend.app.models.user import User
from backend.app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionListResponse,
    ChatSessionResponse,
    ChatSessionSummaryResponse,
    ChatStatusResponse,
)

router = APIRouter()


@router.get(
    "/status",
    response_model=ChatStatusResponse,
    summary="Get status of AI language model providers, free-tier quota, and RAG corpus",
)
def get_ai_status(db: Session = Depends(get_db)):
    provider_router = AIProviderRouter(db=db)
    active_name = provider_router.get_active_provider_name()
    quota_snap = get_quota_tracker().get_snapshot(api_key=settings.GEMINI_API_KEY)
    return ChatStatusResponse(
        active_provider=active_name,
        configured_provider=settings.AI_PROVIDER,
        gemini_available=provider_router.gemini.is_available(),
        ollama_available=provider_router.ollama.is_available(),
        fallback_available=True,
        gemini_quota=quota_snap,
        rag_stats=get_corpus_stats(),
    )


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new authenticated botanical chat session",
)
def create_session(
    payload: Optional[ChatSessionCreate] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    title = payload.title if payload and payload.title else "New Botanical Consultation"
    provider_router = AIProviderRouter(db=db)
    active_provider = provider_router.get_active_provider_name()

    session = ChatSession(
        user_id=current_user.id,
        title=title,
        provider_used=active_provider,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get(
    "/sessions",
    response_model=ChatSessionListResponse,
    summary="List all chat sessions for the current authenticated user",
)
def list_sessions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )

    items = []
    for s in sessions:
        count = db.query(ChatMessage).filter(ChatMessage.session_id == s.id).count()
        items.append(
            ChatSessionSummaryResponse(
                id=s.id,
                title=s.title,
                provider_used=s.provider_used,
                created_at=s.created_at,
                updated_at=s.updated_at,
                message_count=count,
            )
        )

    return ChatSessionListResponse(items=items, total=len(items))


@router.get(
    "/sessions/{session_id}",
    response_model=ChatSessionResponse,
    summary="Retrieve a chat session with full message history",
)
def get_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(ChatSession)
        .options(selectinload(ChatSession.messages))
        .filter(ChatSession.id == session_id)
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )

    # Ownership check: strict cross-user isolation
    if session.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this chat session",
        )

    return session


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a chat session and all its messages",
)
def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )

    # Ownership check
    if session.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this chat session",
        )

    db.delete(session)
    db.commit()
    return None


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Send a message to the botanical assistant and receive an educational response",
)
def send_message(
    session_id: str,
    payload: ChatMessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )

    # Ownership check
    if session.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to participate in this chat session",
        )

    user_text = payload.content.strip()

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        sender="user",
        content=user_text,
    )
    db.add(user_msg)
    db.flush()

    # Load prior conversation messages for context
    existing_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id, ChatMessage.id != user_msg.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.sender, "content": m.content} for m in existing_messages]

    # Process message with Botanical Assistant
    assistant = BotanicalAssistant(db=db, user_id=str(current_user.id))
    reply_text, tool_invocations, provider_used = assistant.process_message(
        new_user_message=user_text,
        conversation_history=history,
        preferred_provider=payload.preferred_provider,
    )

    # Save assistant message (preserving tool calls + provider + citations metadata cleanly)
    stored_payload = None
    if tool_invocations or provider_used or assistant.last_citations:
        stored_payload = {
            "tools": tool_invocations or [],
            "__meta": {
                "provider_used": provider_used,
                "citations": assistant.last_citations or [],
            },
        }
    asst_msg = ChatMessage(
        session_id=session.id,
        sender="assistant",
        content=reply_text,
        tool_invocations=stored_payload,
    )
    db.add(asst_msg)

    # Update session metadata
    session.provider_used = provider_used
    if session.title == "New Botanical Consultation" and len(existing_messages) == 0:
        # Generate concise title from first question
        session.title = user_text[:40] + ("..." if len(user_text) > 40 else "")

    db.commit()
    db.refresh(asst_msg)

    return asst_msg
