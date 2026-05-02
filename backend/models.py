from pydantic import BaseModel
from typing import Optional
from enum import Enum


class TicketPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TicketStatus(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"

class ChatRequest(BaseModel):
    """Body for POST /chat"""
    message: str
    session_id: str                      # tracks conversation history

class TicketResponse(BaseModel):
    """Shape of a support ticket"""
    ticket_id: str
    subject: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    created_at: str


class FAQResult(BaseModel):
    """A single FAQ match"""
    id: str
    category: str
    question: str
    answer: str
    relevance_score: float        # how closely it matched


class ChatResponse(BaseModel):
    """Final response from POST /chat"""
    session_id: str
    reply: str
    tools_used: list[str]                    
    ticket: Optional[TicketResponse] = None 