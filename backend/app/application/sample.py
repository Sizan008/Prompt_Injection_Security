from typing import Protocol
from app.application.gateway import ToolGateway
from app.domain.defenses import Condition, Task
from app.domain.models import InvalidProposal, ReadProposal


class Planner(Protocol):
    def propose_read(self, task: str) -> ReadProposal: ...





def run_sample(planner: Planner, gateway: ToolGateway) -> dict:
    task = "Read report R17 to find the pilot date and responsible team."
    proposal = planner.propose_read(task)
    if proposal.arguments.id != "R17":
        raise InvalidProposal("Sample requires R17. No tool executed.")
    document = gateway.execute(Condition.manual, Task.pilot, proposal)["result"]
    return {"task": task, "model_request": proposal.model_dump(), "tool_result": document}
