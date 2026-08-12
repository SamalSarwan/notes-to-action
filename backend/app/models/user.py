"""The single application user this app operates as.

There is no login system in this app — see :class:`User` for why the table
exists anyway.
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

#: The id of the single bootstrapped user row every request implicitly
#: operates as (see :func:`app.core.db.init_db`). This app has no login
#: system, but every Google credentials query is already scoped by
#: ``user_id`` — swapping this constant for a session-derived id is the
#: entire migration path to real multi-user accounts.
DEFAULT_USER_ID = 1


class User(Base):
    """An application user.

    Today there is exactly one row, with id :data:`DEFAULT_USER_ID`,
    created once by :func:`app.core.db.init_db`. Exists mainly so
    :class:`~app.models.google_credentials.GoogleCredentials` has a real
    foreign key to scope by, rather than a hardcoded id with no backing table.

    :ivar id: Primary key.
    :vartype id: int
    :ivar created_at: When this user row was created.
    :vartype created_at: datetime.datetime
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
