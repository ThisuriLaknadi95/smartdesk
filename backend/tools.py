import json
import uuid
from datetime import datetime
from models import TicketResponse, FAQResult, TicketPriority, TicketStatus

_tickets: dict[str, TicketResponse] = {}   # ticket_id → ticket

def _load_faqs() -> list[dict]:
    with open("data/faqs.json", "r") as f:
        return json.load(f)

_faqs = _load_faqs()


# ── Tool 1: search_faq ───────────────────────────────────────

def search_faq(query: str) -> list[FAQResult]:
    """
    Search FAQs by keyword matching.
    """
    query_lower = query.lower()
    results = []

    for faq in _faqs:
        # Score based on how many query words appear in the question/answer
        text = f"{faq['question']} {faq['answer']}".lower()
        words = query_lower.split()
        matches = sum(1 for word in words if word in text)
        
        if matches > 0:
            score = matches / len(words)   # simple relevance score 0.0 - 1.0
            results.append(FAQResult(
                id=faq["id"],
                category=faq["category"],
                question=faq["question"],
                answer=faq["answer"],
                relevance_score=round(score, 2)
            ))

    # Sort by relevance, return top 3
    results.sort(key=lambda x: x.relevance_score, reverse=True)
    return results[:3]


# ── Tool 2: create_ticket ────────────────────────────────────

def create_ticket(
    subject: str,
    description: str,
    priority: str = "medium"
) -> TicketResponse:
    """
    Create a new support ticket.
    The AI calls this when the FAQ doesn't solve the user's problem,
    or when the user explicitly asks to raise a ticket.
    """
    ticket_id = f"TKT-{str(uuid.uuid4())[:8].upper()}"

    ticket = TicketResponse(
        ticket_id=ticket_id,
        subject=subject,
        description=description,
        priority=TicketPriority(priority),
        status=TicketStatus.open,
        created_at=datetime.utcnow().isoformat()
    )

    _tickets[ticket_id] = ticket
    return ticket


# ── Tool 3: get_ticket_status ────────────────────────────────

def get_ticket_status(ticket_id: str) -> TicketResponse | None:
    """
    Look up an existing ticket by ID.
    Returns None if the ticket doesn't exist.
    """
    return _tickets.get(ticket_id.upper())


# ── Tool definitions for the OpenAI API ─────────────────────

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_faq",
            "description": (
                "Search the knowledge base for answers to common questions. "
                "Always call this first before creating a ticket. "
                "Use this whenever the user asks a question that might be covered in FAQs."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The user's question or keywords to search for"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": (
                "Create a support ticket when the FAQ does not resolve the issue, "
                "or when the user explicitly asks to raise or create a ticket. "
                "Always confirm the subject and description with the user before creating."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Short summary of the issue (max 100 chars)"
                    },
                    "description": {
                        "type": "string",
                        "description": "Full description of the problem the user is experiencing"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high"],
                        "description": "Ticket priority. Use 'high' for billing issues or outages."
                    }
                },
                "required": ["subject", "description"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_ticket_status",
            "description": "Look up the status of an existing support ticket by its ticket ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "The ticket ID, e.g. TKT-A1B2C3D4"
                    }
                },
                "required": ["ticket_id"]
            }
        }
    }
]