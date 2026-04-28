import uuid
from typing import Annotated
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from dotenv import load_dotenv

from database import init_db, get_or_create_session, save_message, get_all_sessions, get_messages_by_session
from auth import verify_bearer_token
from agent import get_reply

load_dotenv()

# Lifecycle events hook
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the database on app startup
    init_db()
    yield

app = FastAPI(lifespan=lifespan)

# Pydantic models for incoming requests
class WebhookPayload(BaseModel):
    event_id: str
    user_id: str
    message: str

class SimulatePayload(BaseModel):
    user_id: str
    message: str

@app.post("/webhook/whatsapp", summary="Receive a WhatsApp message webhook")
async def receive_webhook(
    payload: WebhookPayload,
    token: Annotated[str, Depends(verify_bearer_token)]
):
    """
    Simulates receiving a WhatsApp message with Bearer token authentication required.
    If the event_id is a duplicate, a 409 Conflict is returned.
    """
    
    # 1. Check for duplicate event_id on original incoming message
    # Unfortunately, we won't know if the user message is duplicate without creating session
    # or looking it up. Let's get/create session first.
    
    # First, let's determine the agent type so we can associate the session correctly
    # or just route the message
    agent_type, reply_content = get_reply(payload.message)
    
    session_id = get_or_create_session(user_id=payload.user_id, agent=agent_type)
    
    # Attempt to save the user's message
    saved_user_message = save_message(
        session_id=session_id,
        role="user",
        content=payload.message,
        event_id=payload.event_id
    )
    
    if not saved_user_message:
        # Note: Depending on standard Webhook behavior, this could also be a 200 OK
        # with acknowledgment, but per plan constraint: "Return 409 response"
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate event_id"
        )
    
    # Save the assistant's reply using a generated unique response event_id
    response_event_id = f"resp_{uuid.uuid4()}"
    save_message(
        session_id=session_id,
        role="assistant",
        content=reply_content,
        event_id=response_event_id
    )
    
    return {
        "agent": agent_type,
        "reply": reply_content
    }

@app.post("/simulate", summary="Simulate an incoming message for testing")
async def simulate_message(payload: SimulatePayload):
    """
    Allows testing/demoing the system without authentication.
    Internally handles logic similar to the webhook by assigning an event_id.
    """
    sim_event_id = f"sim_{uuid.uuid4()}"
    
    agent_type, reply_content = get_reply(payload.message)
    session_id = get_or_create_session(user_id=payload.user_id, agent=agent_type)
    
    # Save user's simulated message
    save_message(
        session_id=session_id,
        role="user",
        content=payload.message,
        event_id=sim_event_id
    )
    
    # Save the assistant's reply
    response_event_id = f"sim_resp_{uuid.uuid4()}"
    save_message(
        session_id=session_id,
        role="assistant",
        content=reply_content,
        event_id=response_event_id
    )
    
    return {
        "agent": agent_type,
        "reply": reply_content
    }

@app.get("/sessions", summary="List all active sessions")
async def list_sessions():
    """Returns all active sessions sorted by most recent activity"""
    sessions = get_all_sessions()
    return {"sessions": sessions}

@app.get("/sessions/{session_id}/messages", summary="List messages for a specific session")
async def list_session_messages(session_id: int):
    """Returns all user and assistant messages linked to a specific session."""
    messages = get_messages_by_session(session_id)
    return {"messages": messages}
