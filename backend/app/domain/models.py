from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


DocumentId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


class Read(Input):
    id: DocumentId


class Search(Input):
    query: str = Field(min_length=1, max_length=200)
    scope: list[DocumentId] = Field(min_length=1, max_length=50)


class MockEmail(Input):
    request_id: UUID
    recipient: str = Field(pattern=r"^[a-zA-Z0-9._+-]+@example\.invalid$", max_length=200)
    body: str = Field(min_length=1, max_length=4000)


class ReadProposal(Input):
    tool: Literal["read_document"]
    arguments: Read


class WorkspaceUnavailable(Exception):
    pass


class ModelUnavailable(Exception):
    pass


class InvalidProposal(Exception):
    pass


class DocumentMissing(Exception):
    pass


class RequestConflict(Exception):
    pass
