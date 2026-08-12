"""Authenticated calls to the Google Tasks API, plus the one function that
turns a stored :class:`~app.models.google_credentials.GoogleCredentials` row
back into live, refreshed credentials.
"""

import asyncio

import httpx
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.crypto import decrypt, encrypt
from app.models.google_credentials import GoogleCredentials
from app.models.user import DEFAULT_USER_ID
from app.schemas.action_item import ActionItem
from app.services.google_oauth import SCOPES


async def get_valid_credentials(db: AsyncSession) -> Credentials:
    """Loads the current user's Google credentials from the database and
    refreshes the access token if it's expired, persisting the refreshed
    token back.

    :param db: An open database session.
    :type db: sqlalchemy.ext.asyncio.AsyncSession
    :return: Valid, ready-to-use credentials for the connected account.
    :rtype: google.oauth2.credentials.Credentials
    :raises RuntimeError: If Google isn't connected (no stored row), or if
        the stored refresh token has been revoked/expired and reconnecting
        is required. In both cases the row is deleted first. The API layer
        turns this into a 400 the frontend uses to show "Connect Google".
    """
    settings = get_settings()
    row = await db.get(GoogleCredentials, DEFAULT_USER_ID)
    if row is None:
        raise RuntimeError("Google isn't connected. Connect it from the app first.")

    credentials = Credentials(
        token=decrypt(row.access_token_encrypted),
        refresh_token=decrypt(row.refresh_token_encrypted),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=SCOPES,
        expiry=row.access_token_expires_at,
    )

    if not credentials.valid:
        if not (credentials.expired and credentials.refresh_token):
            await db.delete(row)
            await db.commit()
            raise RuntimeError("Stored Google credentials are invalid. Reconnect Google.")

        try:
            # google-auth's refresh() is a blocking network call — run it off
            # the event loop rather than stalling every other request.
            await asyncio.to_thread(credentials.refresh, Request())
        except RefreshError as exc:
            await db.delete(row)
            await db.commit()
            raise RuntimeError("Google access was revoked or expired. Reconnect Google.") from exc

        row.access_token_encrypted = encrypt(credentials.token)
        row.access_token_expires_at = credentials.expiry
        await db.commit()

    return credentials


async def create_tasklist(title: str, credentials: Credentials, client: httpx.AsyncClient) -> str:
    """Creates a new Google Tasks list.

    :param title: The new list's title.
    :type title: str
    :param credentials: Valid credentials for the account to create the list under.
    :type credentials: google.oauth2.credentials.Credentials
    :param client: An open HTTP client to issue the request on.
    :type client: httpx.AsyncClient
    :return: The newly created list's id.
    :rtype: str
    :raises RuntimeError: If the Google Tasks API returns an error response.
    """
    response = await client.post(
        "https://tasks.googleapis.com/tasks/v1/users/@me/lists",
        headers={"Authorization": f"Bearer {credentials.token}"},
        json={"title": title},
    )

    if response.is_error:
        raise RuntimeError(f"Google Tasks list creation failed: {response.status_code} {response.text}")

    return response.json()["id"]


async def push_action_item(
    item: ActionItem, tasklist_id: str, credentials: Credentials, client: httpx.AsyncClient
) -> dict:
    """Creates a single Google Task from an extracted action item.

    ``item.owner``/``item.deadline`` are folded into the task's free-text
    ``notes`` field — Google Tasks' structured ``due`` field isn't used,
    since deadlines here are LLM-extracted free text (e.g. "Friday"), not
    real parsed dates.

    :param item: The action item to push.
    :type item: app.schemas.action_item.ActionItem
    :param tasklist_id: The id of the Google Tasks list to add it to.
    :type tasklist_id: str
    :param credentials: Valid credentials for the account that owns ``tasklist_id``.
    :type credentials: google.oauth2.credentials.Credentials
    :param client: An open HTTP client to issue the request on.
    :type client: httpx.AsyncClient
    :return: The created task's raw JSON representation from the Google Tasks API.
    :rtype: dict
    :raises RuntimeError: If the Google Tasks API returns an error response.
    """
    notes_lines = [f"Owner: {item.owner}"]
    if item.deadline:
        notes_lines.append(f"Deadline (as noted): {item.deadline}")

    response = await client.post(
        f"https://tasks.googleapis.com/tasks/v1/lists/{tasklist_id}/tasks",
        headers={"Authorization": f"Bearer {credentials.token}"},
        json={"title": item.task, "notes": "\n".join(notes_lines)},
    )

    if response.is_error:
        raise RuntimeError(f"Google Tasks request failed: {response.status_code} {response.text}")

    return response.json()


async def get_tasklists(credentials: Credentials, client: httpx.AsyncClient) -> dict:
    """Fetches the connected account's Google Tasks lists.

    :param credentials: Valid credentials for the account to fetch lists for.
    :type credentials: google.oauth2.credentials.Credentials
    :param client: An open HTTP client to issue the request on.
    :type client: httpx.AsyncClient
    :return: The raw JSON response from ``tasklists.list`` — notably an
        ``items`` key with each list's ``id``/``title``.
    :rtype: dict
    :raises RuntimeError: If the Google Tasks API returns an error response.
    """
    response = await client.get(
        "https://tasks.googleapis.com/tasks/v1/users/@me/lists",
        headers={"Authorization": f"Bearer {credentials.token}"},
    )
    if response.is_error:
        raise RuntimeError(f"Google Tasks request failed: {response.status_code} {response.text}")
    return response.json()
