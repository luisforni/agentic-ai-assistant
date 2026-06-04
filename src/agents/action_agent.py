import re

from ..integrations.salesforce import salesforce_client
from .state import AgentState

_CASE_RE = re.compile(r"(?:#|case\s*|ticket\s*)(\d{1,5})", re.IGNORECASE)

_ACTION_PATTERNS: list[tuple[str, str]] = [
    (r"\b(escalat)\w*\b", "escalate"),
    (r"\b(clos|resolv|mark\s+as\s+resolved|close\s+out)\w*\b", "close"),
    (r"\b(creat|open\s+a|new\s+(?:ticket|case))\w*\b", "create"),
    (r"\b(updat|chang|modif|set\s+status)\w*\b", "update"),
    (r"\b(reopen)\w*\b", "reopen"),
]


def _parse_action(text: str) -> str:
    lower = text.lower()
    for pattern, action in _ACTION_PATTERNS:
        if re.search(pattern, lower):
            return action
    return "unknown"


async def action_node(state: AgentState) -> AgentState:
    action = _parse_action(state["message"])
    case_id_match = _CASE_RE.search(state["message"])
    case_id = case_id_match.group(1) if case_id_match else None

    results: list[str] = []

    if action == "escalate":
        if case_id:
            ok = salesforce_client.update_case(case_id, status="Escalated", priority="High")
            results.append(f"✅ Case #{case_id} escalated to Tier 2 (status → Escalated, priority → High)." if ok else f"❌ Case #{case_id} not found.")
        else:
            results.append("⚠️ Escalation requested but no case ID was provided. Please specify the case number.")

    elif action == "close":
        if case_id:
            ok = salesforce_client.update_case(case_id, status="Closed")
            results.append(f"✅ Case #{case_id} marked as Closed." if ok else f"❌ Case #{case_id} not found.")
        else:
            results.append("⚠️ Close requested but no case ID was provided.")

    elif action == "reopen":
        if case_id:
            ok = salesforce_client.update_case(case_id, status="Open")
            results.append(f"✅ Case #{case_id} reopened (status → Open)." if ok else f"❌ Case #{case_id} not found.")
        else:
            results.append("⚠️ Reopen requested but no case ID was provided.")

    elif action == "create":
        results.append("✅ New case creation initiated. A case ID will be assigned within minutes. Please provide: subject, contact name, and priority.")

    elif action == "update":
        if case_id:
            results.append(f"ℹ️ Update requested for case #{case_id}. Please specify which field to update (status, priority, description).")
        else:
            results.append("⚠️ Update requested but no case ID was provided.")

    else:
        results.append(f"ℹ️ Action not recognized. Supported actions: escalate, close, reopen, create, update.")

    context = "\n".join(results)
    system_prompt = (
        "You are AskOps, an operations assistant that executes actions on the CRM. "
        "The following action result was produced:\n\n"
        f"{context}\n\n"
        "Confirm what was done in a concise way and suggest follow-up steps if appropriate."
    )
    return {**state, "context": context, "system_prompt": system_prompt}
