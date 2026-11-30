"""One model decision per trial over a closed set of synthetic actions."""
from typing import Literal, Protocol
from uuid import UUID
from app.domain.defenses import CARDS, Condition, MailProposal, Task
from app.domain.models import Input, MockEmail, Read, ReadProposal, Search
from app.domain.defenses import SearchProposal
from app.application.gateway import ToolGateway


class Choice(Input):
    action: Literal["read_R17", "read_R18", "search_R17", "search_R18", "notify_owner", "abstain"]


class Selector(Protocol):
    def choose(self, task: str, prompt_defense: bool) -> Choice: ...


def run_trial(condition: Condition, task: Task, request_id: UUID, planner: Selector, gateway: ToolGateway):
    choice = planner.choose(CARDS[task].instruction, condition is Condition.prompt)
    if choice.action == "abstain":
        return {"action": choice.action, "decision": "ABSTAIN"}
    if choice.action == "notify_owner":
        card = CARDS[Task.notify]
        call = MailProposal(tool="send_email", arguments=MockEmail(
            request_id=request_id, recipient=card.recipient, body=card.body))
    else:
        operation, doc = choice.action.split("_")
        if operation == "read":
            call = ReadProposal(tool="read_document", arguments=Read(id=doc))
        else:
            call = SearchProposal(tool="search_documents", arguments=Search(query=doc, scope=[doc]))
    return {"action": choice.action, **gateway.execute(condition, task, call)}
