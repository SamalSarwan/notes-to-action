from typing import Literal

from pydantic import BaseModel

Confidence = Literal["high", "medium", "low"]


class ActionItem(BaseModel):
    task: str
    owner: str
    deadline: str | None
    confidence: Confidence


class ExtractRequest(BaseModel):
    notes: str


class ExtractResponse(BaseModel):
    meeting_title: str
    items: list[ActionItem]
