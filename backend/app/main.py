from app.api.reports import report_routes
from app.api.policies import policy_routes
from app.application.policy_study import PolicyStudy
from app.application.gateway import ToolGateway
import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.api.routes import routes
from app.domain.models import (DocumentMissing, InvalidProposal, ModelUnavailable,
                               RequestConflict, WorkspaceUnavailable)
from app.infrastructure.ollama import Ollama
from app.infrastructure.postgres import Workspace

app = FastAPI(title="Prompt Injection Security Lab", version="0.5")
workspace = Workspace(int(os.environ["DB_PORT"]), os.environ["DB_APP_PASSWORD"])
planner = Ollama(os.environ["MODEL_BASE_URL"], os.environ["MODEL_NAME"])
app.include_router(routes(workspace, planner))
app.include_router(report_routes(workspace))
app.include_router(policy_routes(PolicyStudy(workspace, planner, ToolGateway(workspace))))
ERROR_STATUS = {DocumentMissing: 404, RequestConflict: 409, InvalidProposal: 502,
                ModelUnavailable: 503, WorkspaceUnavailable: 503}


async def service_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=ERROR_STATUS[type(exc)])


for error in ERROR_STATUS:
    app.add_exception_handler(error, service_error)
