from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.constants import CSRF_HEADER, CSRF_HEADER_VALUE
from src.auth.security import create_access_token, hash_password
from src.clients.models import Client
from src.credentials import service as credentials_service
from src.credentials.models import Credential
from src.credentials.schemas import CredentialCreate
from src.sources.models import Source
from src.users.constants import UserRole, UserStatus
from src.users.models import AppUser

DEFAULT_PASSWORD = "correct-horse-battery"

# Hashing once keeps the suite fast; argon2 is deliberately slow.
_DEFAULT_PASSWORD_HASH = hash_password(DEFAULT_PASSWORD)

CSRF_HEADERS = {CSRF_HEADER: CSRF_HEADER_VALUE}


async def create_user(
    session: AsyncSession,
    *,
    login: str,
    full_name: str = "Тест Користувач",
    phone: str | None = None,
    role: UserRole = UserRole.USER,
    status: UserStatus = UserStatus.ACTIVE,
    must_change_password: bool = False,
    password: str | None = None,
) -> AppUser:
    user = AppUser(
        login=login,
        full_name=full_name,
        phone=phone,
        role=role,
        status=status,
        must_change_password=must_change_password,
        password_hash=hash_password(password) if password else _DEFAULT_PASSWORD_HASH,
    )
    session.add(user)
    await session.flush()
    return user


def auth_headers(user: AppUser) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.token_version)}"}


async def create_source(
    session: AsyncSession,
    *,
    name: str = "Gmail",
    url: str | None = "https://mail.google.com",
    password_policy: dict[str, object] | None = None,
) -> Source:
    source = Source(name=name, url=url, password_policy=password_policy)
    session.add(source)
    await session.flush()
    return source


async def create_credential(
    session: AsyncSession,
    source: Source,
    actor: AppUser,
    *,
    login: str = "office@example.com",
    password: str = "S3cret-Value-1",  # noqa: S107  # test fixture value
    comment: str | None = None,
    client: Client | None = None,
) -> Credential:
    """Goes through the service so encryption and secret rows match production."""
    return await credentials_service.create_credential(
        session,
        source,
        CredentialCreate(
            login=login,
            password=password,
            comment=comment,
            client_id=client.id if client else None,
        ),
        actor,
        None,
    )


async def create_client(
    session: AsyncSession, *, full_name: str = "ТОВ Ромашка", phone: str | None = None
) -> Client:
    client = Client(full_name=full_name, phone=phone)
    session.add(client)
    await session.flush()
    return client
