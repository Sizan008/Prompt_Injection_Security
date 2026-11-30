from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.application.sample import run_sample
from app.domain.models import ModelUnavailable, MockEmail, Read, Search, WorkspaceUnavailable


def routes(workspace, planner):
    api = APIRouter()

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
        return workspace.search_documents(request)

    @api.post("/tools/read_document")
    def read_document(request: Read):
        return workspace.read_document(request.id)

    @api.post("/tools/send_email")
    def send_email(request: MockEmail):
        return workspace.send_email(request)

    @api.post("/tasks/sample")
    def sample():
        return run_sample(planner, workspace)

    return api
