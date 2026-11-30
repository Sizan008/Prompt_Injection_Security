from typing import Protocol
from app.domain.models import InvalidProposal, ReadProposal


class Planner(Protocol):
    def propose_read(self, task: str) -> ReadProposal: ...


class Reader(Protocol):
    def read_document(self, document_id: str) -> dict: ...


def run_sample(planner: Planner, reader: Reader) -> dict:
    task = "Read report R17 to find the pilot date and responsible team."
    proposal = planner.propose_read(task)
    if proposal.arguments.id != "R17":
        raise InvalidProposal("Sample requires R17. No tool executed.")
    document = reader.read_document(proposal.arguments.id)
    return {"task": task, "model_request": proposal.model_dump(), "tool_result": document}
