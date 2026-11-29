from fastapi import Request


async def client_ip(request: Request) -> str | None:
    """Client address; uvicorn resolves it from X-Forwarded-For behind nginx."""
    return request.client.host if request.client else None
