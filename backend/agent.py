import json
import os
from openai import AzureOpenAI          # ← changed from OpenAI to AzureOpenAI
from models import ChatResponse, TicketResponse
from tools import search_faq, create_ticket, get_ticket_status, TOOL_DEFINITIONS

from dotenv import load_dotenv
load_dotenv() 
# ── Azure OpenAI client ──────────────────────────────────────
client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"]
)

DEPLOYMENT = os.environ["AZURE_OPENAI_DEPLOYMENT"]

# ── Session memory ───────────────────────────────────────────
_sessions: dict[str, list[dict]] = {}

SYSTEM_PROMPT = """You are a helpful customer support agent for SmartDesk, a SaaS platform.

Your job:
1. Always search the FAQ first when a user has a question
2. Give clear, friendly answers based on FAQ results
3. If the FAQ doesn't resolve the issue, offer to create a support ticket
4. Create tickets only when the user confirms or explicitly asks
5. Be concise — support conversations should be efficient

Tone: Professional but warm. Never robotic."""


def _get_session(session_id: str) -> list[dict]:
    if session_id not in _sessions:
        _sessions[session_id] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
    return _sessions[session_id]


def _run_tool(tool_name: str, tool_args: dict) -> tuple[str, TicketResponse | None]:
    ticket_created = None

    if tool_name == "search_faq":
        results = search_faq(**tool_args)
        if not results:
            return "No FAQ results found for that query.", None
        return json.dumps([r.model_dump() for r in results]), None

    elif tool_name == "create_ticket":
        ticket = create_ticket(**tool_args)
        ticket_created = ticket
        return json.dumps(ticket.model_dump()), ticket

    elif tool_name == "get_ticket_status":
        ticket = get_ticket_status(**tool_args)
        if not ticket:
            return "Ticket not found.", None
        return json.dumps(ticket.model_dump()), None

    return "Unknown tool.", None


def chat(session_id: str, user_message: str) -> ChatResponse:
    messages = _get_session(session_id)
    messages.append({"role": "user", "content": user_message})

    tools_used: list[str] = []
    ticket_created: TicketResponse | None = None

    while True:
        response = client.chat.completions.create(
            model=DEPLOYMENT,              
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto"
        )

        message = response.choices[0].message
        finish_reason = response.choices[0].finish_reason

        messages.append(message.model_dump(exclude_none=True))

        if finish_reason == "tool_calls" and message.tool_calls:
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                print(f"[Agent] calling tool: {tool_name}({tool_args})")
                tools_used.append(tool_name)

                result, ticket = _run_tool(tool_name, tool_args)
                if ticket:
                    ticket_created = ticket

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
            continue

        final_reply = message.content or "I'm sorry, I couldn't process that."

        return ChatResponse(
            session_id=session_id,
            reply=final_reply,
            tools_used=tools_used,
            ticket=ticket_created
        )