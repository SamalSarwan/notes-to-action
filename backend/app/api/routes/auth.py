"""Google OAuth web flow endpoints: connect, callback, status, disconnect.

The actual OAuth mechanics (consent URL, CSRF/PKCE state, code exchange,
profile fetch) live in :mod:`app.services.google_oauth`; this module is
just the HTTP layer around it, plus persisting the resulting credential.
"""

import logging

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.crypto import encrypt
from app.core.db import get_db
from app.models.google_credentials import GoogleCredentials
from app.models.user import DEFAULT_USER_ID
from app.services.google_oauth import build_authorization_url, exchange_code, fetch_userinfo

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth/google", tags=["auth"])


@router.get("")
async def google_login() -> RedirectResponse:
    """Starts the Google OAuth flow.

    Meant to be reached via a real browser navigation (e.g.
    ``window.location.href``), not an XHR/fetch call — the response is a
    redirect the browser must follow to Google's consent screen.

    :return: A redirect to Google's consent screen.
    :rtype: fastapi.responses.RedirectResponse
    """
    return RedirectResponse(build_authorization_url())


@router.get("/callback")
async def google_callback(request: Request, db: AsyncSession = Depends(get_db)) -> RedirectResponse:
    """Handles Google's redirect back after the user approves (or denies) consent.

    Exchanges the authorization code for credentials, persists them
    (Fernet-encrypted) against the single application user, best-effort
    fetches the account's profile info, then redirects back to the
    frontend. Never returns JSON — always a redirect, since this endpoint
    itself is only ever reached via a browser redirect chain, not called
    directly by frontend code.

    :param request: The incoming callback request — read for its
        ``code``/``state`` query params and its full URL (needed by
        :func:`~app.services.google_oauth.exchange_code` to complete the
        token exchange).
    :type request: fastapi.Request
    :param db: An open database session (injected).
    :type db: sqlalchemy.ext.asyncio.AsyncSession
    :return: A redirect to ``FRONTEND_URL`` on success, or
        ``FRONTEND_URL/?google=error`` if the code/state are missing or the
        exchange fails for any reason (invalid/expired state, PKCE
        mismatch, Google returning an error, etc.).
    :rtype: fastapi.responses.RedirectResponse
    """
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

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            userinfo = await fetch_userinfo(credentials, client)
        row.email = userinfo.get("email")
        row.display_name = userinfo.get("name")
        row.picture_url = userinfo.get("picture")
    except Exception:
        # Profile info is a nice-to-have — connecting still succeeds (the
        # Tasks scope is what actually matters) even if this fails.
        logger.exception("Failed to fetch Google userinfo after connecting")

    await db.commit()

    return RedirectResponse(settings.frontend_url)


@router.get("/status")
async def google_status(db: AsyncSession = Depends(get_db)) -> dict:
    """Reports whether Google is currently connected, and the connected
    account's profile info if so.

    :param db: An open database session (injected).
    :type db: sqlalchemy.ext.asyncio.AsyncSession
    :return: ``{"connected": bool, "name": str | None, "email": str | None,
        "picture": str | None}``. The profile fields are always ``None``
        when ``connected`` is ``False``, and may also be ``None`` when
        ``True`` if the userinfo fetch failed at connect time.
    :rtype: dict
    """
    row = await db.get(GoogleCredentials, DEFAULT_USER_ID)
    if row is None:
        return {"connected": False, "name": None, "email": None, "picture": None}
    return {"connected": True, "name": row.display_name, "email": row.email, "picture": row.picture_url}


@router.delete("")
async def google_disconnect(db: AsyncSession = Depends(get_db)) -> dict:
    """Disconnects Google by deleting the stored credential row, if any.

    Does not attempt to revoke the token with Google — just forgets it
    locally. Safe to call when already disconnected (no-op).

    :param db: An open database session (injected).
    :type db: sqlalchemy.ext.asyncio.AsyncSession
    :return: ``{"connected": False}``.
    :rtype: dict
    """
    row = await db.get(GoogleCredentials, DEFAULT_USER_ID)
    if row is not None:
        await db.delete(row)
        await db.commit()
    return {"connected": False}
