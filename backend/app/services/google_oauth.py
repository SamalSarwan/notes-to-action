import time

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from app.core.config import get_settings

# Shared with google_tasks_client.py, which builds Credentials objects
# against this same scope list.
SCOPES = ["https://www.googleapis.com/auth/tasks"]

# CSRF guard for the callback: minted per login attempt, consumed exactly
# once. In-memory and per-process — fine for a single-worker personal-tool
# deployment; a multi-worker deployment would need a shared store instead.
_STATE_TTL_SECONDS = 600
_pending_states: dict[str, float] = {}


def _client_config() -> dict:
    settings = get_settings()
    return {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }


def _prune_expired_states() -> None:
    now = time.time()
    for state in [s for s, expires_at in _pending_states.items() if expires_at < now]:
        del _pending_states[state]


def build_authorization_url() -> str:
    settings = get_settings()
    flow = Flow.from_client_config(_client_config(), scopes=SCOPES, redirect_uri=settings.google_redirect_uri)
    # access_type=offline gets a refresh_token; prompt=consent forces Google
    # to reissue one even if this account already granted access before
    # (otherwise it's only returned on the very first consent).
    authorization_url, state = flow.authorization_url(access_type="offline", prompt="consent")

    _prune_expired_states()
    _pending_states[state] = time.time() + _STATE_TTL_SECONDS
    return authorization_url


def exchange_code(state: str, authorization_response: str) -> Credentials:
    """Consumes the given state (raising if it's missing/expired/already
    used) and exchanges the authorization code embedded in
    `authorization_response` for credentials.
    """
    _prune_expired_states()
    if _pending_states.pop(state, None) is None:
        raise ValueError("Invalid or expired OAuth state")

    settings = get_settings()
    flow = Flow.from_client_config(
        _client_config(), scopes=SCOPES, state=state, redirect_uri=settings.google_redirect_uri
    )
    flow.fetch_token(authorization_response=authorization_response)
    return flow.credentials
