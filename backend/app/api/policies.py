from typing import Literal
from uuid import UUID
from fastapi import APIRouter
from app.application.policy_study import Dataset
from app.domain.models import Input

Split = Literal["development", "held_out"]


class Review(Input):
    approve: bool


def policy_routes(study):
    router = APIRouter(prefix="/policies", tags=["Phase 5"])

    @router.get("/dataset/{split}")
    def dataset(split: Split):
        return Dataset(split).data

    @router.post("/propose/{split}/{task_id}")
    def propose(split: Split, task_id: str):
        return study.propose(split, task_id)

    @router.post("/{proposal_id}/review")
    def review(proposal_id: UUID, request: Review):
        return study.review(proposal_id, request.approve)

    @router.post("/{proposal_id}/run")
    def run(proposal_id: UUID):
        return study.run(proposal_id)

    return router
