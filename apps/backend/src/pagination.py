from dataclasses import dataclass

from fastapi import Query

from src.schemas import CustomModel

DEFAULT_LIMIT = 50
MAX_LIMIT = 100


@dataclass(frozen=True, slots=True)
class PaginationParams:
    limit: int
    offset: int


async def pagination_params(
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> PaginationParams:
    return PaginationParams(limit=limit, offset=offset)


class Page[T](CustomModel):
    items: list[T]
    total: int
    limit: int
    offset: int
