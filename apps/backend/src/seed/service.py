"""Loads demo data. Idempotent: records that already exist (by login) are left untouched."""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.access import service as access_service
from src.access.schemas import AccessGrant
from src.auth import security
from src.clients import service as clients_service
from src.clients.models import Client
from src.clients.schemas import ClientCreate
from src.config import settings
from src.credentials import service as credentials_service
from src.credentials.models import Credential
from src.credentials.schemas import CredentialCreate
from src.passwords.generator import generate_password
from src.passwords.schemas import PasswordPolicy
from src.seed.data import (
    ASSETS_DIR,
    DEMO_CLIENTS,
    DEMO_GRANTS,
    DEMO_PASSWORD,
    DEMO_SOURCES,
    DEMO_USERS,
    CredentialKey,
    DemoSource,
)
from src.seed.exceptions import SeedNotAllowed
from src.sources import service as sources_service
from src.sources.models import Source
from src.sources.schemas import SourceCreate
from src.users import service as users_service
from src.users.constants import UserRole, UserStatus
from src.users.models import AppUser
from src.utils import utcnow


@dataclass(slots=True)
class SeedReport:
    created: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    sources_created: list[str] = field(default_factory=list)
    credentials_created: int = 0
    clients_created: list[str] = field(default_factory=list)
    grants_added: int = 0
    images_added: int = 0


async def seed_demo_data(session: AsyncSession) -> SeedReport:
    if settings.ENVIRONMENT.is_deployed:
        raise SeedNotAllowed(f"Refusing to seed demo data in '{settings.ENVIRONMENT}'")

    report = SeedReport()
    existing = set(
        await session.scalars(
            select(AppUser.login).where(
                AppUser.login.in_([user.login for user in DEMO_USERS]),
                AppUser.deleted_at.is_(None),
            )
        )
    )
    # One hash for all demo accounts: argon2 is deliberately slow.
    password_hash = await run_in_threadpool(security.hash_password, DEMO_PASSWORD)

    for demo in DEMO_USERS:
        if demo.login in existing:
            report.skipped.append(demo.login)
            continue
        session.add(
            AppUser(
                login=demo.login,
                full_name=demo.full_name,
                phone=demo.phone,
                role=demo.role,
                status=demo.status,
                must_change_password=demo.must_change_password,
                password_hash=password_hash,
                offboarded_at=utcnow() if demo.status == UserStatus.OFFBOARDED else None,
            )
        )
        report.created.append(demo.login)

    await session.commit()

    actor = await session.scalar(
        select(AppUser)
        .where(AppUser.role == UserRole.ADMIN, AppUser.deleted_at.is_(None))
        .order_by(AppUser.created_at)
    )
    if actor is not None:
        await _seed_sources(session, report, actor)
        await _seed_clients(session, report, actor)
        await _seed_grants(session, report, actor)
        await _seed_images(session, report, actor)
    return report


async def _seed_sources(session: AsyncSession, report: SeedReport, actor: AppUser) -> None:
    """Sources and passwords go through the real services: encrypted, audited, validated."""
    existing = {
        name.lower()
        for name in await session.scalars(select(Source.name).where(Source.deleted_at.is_(None)))
    }
    for demo in DEMO_SOURCES:
        if demo.name.lower() in existing:
            continue
        await _create_source(session, demo, actor, report)


async def _create_source(
    session: AsyncSession, demo: DemoSource, actor: AppUser, report: SeedReport
) -> None:
    policy = PasswordPolicy.model_validate(demo.password_policy) if demo.password_policy else None
    source = await sources_service.create_source(
        session, SourceCreate(name=demo.name, url=demo.url, password_policy=policy), actor, None
    )
    for credential in demo.credentials:
        await credentials_service.create_credential(
            session,
            source,
            CredentialCreate(
                login=credential.login,
                password=generate_password(policy),
                comment=credential.comment,
            ),
            actor,
            None,
        )
        report.credentials_created += 1
    report.sources_created.append(demo.name)


async def _seed_clients(session: AsyncSession, report: SeedReport, actor: AppUser) -> None:
    existing = {
        client.full_name: client
        for client in await session.scalars(select(Client).where(Client.deleted_at.is_(None)))
    }
    for demo in DEMO_CLIENTS:
        client = existing.get(demo.full_name)
        if client is None:
            client = await clients_service.create_client(
                session, ClientCreate(full_name=demo.full_name, phone=demo.phone), actor, None
            )
            report.clients_created.append(demo.full_name)
        # Link the demo passwords that are not linked to anyone yet.
        for credential in await _credentials(session, demo.credentials):
            if credential.client_id is None:
                credential.client_id = client.id
        await session.commit()


async def _seed_grants(session: AsyncSession, report: SeedReport, actor: AppUser) -> None:
    clients = {
        client.full_name: client.id
        for client in await session.scalars(select(Client).where(Client.deleted_at.is_(None)))
    }
    for demo in DEMO_GRANTS:
        user = await session.scalar(
            select(AppUser).where(AppUser.login == demo.login, AppUser.deleted_at.is_(None))
        )
        if user is None or user.status == UserStatus.OFFBOARDED:
            continue
        data = AccessGrant(
            credential_ids=[c.id for c in await _credentials(session, demo.credentials)],
            client_ids=[clients[name] for name in demo.clients if name in clients],
        )
        result = await access_service.grant(session, user, data, actor, None)
        report.grants_added += result.credentials_added + result.clients_added


async def _credentials(session: AsyncSession, keys: tuple[CredentialKey, ...]) -> list[Credential]:
    """The demo passwords that exist, looked up by (source name, login)."""
    found: list[Credential] = []
    for source_name, login in keys:
        credential = await session.scalar(
            select(Credential)
            .join(Source, Source.id == Credential.source_id)
            .where(
                Source.name == source_name,
                Source.deleted_at.is_(None),
                Credential.login == login,
                Credential.deleted_at.is_(None),
            )
        )
        if credential is not None:
            found.append(credential)
    return found


async def _seed_images(session: AsyncSession, report: SeedReport, actor: AppUser) -> None:
    """Logos and photos, through the real services. Only fills in what is missing, so a
    picture someone changed by hand is kept, and earlier seeded databases get them too."""
    logos = {demo.name: demo.logo for demo in DEMO_SOURCES if demo.logo}
    sources = await session.scalars(
        select(Source).where(
            Source.name.in_(logos), Source.logo_path.is_(None), Source.deleted_at.is_(None)
        )
    )
    for source in sources.all():
        data = await _asset(f"logos/{logos[source.name]}")
        if data is not None:
            await sources_service.set_logo(session, source, data, actor, None)
            report.images_added += 1

    users = await session.scalars(
        select(AppUser).where(
            AppUser.login.in_([demo.login for demo in DEMO_USERS]),
            AppUser.photo_path.is_(None),
            AppUser.deleted_at.is_(None),
        )
    )
    for user in users.all():
        data = await _asset(f"photos/{user.login}.jpg")
        if data is not None:
            await users_service.set_photo(session, user, data, actor)
            report.images_added += 1


async def _asset(relative_path: str) -> bytes | None:
    path = ASSETS_DIR / relative_path
    if not path.is_file():
        return None
    return await run_in_threadpool(path.read_bytes)
