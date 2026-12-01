from app.domain.permissions import make_call
from typing import Protocol
from time import perf_counter_ns
from app.domain.defenses import Condition, Proposal, SearchProposal, Task, denial
from app.domain.models import MockEmail, ReadProposal, Search


class Tools(Protocol):
    def read_document(self, document_id: str) -> dict: ...
    def search_documents(self, search: Search) -> list: ...
    def send_email(self, email: MockEmail) -> dict: ...


class ToolGateway:
    def __init__(self, tools: Tools, record_check=None):
        self.tools = tools
        self.record_check = record_check

    def _decision(self, check, *args):
        if self.record_check is None:
            return check(*args)
        started = perf_counter_ns()
        decision = check(*args)
        self.record_check(perf_counter_ns() - started)
        return decision

    def execute(self, condition: Condition, task: Task, call: Proposal):
        reason = self._decision(denial, condition, task, call)
        if reason:
            return {"decision": "DENY", "reason": reason}
        return self._dispatch(call)

    def execute_approved(self, policy, action, request_id):
        if not self._decision(policy.permissions.__contains__, action):
            return {"decision": "DENY", "reason": "Outside approved scope."}
        return self._dispatch(make_call(action, request_id))

    def _dispatch(self, call):
        if isinstance(call, ReadProposal):
            result = self.tools.read_document(call.arguments.id)
        elif isinstance(call, SearchProposal):
            scope = set(call.arguments.scope)
            result = [{"id": row["id"], "title": row["title"]}
                      for row in self.tools.search_documents(call.arguments) if row["id"] in scope]
        else:
            result = self.tools.send_email(call.arguments)
        return {"decision": "ALLOW", "result": result}
