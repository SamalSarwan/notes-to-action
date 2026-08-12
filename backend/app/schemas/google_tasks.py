"""Request/response models for the Google Tasks push endpoints
(:mod:`app.api.routes.tasks`)."""

from pydantic import BaseModel

from app.schemas.action_item import ActionItem


class PushToTasksRequest(BaseModel):
    """Body of ``POST /api/push-to-tasks``.

    :ivar tasklist_id: Push into this existing Google Tasks list. Mutually
        exclusive with ``title`` — exactly one of the two should be set.
    :vartype tasklist_id: str or None
    :ivar title: Create a new Google Tasks list with this name and push into it.
    :vartype title: str or None
    :ivar items: The action items to push.
    :vartype items: list[app.schemas.action_item.ActionItem]
    """

    tasklist_id: str | None = None
    title: str | None = None
    items: list[ActionItem]


class PushItemResult(BaseModel):
    """The outcome of pushing a single action item.

    :ivar task: The pushed item's task text (echoed back for display).
    :vartype task: str
    :ivar success: Whether this item was pushed successfully.
    :vartype success: bool
    :ivar error: The failure reason, if ``success`` is ``False``.
    :vartype error: str or None
    :ivar task_id: The created Google Task's id, if ``success`` is ``True``.
    :vartype task_id: str or None
    """

    task: str
    success: bool
    error: str | None = None
    task_id: str | None = None


class PushToTasksResponse(BaseModel):
    """Body of ``POST /api/push-to-tasks``'s success response.

    :ivar results: One result per requested item, in the same order —
        partial success is always visible here, never all-or-nothing.
    :vartype results: list[PushItemResult]
    """

    results: list[PushItemResult]


class TaskListModel(BaseModel):
    """A single Google Tasks list, as returned by the Tasks API.

    :ivar kind: Always ``"tasks#taskList"`` (Google API resource type marker).
    :vartype kind: str
    :ivar id: The list's id — pass this back as ``PushToTasksRequest.tasklist_id`` to reuse it.
    :vartype id: str
    :ivar etag: The list's ETag, as returned by Google.
    :vartype etag: str
    :ivar title: The list's display name.
    :vartype title: str
    :ivar updated: ISO 8601 last-updated timestamp, as returned by Google.
    :vartype updated: str
    :ivar selfLink: The list's canonical API URL.
    :vartype selfLink: str
    """

    kind: str
    id: str
    etag: str
    title: str
    updated: str
    selfLink: str


class TaskListResponse(BaseModel):
    """Body of ``GET /api/task-lists``.

    :ivar kind: Always ``"tasks#taskLists"`` (Google API resource type marker).
    :vartype kind: str
    :ivar etag: The collection's ETag, as returned by Google.
    :vartype etag: str
    :ivar nextPageToken: Pagination token, if there are more lists than fit
        in one page. Unused today — nothing follows this token to fetch
        further pages.
    :vartype nextPageToken: str or None
    :ivar items: The account's task lists.
    :vartype items: list[TaskListModel]
    """

    kind: str
    etag: str
    nextPageToken: str | None = None
    items: list[TaskListModel]
