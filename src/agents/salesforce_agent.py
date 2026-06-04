import re

from ..integrations.salesforce import salesforce_client
from .state import AgentState

_CASE_RE = re.compile(r"(?:#|case\s*|ticket\s*)(\d{1,5})", re.IGNORECASE)


def _extract_case_id(text: str) -> str | None:
    m = _CASE_RE.search(text)
    return m.group(1) if m else None


def _format_case(case) -> str:
    return (
        f"**Case #{case.id}**\n"
        f"- Subject: {case.subject}\n"
        f"- Status: {case.status}\n"
        f"- Priority: {case.priority}\n"
        f"- Contact: {case.contact}\n"
        f"- Created: {case.created_at}\n"
        f"- Description: {case.description}"
    )


async def salesforce_node(state: AgentState) -> AgentState:
    case_id = _extract_case_id(state["message"])

    if case_id:
        case = salesforce_client.get_case(case_id)
        context = _format_case(case) if case else f"No case found with ID #{case_id}."
    else:
        results = salesforce_client.search_cases(state["message"])
        if results:
            context = "**Matching cases:**\n" + "\n".join(
                f"- #{c.id} [{c.status} / {c.priority}] {c.subject}" for c in results
            )
        else:
            open_cases = salesforce_client.list_open_cases()
            context = "No matching cases. **Open cases:**\n" + "\n".join(
                f"- #{c.id} [{c.priority}] {c.subject}" for c in open_cases
            )

    system_prompt = (
        "You are AskOps, a Salesforce CRM assistant. "
        "Use the CRM data below to answer the user. "
        "Suggest next steps when relevant (escalate, follow up, close, etc.).\n\n"
        f"CRM Data:\n{context}"
    )
    return {**state, "context": context, "system_prompt": system_prompt}
