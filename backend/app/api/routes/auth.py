import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.crypto import encrypt
from app.core.db import get_db
from app.models.google_credentials import GoogleCredentials
from app.models.user import DEFAULT_USER_ID
from app.services.google_oauth import build_authorization_url, exchange_code

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth/google", tags=["auth"])


@router.get("")
async def google_login() -> RedirectResponse:
    return RedirectResponse(build_authorization_url())


@router.get("/callback")
async def google_callback(request: Request, db: AsyncSession = Depends(get_db)) -> RedirectResponse:
    settings = get_settings()
    code = request.query_params.get("code")
    state = request.query_params.get("state")
    if not code or not state:
        return RedirectResponse(f"{settings.frontend_url}/?google=error")

    try:
        credentials = exchange_code(state, str(request.url))
    except Exception:
        logger.exception("Google OAuth callback failed")
        return RedirectResponse(f"{settings.frontend_url}/?google=error")

    row = await db.get(GoogleCredentials, DEFAULT_USER_ID)
    if row is None:
        row = GoogleCredentials(user_id=DEFAULT_USER_ID)
        db.add(row)

    row.refresh_token_encrypted = encrypt(credentials.refresh_token)
    row.access_token_encrypted = encrypt(credentials.token)
    row.access_token_expires_at = credentials.expiry
    row.scope = " ".join(credentials.scopes or [])
    await db.commit()

    return RedirectResponse(settings.frontend_url)


@router.get("/status")
async def google_status(db: AsyncSession = Depends(get_db)) -> dict:
    row = await db.get(GoogleCredentials, DEFAULT_USER_ID)
    return {"connected": row is not None}


@router.delete("")
async def google_disconnect(db: AsyncSession = Depends(get_db)) -> dict:
    row = await db.get(GoogleCredentials, DEFAULT_USER_ID)
    if row is not None:
        await db.delete(row)
        await db.commit()
    return {"connected": False}
