"""FastAPI application factory and entrypoint."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.core.logging import configure_logging, get_logger
from app.routers import evals, health, permissions, rag, runs
from app.services.seed import seed_default_policies

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    await init_db()
    await seed_default_policies()
    logger.info("agentctl startup complete.")
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description=(
            "Orchestrates coding-agent task runs across multiple providers, enforces "
            "per-run tool/MCP permissions, automatically evaluates outputs, and supports "
            "RAG-backed context retrieval."
        ),
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(permissions.router)
    app.include_router(runs.router)
    app.include_router(evals.router)
    app.include_router(rag.router)

    return app


app = create_app()
