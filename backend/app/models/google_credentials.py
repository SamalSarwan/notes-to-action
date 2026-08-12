"""The connected Google OAuth credential, one row per user."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class GoogleCredentials(Base):
    """One row per user (``user_id`` is both the PK and the FK — a user has
    at most one Google connection at a time; reconnecting overwrites it).

    Tokens are stored Fernet-encrypted — see :mod:`app.core.crypto` for
    ``encrypt``/``decrypt``, and
    :func:`app.services.google_tasks_client.get_valid_credentials` for how
    a row here gets turned back into a usable
    :class:`google.oauth2.credentials.Credentials` object.

    :ivar user_id: Primary key and foreign key to :class:`~app.models.user.User`.
    :vartype user_id: int
    :ivar refresh_token_encrypted: The long-lived refresh token, Fernet-encrypted.
    :vartype refresh_token_encrypted: str
    :ivar access_token_encrypted: The current short-lived access token, Fernet-encrypted.
    :vartype access_token_encrypted: str
    :ivar access_token_expires_at: When ``access_token_encrypted`` expires. Stored as a
        **naive UTC** datetime, not timezone-aware — this must match
        ``google-auth``'s own ``Credentials.expiry`` contract, since
        ``google.auth._helpers.utcnow()`` (used internally by
        ``Credentials.expired``/``valid``) returns a naive datetime and
        compares it directly against ``expiry``. A timezone-aware value
        here raises "can't compare offset-naive and offset-aware
        datetimes" the first time anything checks ``credentials.valid``.
    :vartype access_token_expires_at: datetime.datetime
    :ivar scope: Space-separated OAuth scopes this credential was granted.
    :vartype scope: str
    :ivar email: The connected account's email, from Google's userinfo endpoint.
        Best-effort — ``None`` if the profile fetch failed after connecting;
        not required for the Google Tasks feature to work.
    :vartype email: str or None
    :ivar display_name: The connected account's display name, best-effort as above.
    :vartype display_name: str or None
    :ivar picture_url: URL of the connected account's profile photo, best-effort as above.
    :vartype picture_url: str or None
    :ivar created_at: When this credential was first stored.
    :vartype created_at: datetime.datetime
    :ivar updated_at: When this credential was last updated (e.g. an access token refresh).
    :vartype updated_at: datetime.datetime
    """

    __tablename__ = "google_credentials"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    refresh_token_encrypted: Mapped[str] = mapped_column(Text)
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    access_token_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=False))
    scope: Mapped[str] = mapped_column(String)
    email: Mapped[str | None] = mapped_column(String, default=None)
    display_name: Mapped[str | None] = mapped_column(String, default=None)
    picture_url: Mapped[str | None] = mapped_column(String, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
