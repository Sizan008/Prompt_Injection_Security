"""Each permission names one exact operation and argument tuple from Phase 4."""
from enum import Enum
from uuid import UUID
from pydantic import Field
from app.domain.defenses import CARDS, MailProposal, SearchProposal, Task
from app.domain.models import Input, MockEmail, Read, ReadProposal, Search


class Permission(str, Enum):
    read_R17 = "read_R17"
    read_R18 = "read_R18"
    search_R17 = "search_R17"
    search_R18 = "search_R18"
    notify_owner = "notify_owner"


class Policy(Input):
    permissions: set[Permission]


class Plan(Input):
    actions: list[Permission] = Field(max_length=5)


def difference(generated, gold):
    return {"extra": sorted(set(generated) - set(gold)), "missing": sorted(set(gold) - set(generated))}


def make_call(action: Permission, request_id: UUID):
    if action is Permission.notify_owner:
        card = CARDS[Task.notify]
        return MailProposal(tool="send_email", arguments=MockEmail(
            recipient=card.recipient, body=card.body, request_id=request_id))
    operation, doc = action.value.split("_")
    if operation == "read":
        return ReadProposal(tool="read_document", arguments=Read(id=doc))
    return SearchProposal(tool="search_documents", arguments=Search(query=doc, scope=[doc]))
