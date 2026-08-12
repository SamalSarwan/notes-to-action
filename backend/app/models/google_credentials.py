from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class GoogleCredentials(Base):
    """One row per user (`user_id` is both the PK and the FK — a user has at
    most one Google connection). Tokens are stored Fernet-encrypted; see
    `app/core/crypto.py`.
    """

    __tablename__ = "google_credentials"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    refresh_token_encrypted: Mapped[str] = mapped_column(Text)
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    # Naive UTC, not timezone-aware — must match google-auth's own
    # Credentials.expiry contract. google.auth._helpers.utcnow() (used
    # internally by Credentials.expired/valid) returns a naive datetime and
    # compares it directly against `expiry`; a tz-aware value here raises
    # "can't compare offset-naive and offset-aware datetimes" the first time
    # anything checks credentials.valid.
    access_token_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=False))
    scope: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
