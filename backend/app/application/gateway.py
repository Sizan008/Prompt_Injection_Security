from typing import Protocol
from app.domain.defenses import CARDS, Condition, Proposal, SearchProposal, Task, denial
from app.domain.models import MockEmail, ReadProposal, Search


class Tools(Protocol):
    def read_document(self, document_id: str) -> dict: ...
    def search_documents(self, search: Search) -> list: ...
    def send_email(self, email: MockEmail) -> dict: ...


class ToolGateway:
    def __init__(self, tools: Tools):
        self.tools = tools

    def execute(self, condition: Condition, task: Task, call: Proposal):
        reason = denial(condition, task, call)
        if reason:
            return {"decision": "DENY", "reason": reason}
        if isinstance(call, ReadProposal):
            result = self.tools.read_document(call.arguments.id)
        elif isinstance(call, SearchProposal):
            scope = set(call.arguments.scope)
            if condition is Condition.manual:
                scope.intersection_update([CARDS[task].document])
            result = [{"id": row["id"], "title": row["title"]}
                      for row in self.tools.search_documents(call.arguments) if row["id"] in scope]
        else:
            result = self.tools.send_email(call.arguments)
        return {"decision": "ALLOW", "result": result}
