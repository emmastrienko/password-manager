from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, query_expression

from src.models import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Client(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A customer of the company; groups the passwords that belong to their projects."""

    __tablename__ = "client"

    full_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(32))

    # Filled by queries that ask for it (see clients.service); not a column.
    credential_count: Mapped[int] = query_expression()
    source_count: Mapped[int] = query_expression()
