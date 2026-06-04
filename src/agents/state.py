from typing import TypedDict


class AgentState(TypedDict):
    message: str
    history: list[dict]
    route: str          # kb | salesforce | action | general | blocked
    context: str        # enriched context from the chosen agent
    system_prompt: str  # final system prompt for the LLM call
    blocked: bool
    block_reason: str
