"""Google Tasks push endpoints: pushing extracted action items and listing
the connected account's task lists.

Both routes depend on :func:`app.services.google_tasks_client.get_valid_credentials`
for an authenticated, refreshed credential — see :mod:`app.api.routes.auth`
for how that credential gets connected in the first place.
"""

import asyncio
import logging

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.schemas.action_item import ActionItem
from app.schemas.google_tasks import PushItemResult, PushToTasksRequest, PushToTasksResponse, TaskListResponse
from app.services.google_tasks_client import create_tasklist, get_tasklists, get_valid_credentials, push_action_item

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/api/push-to-tasks", response_model=PushToTasksResponse)
async def push_to_tasks(
    payload: PushToTasksRequest, db: AsyncSession = Depends(get_db)
) -> PushToTasksResponse | JSONResponse:
    """Pushes selected action items into a Google Tasks list.

    Creates a new list (named ``payload.title``) if ``payload.tasklist_id``
    isn't given, otherwise reuses the existing list with that id. Items are
    then pushed concurrently — Google Tasks has no bulk-insert endpoint, so
    concurrency is what keeps N items from taking N sequential round-trips.
    A list-creation failure aborts the whole push; per-item push failures
    are collected individually so partial success is always visible in the
    response, never all-or-nothing.

    :param payload: Exactly one of ``tasklist_id``/``title`` should be set,
        plus the ``items`` to push.
    :type payload: app.schemas.google_tasks.PushToTasksRequest
    :param db: An open database session (injected).
    :type db: sqlalchemy.ext.asyncio.AsyncSession
    :return: On success, one :class:`~app.schemas.google_tasks.PushItemResult`
        per item, indicating whether it was pushed and its Google Tasks id
        or error. A 400 JSON error if the request is malformed or Google
        isn't connected; a 502 JSON error if list creation itself fails.
    :rtype: app.schemas.google_tasks.PushToTasksResponse or fastapi.responses.JSONResponse
    """
    if not (payload.tasklist_id or (payload.title and payload.title.strip())):
        return JSONResponse(status_code=400, content={"error": "tasklist_id or title is required"})
    if not payload.items:
        return JSONResponse(status_code=400, content={"error": "items is required"})

    try:
        credentials = await get_valid_credentials(db)
    except RuntimeError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})

    async def push_one(item: ActionItem, tasklist_id: str, client: httpx.AsyncClient) -> PushItemResult:
        try:
            created = await push_action_item(item, tasklist_id, credentials, client)
            return PushItemResult(task=item.task, success=True, task_id=created.get("id"))
        except Exception as exc:
            logger.exception("Failed to push action item to Google Tasks: %s", item.task)
            return PushItemResult(task=item.task, success=False, error=str(exc))

    # Google Tasks has no bulk-insert endpoint — one HTTP call per task is
    # unavoidable — but firing them concurrently (same shared, connection-
    # pooled client) turns N stacked round-trips into ~1, instead of
    # waiting for each task to finish before starting the next.
    async with httpx.AsyncClient(timeout=30.0) as client:
        if payload.tasklist_id:
            # Reuse the existing list the user picked — nothing to create.
            tasklist_id = payload.tasklist_id
        else:
            try:
                tasklist_id = await create_tasklist(payload.title, credentials, client)
            except Exception as exc:
                logger.exception("Failed to create Google Tasks list: %s", payload.title)
                return JSONResponse(status_code=502, content={"error": f"Failed to create task list: {exc}"})

        results = await asyncio.gather(*(push_one(item, tasklist_id, client) for item in payload.items))

    return PushToTasksResponse(results=list(results))


@router.get("/api/task-lists", response_model=TaskListResponse)
async def get_user_tasklists(db: AsyncSession = Depends(get_db)) -> TaskListResponse | JSONResponse:
    """Lists the connected account's Google Tasks lists.

    Used by the frontend to populate the "push into an existing list"
    autocomplete.

    :param db: An open database session (injected).
    :type db: sqlalchemy.ext.asyncio.AsyncSession
    :return: The account's task lists on success. A 400 JSON error if
        Google isn't connected; a 502 JSON error if the Google Tasks API
        call itself fails.
    :rtype: app.schemas.google_tasks.TaskListResponse or fastapi.responses.JSONResponse
    """
    try:
        credentials = await get_valid_credentials(db)
    except RuntimeError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            tasklists = await get_tasklists(credentials, client)
        except Exception as exc:
            logger.exception("Failed to get Google Tasks tasklists")
            return JSONResponse(status_code=502, content={"error": f"Failed to get tasklists: {exc}"})

    return TaskListResponse(**tasklists)
