"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send

from repocop import __version__, db
from repocop.config import Settings, load_settings
from repocop.routes import (
    health,
    navigation,
    pages,
    repositories,
    requirements,
    tasks,
    template_sync,
)
from repocop.routes.dependencies import READ_ONLY_METHODS, check_same_origin
from repocop.services.repositories import checkouts_read_once
from repocop.services.tasks import fail_unfinished

PACKAGE_DIR = Path(__file__).resolve().parent


class ReadOnlyRequestsReadCheckoutsOnce:
    """Each request that changes nothing asks git of each checkout once, however many of its
    parts check it. One that changes state asks each time, as its steps may change a checkout."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] in READ_ONLY_METHODS:
            with checkouts_read_once():
                await self.app(scope, receive, send)
        else:
            await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup: migrate the database, and fail the tasks a stopped RepoCop left unfinished."""
    settings: Settings = app.state.settings
    with closing(db.connect(settings.database_path)) as conn:
        db.migrate(conn)
        fail_unfinished(conn)
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Without settings, load them from the host config."""
    settings = settings or load_settings()
    app = FastAPI(
        title="RepoCop",
        version=__version__,
        lifespan=lifespan,
        dependencies=[Depends(check_same_origin)],
    )
    app.add_middleware(ReadOnlyRequestsReadCheckoutsOnce)
    app.state.settings = settings
    app.state.templates = pages.templates(PACKAGE_DIR / "templates")
    app.mount("/static", StaticFiles(directory=PACKAGE_DIR / "static"), name="static")
    app.include_router(health.router)
    app.include_router(navigation.router)
    app.include_router(repositories.router)
    app.include_router(requirements.router)
    app.include_router(tasks.router)
    app.include_router(template_sync.router)
    return app
