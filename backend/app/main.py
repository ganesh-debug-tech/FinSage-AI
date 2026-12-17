"""FinSage AI FastAPI application entry point.

Run with:  uvicorn app.main:app --reload --port 8000
Docs at:   http://localhost:8000/docs
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes import (
    analytics,
    auth,
    budgets,
    calculators,
    chat,
    dashboard,
    health,
    loans,
    reports,
    savings_goals,
    transactions,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Application startup/shutdown hooks (extended in later phases)."""
    yield


def create_app() -> FastAPI:
    """Application factory: builds and configures the FastAPI instance."""
    app = FastAPI(
        title=f"{settings.PROJECT_NAME} API",
        version=settings.API_VERSION,
        description=(
            "Backend for FinSage AI - an intelligent personal finance assistant. "
            "All financial figures are computed from authenticated user records."
        ),
        contact={"name": "FinSage AI"},
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Feature routers are added here as each phase is implemented.
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(transactions.router)
    app.include_router(dashboard.router)
    app.include_router(analytics.router)
    app.include_router(budgets.router)
    app.include_router(savings_goals.router)
    app.include_router(loans.router)
    app.include_router(calculators.router)
    app.include_router(reports.router)
    app.include_router(chat.router)

    @app.get("/", tags=["Root"], summary="API landing")
    def root() -> dict[str, str]:
        return {
            "name": settings.PROJECT_NAME,
            "version": settings.API_VERSION,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
