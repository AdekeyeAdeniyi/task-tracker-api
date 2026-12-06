from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings

from .infrastructure.database.session import DbSession
from .modules.users.router import users_router

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version="0.1.0",
)


@app.get("/")
def read_root() -> dict[str, str]:
    return {
        "application": settings.app_name,
        "message": "Welcome to Task Tracker API",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "application": settings.app_name,
    }


@app.get("/health/database")
async def database_health(
    db: DbSession
):
    try:
        await db.execute(text("SELECT 1"))
        return {"database": "connected"}

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

app.include_router(users_router, prefix="/users")
