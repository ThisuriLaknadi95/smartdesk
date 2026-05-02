# main.py
# FastAPI entry point — defines all HTTP routes
# Run with: uvicorn main:app --reload

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from models import ChatRequest, ChatResponse, TicketResponse
from agent import chat
from tools import get_ticket_status

load_dotenv()

app = FastAPI(
    title="SmartDesk AI Support API",
    description="AI-powered customer support agent with FAQ search and ticket creation",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    """Health check — useful for deployment monitoring"""
    return {"status": "ok", "service": "smartdesk-api"}


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(body: ChatRequest):
    """
    Main chat endpoint.
    Accepts a message + session_id, returns the AI reply.
    session_id keeps conversation history across multiple messages.
    """
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    result = chat(
        session_id=body.session_id,
        user_message=body.message
    )
    return result


@app.get("/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: str):
    """Look up a ticket directly by ID"""
    ticket = get_ticket_status(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return ticket


@app.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """Clear conversation history for a session"""
    from agent import _sessions
    if session_id in _sessions:
        del _sessions[session_id]
    return {"cleared": True, "session_id": session_id}