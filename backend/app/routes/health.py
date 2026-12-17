"""Health and readiness endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database import engine, get_db

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    """Payload returned by the liveness check."""

    status: str
    project: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    """Payload returned by the database readiness check."""

    status: str
    database: str
    detail: str


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Service health check",
)
def health_check() -> HealthResponse:
    """Report that the API process is alive and its version/environment."""
    return HealthResponse(
        status="ok",
        project=settings.PROJECT_NAME,
        version=settings.API_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Database connectivity check",
    responses={503: {"description": "Database is not reachable"}},
)
def database_health(db: Session = Depends(get_db)) -> DatabaseHealthResponse:
    """Run a lightweight query to confirm the database connection works."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from None

    return DatabaseHealthResponse(
        status="ok",
        database=engine.dialect.name,
        detail="Connection successful",
    )
