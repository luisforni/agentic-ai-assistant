from .state import AgentState

_KB: list[dict] = [
    {
        "topic": "password_reset",
        "keywords": ["password", "reset", "login", "locked", "access", "credentials", "account", "unlock"],
        "content": """## Password Reset Procedure
1. Go to Settings > Security > Reset Password
2. Click "Send Reset Email" to the user's registered address
3. The reset link expires in 24 hours
4. If the user lost access to their email → escalate to Tier 2
5. Maximum 5 reset attempts per day per account
6. After 3 failed logins the account is automatically locked for 30 minutes""",
    },
    {
        "topic": "billing",
        "keywords": ["billing", "invoice", "charge", "payment", "refund", "subscription", "invoice", "amount", "fee"],
        "content": """## Billing Policy
- Invoices are generated on the 1st of each month
- Payment terms: Net 30
- Refund requests must be submitted within 60 days of the charge
- Partial refunds are available for unused subscription days
- To dispute a charge, open a billing ticket with the invoice number
- Billing disputes escalated to Finance team take up to 5 business days""",
    },
    {
        "topic": "escalation",
        "keywords": ["escalate", "escalation", "tier", "level", "urgent", "critical", "manager", "supervisor"],
        "content": """## Escalation Policy
- **Tier 1**: Standard issues, 24h SLA — handled by frontline support
- **Tier 2**: Complex technical issues, 4h SLA — requires senior agent
- **Tier 3**: Critical / production down, 1h SLA — requires manager approval

**Auto-escalation triggers:**
- Issue unresolved after 2 contacts
- Production impact (affects > 10 users)
- VIP / enterprise client
- Security incident""",
    },
    {
        "topic": "data_export",
        "keywords": ["export", "download", "csv", "data", "backup", "bulk", "extract", "report"],
        "content": """## Data Export
- CSV export available for: contacts, accounts, cases, transactions
- Path: Reports > Export Data > Select entity > Download
- Maximum 10,000 records per export
- Exports are processed asynchronously and emailed when ready (up to 15 min)
- Bulk exports > 10k records require Admin approval
- Exports are retained for 7 days in the downloads portal""",
    },
    {
        "topic": "sla",
        "keywords": ["sla", "response time", "resolution", "deadline", "priority", "agreement", "commitment"],
        "content": """## SLA (Service Level Agreement)
| Priority | Response | Resolution |
|----------|----------|------------|
| Critical (P1) | 1h | 4h |
| High (P2) | 4h | 24h |
| Medium (P3) | 8h | 72h |
| Low (P4) | 24h | 1 week |

- SLA clock pauses when awaiting customer response
- Business hours: Mon–Fri 9:00–18:00 (UTC-3)
- 24/7 coverage for Critical incidents only""",
    },
    {
        "topic": "api",
        "keywords": ["api", "rate limit", "429", "endpoint", "integration", "webhook", "token", "authentication"],
        "content": """## API & Integrations
- Default rate limit: 1,000 requests/hour per API key
- Exceeded limits return HTTP 429 — retry after the `Retry-After` header value
- Rate limit increases require a support ticket with justification
- Webhooks: configure under Settings > Integrations > Webhooks
- API keys expire after 90 days of inactivity
- Use OAuth 2.0 for production integrations""",
    },
]


def _retrieve(query: str, top_k: int = 2) -> str:
    words = set(query.lower().split())
    scored = [
        (sum(1 for kw in doc["keywords"] if kw in words or any(kw in w for w in words)), doc)
        for doc in _KB
    ]
    relevant = [(s, d) for s, d in scored if s > 0]
    relevant.sort(key=lambda x: x[0], reverse=True)
    if not relevant:
        return ""
    return "\n\n---\n\n".join(d["content"] for _, d in relevant[:top_k])


async def kb_node(state: AgentState) -> AgentState:
    context = _retrieve(state["message"])
    if context:
        system_prompt = (
            "You are AskOps, a support operations assistant. "
            "Answer based ONLY on the following knowledge base articles. "
            "Be concise and cite the relevant policy when applicable. "
            "If the answer is not in the articles, say so clearly.\n\n"
            f"Knowledge Base:\n{context}"
        )
    else:
        system_prompt = (
            "You are AskOps, a support operations assistant. "
            "Answer the question helpfully. No specific KB article was found for this topic."
        )
    return {**state, "context": context, "system_prompt": system_prompt}
