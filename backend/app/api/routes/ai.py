import json
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, get_optional_current_user
from app.db.database import get_db
from app.models.models import (
    AIChatMessage,
    AIChatSession,
    ProfileDraft,
    User,
)
from app.schemas.schemas import (
    AIChatRequest,
    AIChatResponse,
    AIConversationCreate,
    AIConversationDetail,
    AIConversationSummary,
    AIMessageResponse,
    AIProfileBuilderRequest,
    AIProfileBuilderResponse,
    ProfileDraftResponse,
    ProfileDraftUpsert,
    UserProfileUpdate,
)
from app.services.ai_service import AIService
from app.services.ollama_service import (
    OllamaServiceError,
    check_ollama_health,
    get_ollama_base_url,
    get_ollama_model,
    list_ollama_models,
    run_ollama_chat,
    stream_ollama_chat,
)
from app.services.speech_service import SpeechService

router = APIRouter(prefix="/ai", tags=["Local Ollama AI Assistant & Voice"])
profile_builder_router = APIRouter(prefix="/profile-builder", tags=["Voice Profile Builder"])


def _safe_json_loads(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _check_admin_profile_guard(role: str, current_user: Optional[User]) -> None:
    if (role or "").upper() == "ADMIN" and (not current_user or current_user.role != "ADMIN"):
        raise HTTPException(
            status_code=403,
            detail="Administrator voice onboarding requires an authenticated Administrator session.",
        )


# ----------------- LOCAL OLLAMA HEALTH, MODELS & LANGUAGES -----------------
@router.get("/health")
async def get_local_ai_health():
    """Health check endpoint verifying local Ollama connection and configured model availability."""
    return await check_ollama_health()


@router.get("/models")
async def get_local_ai_models():
    """List installed local Ollama models and report active configured model readiness."""
    return await list_ollama_models()


@router.get("/status")
async def get_ai_engine_status():
    health = await check_ollama_health()
    return {
        "provider": "ollama",
        "status": health["status"],
        "healthy": health["healthy"],
        "base_url": health["base_url"],
        "model": health["model"],
        "model_installed": health["model_installed"],
        "installed_models": health["installed_models"],
        "message": health["message"],
        "supported_languages": SpeechService.get_supported_languages(),
    }


@router.get("/languages")
def get_supported_languages():
    return {
        "languages": SpeechService.get_supported_languages(),
        "total_supported": len(SpeechService.get_supported_languages()),
    }


# ----------------- LOCAL OLLAMA CHAT & STREAMING -----------------
@router.post("/chat", response_model=AIChatResponse)
async def chat_with_assistant(
    req: AIChatRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lang = req.language or (current_user.preferred_language if current_user else "en")
    try:
        return await AIService.process_chat(
            db=db,
            user=current_user,
            query=req.message,
            session_id=req.session_id,
            language=lang,
            confirm_action=bool(req.confirm_action),
            confirmed_tool_call=req.confirmed_tool_call,
        )
    except OllamaServiceError as exc:
        raise HTTPException(status_code=503 if exc.retryable else 400, detail=exc.message) from exc


@router.post("/chat/stream")
async def stream_chat_with_assistant(
    req: AIChatRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lang = req.language or (current_user.preferred_language if current_user else "en")

    async def event_generator():
        async for ev in stream_ollama_chat(
            db=db,
            user=current_user,
            query=req.message,
            session_id=req.session_id,
            language=lang,
            persist_user_message=True,
        ):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ----------------- CONVERSATION HISTORY MANAGEMENT -----------------
@router.get("/conversations", response_model=List[AIConversationSummary])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(AIChatSession)
        .filter(AIChatSession.user_id == current_user.id)
        .order_by(desc(AIChatSession.updated_at))
        .all()
    )
    return [
        AIConversationSummary(
            id=s.id,
            title=s.title,
            role_context=s.role_context,
            language=s.language,
            model_name=s.model_name,
            message_count=len(s.messages),
            last_message_preview=(s.messages[-1].message[:90] if s.messages else ""),
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in sessions
    ]


@router.post("/conversations", response_model=AIConversationSummary)
def create_conversation(
    req: AIConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = AIChatSession(
        user_id=current_user.id,
        title=req.title or "New AgriConnect Conversation",
        role_context=current_user.role,
        language=req.language or current_user.preferred_language or "en",
        model_name=get_ollama_model(),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return AIConversationSummary(
        id=sess.id,
        title=sess.title,
        role_context=sess.role_context,
        language=sess.language,
        model_name=sess.model_name,
        message_count=0,
        last_message_preview="",
        created_at=sess.created_at,
        updated_at=sess.updated_at,
    )


@router.get("/conversations/{session_id}", response_model=AIConversationDetail)
def get_conversation_detail(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(AIChatSession)
        .filter(AIChatSession.id == session_id, AIChatSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = [
        AIMessageResponse(
            id=m.id,
            session_id=m.session_id,
            sender=m.sender,
            message=m.message,
            language=m.language,
            is_demo_fallback=False,
            provider=m.provider or "ollama",
            model_name=m.model_name,
            status=m.status or "COMPLETED",
            error_message=m.error_message,
            sources=_safe_json_loads(m.sources_json, []),
            tool_calls=_safe_json_loads(m.tool_calls_json, []),
            prompt_tokens=m.prompt_tokens or 0,
            output_tokens=m.output_tokens or 0,
            total_tokens=m.total_tokens or 0,
            created_at=m.created_at,
        )
        for m in sess.messages
    ]
    return AIConversationDetail(
        id=sess.id,
        title=sess.title,
        role_context=sess.role_context,
        language=sess.language,
        model_name=sess.model_name,
        messages=msgs,
        created_at=sess.created_at,
        updated_at=sess.updated_at,
    )


@router.post("/conversations/{session_id}/clear")
def clear_conversation_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(AIChatSession)
        .filter(AIChatSession.id == session_id, AIChatSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.query(AIChatMessage).filter(AIChatMessage.session_id == sess.id).delete()
    db.commit()
    return {"success": True, "cleared_session_id": session_id}


@router.delete("/conversations/{session_id}")
def delete_conversation(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(AIChatSession)
        .filter(AIChatSession.id == session_id, AIChatSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(sess)
    db.commit()
    return {"success": True, "deleted_id": session_id}


@router.post("/conversations/{session_id}/regenerate", response_model=AIChatResponse)
async def regenerate_last_response(
    session_id: int,
    language: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(AIChatSession)
        .filter(AIChatSession.id == session_id, AIChatSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = (
        db.query(AIChatMessage)
        .filter(AIChatMessage.session_id == sess.id)
        .order_by(AIChatMessage.created_at.asc(), AIChatMessage.id.asc())
        .all()
    )
    last_user_msg = next((m for m in reversed(msgs) if m.sender == "user"), None)
    if not last_user_msg:
        raise HTTPException(status_code=400, detail="No user message found in conversation to regenerate")

    for m in reversed(msgs):
        if m.id > last_user_msg.id:
            db.delete(m)
    db.commit()

    return await run_ollama_chat(
        db=db,
        user=current_user,
        query=last_user_msg.message,
        session_id=sess.id,
        language=language or sess.language or current_user.preferred_language or "en",
        persist_user_message=False,
    )


# ----------------- VOICE PROFILE BUILDER -----------------
@router.post("/profile-builder", response_model=AIProfileBuilderResponse)
async def ai_profile_builder(
    req: AIProfileBuilderRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    _check_admin_profile_guard(req.role, current_user)
    return await AIService.process_profile_builder(req, caller_user=current_user, db=db)


@router.get("/profile-builder/schema/{role}")
def get_role_profile_schema(role: str):
    return AIService.get_role_schema(role)


@router.post("/profile-draft", response_model=ProfileDraftResponse)
@router.put("/profile-draft", response_model=ProfileDraftResponse)
def upsert_profile_draft(
    req: ProfileDraftUpsert,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    _check_admin_profile_guard(req.role, current_user)
    draft = None
    if current_user:
        draft = (
            db.query(ProfileDraft)
            .filter(ProfileDraft.user_id == current_user.id, ProfileDraft.status == "DRAFT")
            .order_by(ProfileDraft.updated_at.desc())
            .first()
        )
    elif req.draft_token:
        draft = (
            db.query(ProfileDraft)
            .filter(ProfileDraft.draft_token == req.draft_token, ProfileDraft.status == "DRAFT")
            .first()
        )

    if not draft:
        draft = ProfileDraft(
            user_id=current_user.id if current_user else None,
            draft_token=req.draft_token,
            role=req.role.upper(),
            draft_data_json=json.dumps(req.draft_data),
            conversation_json=json.dumps(req.conversation),
            status="DRAFT",
        )
        db.add(draft)
    else:
        draft.role = req.role.upper()
        draft.draft_data_json = json.dumps(req.draft_data)
        draft.conversation_json = json.dumps(req.conversation)

    db.commit()
    db.refresh(draft)

    return ProfileDraftResponse(
        id=draft.id,
        user_id=draft.user_id,
        draft_token=draft.draft_token,
        role=draft.role,
        draft_data=json.loads(draft.draft_data_json),
        conversation=json.loads(draft.conversation_json),
        status=draft.status,
        updated_at=draft.updated_at,
    )


@router.get("/profile-draft", response_model=ProfileDraftResponse)
def get_profile_draft(
    draft_token: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    draft = None
    if current_user:
        draft = (
            db.query(ProfileDraft)
            .filter(ProfileDraft.user_id == current_user.id, ProfileDraft.status == "DRAFT")
            .order_by(ProfileDraft.updated_at.desc())
            .first()
        )
    elif draft_token:
        draft = (
            db.query(ProfileDraft)
            .filter(ProfileDraft.draft_token == draft_token, ProfileDraft.status == "DRAFT")
            .first()
        )
    if not draft:
        raise HTTPException(status_code=404, detail="No active profile draft found")
    return ProfileDraftResponse(
        id=draft.id,
        user_id=draft.user_id,
        draft_token=draft.draft_token,
        role=draft.role,
        draft_data=json.loads(draft.draft_data_json),
        conversation=json.loads(draft.conversation_json),
        status=draft.status,
        updated_at=draft.updated_at,
    )


@router.delete("/profile-draft")
def discard_profile_draft(
    draft_token: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    if current_user:
        drafts = db.query(ProfileDraft).filter(
            ProfileDraft.user_id == current_user.id, ProfileDraft.status == "DRAFT"
        ).all()
    elif draft_token:
        drafts = db.query(ProfileDraft).filter(
            ProfileDraft.draft_token == draft_token, ProfileDraft.status == "DRAFT"
        ).all()
    else:
        drafts = []

    for d in drafts:
        d.status = "DISCARDED"
    db.commit()
    return {"success": True}


@profile_builder_router.post("/start", response_model=AIProfileBuilderResponse)
async def start_profile_builder_session(
    req: AIProfileBuilderRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    import uuid

    _check_admin_profile_guard(req.role, current_user)
    resp = await AIService.process_profile_builder(req, caller_user=current_user, db=db)

    draft = ProfileDraft(
        user_id=current_user.id if current_user else None,
        draft_token=req.draft_token or f"pb_{current_user.id if current_user else uuid.uuid4().hex[:12]}",
        role=req.role.upper(),
        draft_data_json=json.dumps(resp["updated_profile"]),
        conversation_json=json.dumps([{"sender": "assistant", "text": resp["reply"]}]),
        status="DRAFT",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    resp["draft_id"] = draft.id
    return resp


@profile_builder_router.post("/message", response_model=AIProfileBuilderResponse)
async def send_profile_builder_message(
    req: AIProfileBuilderRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    _check_admin_profile_guard(req.role, current_user)
    resp = await AIService.process_profile_builder(req, caller_user=current_user, db=db)
    if current_user or req.draft_token:
        draft_q = db.query(ProfileDraft).filter(ProfileDraft.status == "DRAFT")
        if current_user:
            draft = draft_q.filter(ProfileDraft.user_id == current_user.id).order_by(desc(ProfileDraft.updated_at)).first()
        else:
            draft = draft_q.filter(ProfileDraft.draft_token == req.draft_token).order_by(desc(ProfileDraft.updated_at)).first()
        if draft:
            draft.draft_data_json = json.dumps(resp["updated_profile"])
            conv = _safe_json_loads(draft.conversation_json, [])
            if req.user_input:
                conv.append({"sender": "user", "text": req.user_input})
            conv.append({"sender": "assistant", "text": resp["reply"]})
            draft.conversation_json = json.dumps(conv[-40:])
            db.commit()
            resp["draft_id"] = draft.id
    return resp


@profile_builder_router.get("/{draft_id}", response_model=ProfileDraftResponse)
def get_profile_builder_draft_by_id(
    draft_id: int,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    draft = db.query(ProfileDraft).filter(ProfileDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Profile draft not found")
    if draft.user_id and (not current_user or (current_user.id != draft.user_id and current_user.role != "ADMIN")):
        raise HTTPException(status_code=403, detail="Unauthorized draft access")
    return ProfileDraftResponse(
        id=draft.id,
        user_id=draft.user_id,
        draft_token=draft.draft_token,
        role=draft.role,
        draft_data=_safe_json_loads(draft.draft_data_json, {}),
        conversation=_safe_json_loads(draft.conversation_json, []),
        status=draft.status,
        updated_at=draft.updated_at,
    )


@profile_builder_router.post("/{draft_id}/confirm")
def confirm_profile_builder_draft(
    draft_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = db.query(ProfileDraft).filter(ProfileDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Profile draft not found")
    if draft.user_id and draft.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the draft owner can confirm this profile")

    from app.api.routes.auth import update_current_profile

    draft_data = _safe_json_loads(draft.draft_data_json, {})
    allowed = AIService.ALLOWED_FIELDS_BY_ROLE.get(current_user.role, set())
    sanitized = {k: v for k, v in draft_data.items() if k in allowed and v is not None}

    updated_user = update_current_profile(
        update_data=UserProfileUpdate(**sanitized),
        current_user=current_user,
        db=db,
    )
    draft.status = "CONFIRMED"
    db.commit()
    return {
        "success": True,
        "draft_id": draft.id,
        "role": updated_user.role,
        "message": f"{updated_user.role.title()} profile confirmed and saved.",
    }
