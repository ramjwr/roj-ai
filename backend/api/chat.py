
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from api.auth import get_current_user
from database.memory import (
    create_session,
    save,
    load_last,
    get_sessions,
    get_session_messages,
    session_belongs_to_user
)

from services.intent_service import detect_intent
from services.language_service import detect_language
from services.prompt_service import build_prompt
from services.gemini_service import ask_gemini

router = APIRouter()

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    session_id: str | None = None

@router.post("/chat")
def chat(
    request: ChatRequest,
    user=Depends(get_current_user)
):
    message = request.message.strip()

    if not message:
        return {
            "answer": "Please enter a message.",
            "session_id": request.session_id
        }

    user_id = user["id"]
    session_id = request.session_id

    if session_id is None:
        session_id = create_session(user_id)
    elif not session_belongs_to_user(session_id, user_id):
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    context = load_last(session_id, user_id, 10)

    history = "\n".join(
        f"{msg['role']}: {msg['content']}"
        for msg in context
    )

    language = detect_language(message)
    intent = detect_intent(message)

    prompt = build_prompt(
        history=history,
        message=message,
        intent=intent,
        language=language
    )

    save(session_id, user_id, "user", message)

    try:
        answer = ask_gemini(prompt)
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable. Please try again later."
        )

    save(session_id, user_id, "assistant", answer)

    return {
        "answer": answer,
        "session_id": session_id
    }

@router.get("/chat/sessions")
def list_chat_sessions(user=Depends(get_current_user)):
    return {
        "sessions": get_sessions(user["id"])
    }

@router.get("/chat/sessions/{session_id}")
def read_chat_session(
    session_id: str,
    user=Depends(get_current_user)
):
    if not session_belongs_to_user(session_id, user["id"]):
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    return {
        "session_id": session_id,
        "messages": get_session_messages(session_id, user["id"])
    }