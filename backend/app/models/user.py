from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# This app has no login system — every request operates as this one
# bootstrapped row (see `init_db()`). The column exists so every Google
# credentials query is already scoped by `user_id`; swapping this constant
# for a session-derived id is the entire migration path to real accounts.
DEFAULT_USER_ID = 1


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
