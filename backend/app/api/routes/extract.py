import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas.action_item import ExtractRequest, ExtractResponse
from app.services.pipeline import meeting_notes_to_action_items

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/api/extract", response_model=ExtractResponse)
async def extract_action_items(payload: ExtractRequest) -> ExtractResponse | JSONResponse:
    if not payload.notes.strip():
        return JSONResponse(status_code=400, content={"error": "notes is required"})

    try:
        meeting_title, items = await meeting_notes_to_action_items(payload.notes)
    except Exception:
        logger.exception("Failed to extract action items")
        return JSONResponse(status_code=500, content={"error": "Failed to extract action items"})

    return ExtractResponse(meeting_title=meeting_title, items=items)
