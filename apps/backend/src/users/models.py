from datetime import datetime

from sqlalchemy import Enum, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.models import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.users.constants import UserRole, UserStatus


def _enum_values(enum: type[UserRole] | type[UserStatus]) -> list[str]:
    return [member.value for member in enum]


class AppUser(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "app_user"
    __table_args__ = (
        # Login is unique among non-deleted users, so a deleted user's login can be reused.
        Index(
            "app_user_login_key",
            "login",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    login: Mapped[str] = mapped_column(String(64))
    full_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(32))
    photo_path: Mapped[str | None] = mapped_column(String(255))

    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="role",
            native_enum=False,
            create_constraint=True,
            length=16,
            values_callable=_enum_values,
        ),
        default=UserRole.USER,
    )
    status: Mapped[UserStatus] = mapped_column(
        Enum(
            UserStatus,
            name="status",
            native_enum=False,
            create_constraint=True,
            length=16,
            values_callable=_enum_values,
        ),
        default=UserStatus.ACTIVE,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(default=True, server_default="true")
    # Bumped to invalidate every access token of the user at once.
    token_version: Mapped[int] = mapped_column(default=0, server_default="0")

    failed_login_attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(default=None)
    last_login_at: Mapped[datetime | None] = mapped_column(default=None)
    offboarded_at: Mapped[datetime | None] = mapped_column(default=None)

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN
