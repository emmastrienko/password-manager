from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.access.router import admin_router as access_admin_router
from src.access.router import router as access_router
from src.auth.router import router as auth_router
from src.clients.router import router as clients_router
from src.config import fastapi_app_configs, settings
from src.credentials.router import reader_router as credentials_reader_router
from src.credentials.router import router as credentials_router
from src.database import engine
from src.exceptions import register_exception_handlers
from src.health.router import router as health_router
from src.offboarding.router import router as offboarding_router
from src.passwords.router import router as passwords_router
from src.rotation.router import router as rotation_router
from src.sources.router import reader_router as sources_reader_router
from src.sources.router import router as sources_router
from src.users.router import router as users_router

API_PREFIX = "/api"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(**fastapi_app_configs(), lifespan=lifespan)

    if settings.CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_exception_handlers(app)
    for router in (
        health_router,
        auth_router,
        users_router,
        sources_router,
        sources_reader_router,
        credentials_router,
        credentials_reader_router,
        clients_router,
        access_router,
        access_admin_router,
        passwords_router,
        rotation_router,
        offboarding_router,
    ):
        app.include_router(router, prefix=API_PREFIX)
    return app


app = create_app()
