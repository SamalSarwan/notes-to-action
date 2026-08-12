"""Google OAuth 2.0 web flow: consent URL construction, CSRF/PKCE state
handling, authorization code exchange, and a best-effort profile fetch.

Used by :mod:`app.api.routes.auth`, which owns the actual HTTP request/
response handling; this module owns the OAuth mechanics.
"""

import os
import time

import httpx
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from app.core.config import get_settings

#: OAuth scopes requested on every connect. Shared with
#: :mod:`app.services.google_tasks_client`, which builds
#: :class:`~google.oauth2.credentials.Credentials` objects against this same
#: list. The ``userinfo``/``openid`` scopes are only used for
#: :func:`fetch_userinfo` below — best-effort, not required for the Tasks
#: feature itself to work.
SCOPES = [
    "https://www.googleapis.com/auth/tasks",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]

#: Seconds a minted ``state`` (and its paired PKCE ``code_verifier``) stays
#: valid before :func:`_prune_expired_states` discards it.
_STATE_TTL_SECONDS = 600

#: In-memory CSRF guard for the callback, plus the PKCE ``code_verifier``
#: that has to survive between the two requests: minted per login attempt
#: in :func:`build_authorization_url`, consumed exactly once in
#: :func:`exchange_code`. Keyed by ``state``, valued by
#: ``(code_verifier, expires_at)``.
#:
#: :class:`~google_auth_oauthlib.flow.Flow.authorization_url` auto-generates
#: a ``code_verifier`` and derives the ``code_challenge`` sent to Google from
#: it, but only stores it as an attribute on that one ``Flow`` instance — the
#: callback builds a *new* ``Flow``, so without persisting it here, the
#: token exchange fails Google's PKCE check every time (no matching verifier
#: for the challenge it received).
#:
#: In-memory and per-process — fine for a single-worker personal-tool
#: deployment; a multi-worker deployment would need a shared store instead.
_pending_states: dict[str, tuple[str, float]] = {}


def _client_config() -> dict:
    """Builds the ``google-auth-oauthlib`` client config dict from settings.

    Also relaxes ``oauthlib``'s HTTPS requirement for local development —
    see the inline comment below for why that's safe to do unconditionally
    here.

    :return: A client-secrets-shaped dict suitable for
        :meth:`~google_auth_oauthlib.flow.Flow.from_client_config`.
    :rtype: dict
    """
    settings = get_settings()
    if not settings.google_redirect_uri.startswith("https://"):
        # oauthlib refuses to parse a plain-http callback URL by default
        # ("OAuth 2 MUST utilize https"), which breaks every local
        # http://localhost dev setup. Real deployments configure a https
        # redirect_uri, so this only ever relaxes the check for local dev —
        # it's a no-op the moment GOOGLE_REDIRECT_URI is https.
        os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")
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
    """Removes any entries from :data:`_pending_states` past their TTL.

    :return: None
    :rtype: None
    """
    now = time.time()
    for state in [s for s, (_, expires_at) in _pending_states.items() if expires_at < now]:
        del _pending_states[state]


def build_authorization_url() -> str:
    """Starts the OAuth flow: mints a ``state``/``code_verifier`` pair and
    builds the URL the browser should be redirected to.

    :return: The full Google consent-screen URL to redirect the browser to.
    :rtype: str
    """
    settings = get_settings()
    flow = Flow.from_client_config(_client_config(), scopes=SCOPES, redirect_uri=settings.google_redirect_uri)
    # access_type=offline gets a refresh_token; prompt=consent forces Google
    # to reissue one even if this account already granted access before
    # (otherwise it's only returned on the very first consent).
    authorization_url, state = flow.authorization_url(access_type="offline", prompt="consent")

    _prune_expired_states()
    _pending_states[state] = (flow.code_verifier, time.time() + _STATE_TTL_SECONDS)
    return authorization_url


def exchange_code(state: str, authorization_response: str) -> Credentials:
    """Consumes a previously-minted ``state`` and exchanges the
    authorization code embedded in the callback URL for credentials.

    :param state: The ``state`` query parameter from the callback request —
        must match one previously issued by :func:`build_authorization_url`
        and not yet consumed or expired.
    :type state: str
    :param authorization_response: The full callback request URL
        (including its query string, i.e. ``code``/``state``/etc.), as
        received from Google's redirect.
    :type authorization_response: str
    :return: Live credentials (access token, refresh token, expiry, granted
        scopes) for the account that completed consent.
    :rtype: google.oauth2.credentials.Credentials
    :raises ValueError: If ``state`` is missing, unknown, expired, or has
        already been consumed — a sign of a stale/replayed/forged callback.
    """
    _prune_expired_states()
    pending = _pending_states.pop(state, None)
    if pending is None:
        raise ValueError("Invalid or expired OAuth state")
    code_verifier, _ = pending

    settings = get_settings()
    flow = Flow.from_client_config(
        _client_config(),
        scopes=SCOPES,
        state=state,
        redirect_uri=settings.google_redirect_uri,
        code_verifier=code_verifier,
    )
    flow.fetch_token(authorization_response=authorization_response)
    return flow.credentials


async def fetch_userinfo(credentials: Credentials, client: httpx.AsyncClient) -> dict:
    """Fetches the connected account's basic profile (name/email/picture).

    Best-effort: callers should treat failures as non-fatal — the Google
    Tasks feature works fine without a profile, since it only needs the
    ``tasks`` scope, not the ``userinfo``/``openid`` ones.

    :param credentials: Valid credentials for the account to fetch the profile of.
    :type credentials: google.oauth2.credentials.Credentials
    :param client: An open HTTP client to issue the request on.
    :type client: httpx.AsyncClient
    :return: The userinfo endpoint's JSON response — notably ``name``,
        ``email``, and ``picture`` keys.
    :rtype: dict
    :raises httpx.HTTPStatusError: If Google's userinfo endpoint returns a non-2xx response.
    """
    response = await client.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": f"Bearer {credentials.token}"},
    )
    response.raise_for_status()
    return response.json()
