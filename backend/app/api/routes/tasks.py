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