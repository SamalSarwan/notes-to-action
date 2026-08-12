from pydantic import BaseModel

from app.schemas.action_item import ActionItem


class PushToTasksRequest(BaseModel):
    # Exactly one of these should be set: tasklist_id to push into an
    # existing Google Tasks list, or title to create a new one.
    tasklist_id: str | None = None
    title: str | None = None
    items: list[ActionItem]


class PushItemResult(BaseModel):
    task: str
    success: bool
    error: str | None = None
    task_id: str | None = None


class PushToTasksResponse(BaseModel):
    results: list[PushItemResult]

class TaskListModel(BaseModel):
    kind: str
    id: str
    etag: str
    title: str
    updated: str
    selfLink: str
    

class TaskListResponse(BaseModel):
    kind: str
    etag: str
    nextPageToken: str | None = None
    items: list[TaskListModel]