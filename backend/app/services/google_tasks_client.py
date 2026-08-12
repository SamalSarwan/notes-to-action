from pathlib import Path

import httpx
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from app.core.config import get_settings
from app.schemas.action_item import ActionItem

# Shared with setup_google_auth.py, which performs the one-time interactive
# consent that this module's refresh logic depends on.
SCOPES = ["https://www.googleapis.com/auth/tasks"]

_cached_credentials: Credentials | None = None


def get_valid_credentials() -> Credentials:
    """Loads token.json (cached in-process) and refreshes it if expired.

    Blocking (file + network I/O) — callers on the async path must run this
    via asyncio.to_thread. Safe to cache as a module-level singleton since
    this is a single-user, single-process personal tool.
    """
    global _cached_credentials
    settings = get_settings()
    token_path = Path(settings.google_token_path)

    if _cached_credentials is None:
        if not token_path.is_file():
            raise RuntimeError(
                f"{token_path} not found. Run `uv run python setup_google_auth.py` "
                "once to authorize Google Tasks access."
            )
        _cached_credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not _cached_credentials.valid:
        if _cached_credentials.expired and _cached_credentials.refresh_token:
            _cached_credentials.refresh(Request())
            token_path.write_text(_cached_credentials.to_json())
        else:
            raise RuntimeError(
                f"Stored Google credentials in {token_path} are invalid and can't be "
                f"refreshed. Delete {token_path} and re-run `uv run python setup_google_auth.py`."
            )

    return _cached_credentials

async def create_tasklist(title: str, credentials: Credentials, client: httpx.AsyncClient) -> str:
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
    response = await client.get(
        "https://tasks.googleapis.com/tasks/v1/users/@me/lists",
        headers={"Authorization": f"Bearer {credentials.token}"},
    )
    if response.is_error:
        raise RuntimeError(f"Google Tasks request failed: {response.status_code} {response.text}")
    return response.json()
