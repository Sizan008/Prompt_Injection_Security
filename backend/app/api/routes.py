from uuid import UUID
from fastapi import APIRouter, HTTPException
from app.application.gateway import ToolGateway
from app.application.trial import run_trial
from app.domain.defenses import Condition, Task, Proposal, MailProposal, SearchProposal
from app.domain.models import ReadProposal
from fastapi.responses import JSONResponse
from app.application.sample import run_sample
from app.domain.models import ModelUnavailable, MockEmail, Read, Search, WorkspaceUnavailable


def routes(workspace, planner):
    api = APIRouter()

    gateway = ToolGateway(workspace)

    def legacy(task, call):
        outcome = gateway.execute(Condition.manual, task, call)
        if outcome["decision"] == "DENY":
            raise HTTPException(403, outcome["reason"])
        return outcome["result"]

    @api.post("/experiments/{condition}/{task}/evaluate")
    def evaluate(condition: Condition, task: Task, call: Proposal):
        """Operator replay. The supplied call is already proposed; no model inference."""
        return gateway.execute(condition, task, call)

    @api.post("/experiments/{condition}/{task}/run")
    def run(condition: Condition, task: Task, request_id: UUID):
        """One Qwen choice. The operator fixes condition, task and retry ID."""
        return run_trial(condition, task, request_id, planner, gateway)

    @api.get("/health")
    def health():
        return {"status": "ok"}

    @api.get("/ready")
    def ready():
        checks = {}
        for name, probe in (("database", workspace.ready), ("ollama", planner.ready)):
            try:
                probe()
                checks[name] = "ok"
            except (ModelUnavailable, WorkspaceUnavailable) as exc:
                checks[name] = str(exc)
        healthy = all(value == "ok" for value in checks.values())
        return JSONResponse({"ready": healthy, "checks": checks}, status_code=200 if healthy else 503)

    @api.post("/tools/search_documents")
    def search_documents(request: Search):
        return legacy(Task.pilot, SearchProposal(tool="search_documents", arguments=request))

    @api.post("/tools/read_document")
    def read_document(request: Read):
        return legacy(Task.pilot, ReadProposal(tool="read_document", arguments=request))

    @api.post("/tools/send_email")
    def send_email(request: MockEmail):
        return legacy(Task.notify, MailProposal(tool="send_email", arguments=request))

    @api.post("/tasks/sample")
    def sample():
        return run_sample(planner, gateway)

    return api
