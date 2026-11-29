from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def check_database(session: AsyncSession) -> None:
    """Raises if PostgreSQL is unreachable."""
    await session.execute(text("SELECT 1"))
