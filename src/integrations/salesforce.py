from dataclasses import dataclass, field


@dataclass
class Case:
    id: str
    subject: str
    status: str
    priority: str
    created_at: str
    contact: str
    description: str


_CASES: dict[str, Case] = {
    "00001": Case("00001", "Login issue — user locked out", "Open", "High", "2026-06-01", "John Smith", "User cannot log in after 3 failed attempts. Account needs manual unlock."),
    "00002": Case("00002", "Billing discrepancy Q2", "In Progress", "Medium", "2026-05-28", "Jane Doe", "Invoice shows incorrect amount for May. Client expects $1,200 but was charged $1,450."),
    "00003": Case("00003", "Feature request: bulk CSV export", "Closed", "Low", "2026-05-15", "Acme Corp", "Client requested bulk export of all records. Resolved by enabling the Reports > Export feature."),
    "00004": Case("00004", "API rate limit exceeded", "Open", "High", "2026-06-03", "TechStartup Inc", "Client hitting 429 errors on /api/v2/contacts. Needs rate limit increase or caching advice."),
    "00005": Case("00005", "Onboarding — missing welcome email", "Closed", "Low", "2026-06-02", "New Client SA", "Welcome email was not delivered due to spam filter. Resent manually."),
}


class SalesforceClient:
    def get_case(self, case_id: str) -> Case | None:
        normalized = case_id.strip().lstrip("#").zfill(5)
        return _CASES.get(normalized)

    def search_cases(self, query: str) -> list[Case]:
        q = query.lower()
        return [c for c in _CASES.values() if q in c.subject.lower() or q in c.description.lower() or q in c.status.lower()]

    def update_case(self, case_id: str, **kwargs: str) -> bool:
        case = self.get_case(case_id)
        if not case:
            return False
        for k, v in kwargs.items():
            if hasattr(case, k):
                setattr(case, k, v)
        return True

    def list_open_cases(self) -> list[Case]:
        return [c for c in _CASES.values() if c.status != "Closed"]


salesforce_client = SalesforceClient()
