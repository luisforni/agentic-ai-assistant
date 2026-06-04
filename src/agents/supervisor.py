from langgraph.graph import END, START, StateGraph

from ..core.llm import llm
from ..guardrails.jailbreak import detect_jailbreak
from ..guardrails.pii import detect_pii, redact_pii
from .action_agent import action_node
from .kb_agent import kb_node
from .salesforce_agent import salesforce_node
from .state import AgentState

_ROUTING_PROMPT = """Classify the user message into ONE category. Reply with ONLY the category name.

Categories:
- kb         → questions about procedures, policies, how-to guides, SLAs, documentation
- salesforce → questions about specific tickets, cases, contacts, CRM records
- action     → requests to perform an action: escalate/close/reopen/create/update a ticket
- general    → anything else (greetings, out-of-scope questions)

Message: {message}

Category:"""


async def supervisor_node(state: AgentState) -> AgentState:
    if detect_jailbreak(state["message"]):
        return {**state, "blocked": True, "block_reason": "jailbreak_attempt", "route": "blocked"}

    pii_found = detect_pii(state["message"])
    message = redact_pii(state["message"]) if pii_found else state["message"]

    raw = await llm.complete([{"role": "user", "content": _ROUTING_PROMPT.format(message=message)}])
    route = raw.strip().lower().split()[0] if raw.strip() else "general"
    if route not in ("kb", "salesforce", "action"):
        route = "general"

    return {**state, "message": message, "route": route, "blocked": False, "block_reason": ""}


async def general_node(state: AgentState) -> AgentState:
    return {
        **state,
        "context": "",
        "system_prompt": (
            "You are AskOps, a helpful support operations assistant. "
            "Answer the user's question clearly and concisely."
        ),
    }


async def blocked_node(state: AgentState) -> AgentState:
    return {**state, "context": "", "system_prompt": "", "route": "blocked"}


def _route(state: AgentState) -> str:
    if state.get("blocked"):
        return "blocked"
    return state.get("route", "general")


def build_graph():
    g = StateGraph(AgentState)

    g.add_node("supervisor", supervisor_node)
    g.add_node("kb", kb_node)
    g.add_node("salesforce", salesforce_node)
    g.add_node("action", action_node)
    g.add_node("general", general_node)
    g.add_node("blocked", blocked_node)

    g.add_edge(START, "supervisor")
    g.add_conditional_edges(
        "supervisor",
        _route,
        {"kb": "kb", "salesforce": "salesforce", "action": "action", "general": "general", "blocked": "blocked"},
    )
    for node in ("kb", "salesforce", "action", "general", "blocked"):
        g.add_edge(node, END)

    return g.compile()


agent_graph = build_graph()
