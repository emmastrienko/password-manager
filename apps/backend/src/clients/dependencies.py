import uuid

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients import service
from src.clients.models import Client
from src.database import get_session


async def valid_client_id(
    client_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> Client:
    return await service.get_client(session, client_id)
