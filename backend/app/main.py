"""FastAPI entry point for the A.C.T. Forensics backend."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.router import api_router
from backend.app.config import settings
from backend.app.core.exceptions import AppError, app_error_handler
from backend.app.core.logging import configure_logging
from backend.app.core.rate_limit import LocalRateLimitMiddleware
from backend.app.core.security import hash_password
from backend.app.database.models import User
from backend.app.database.session import SessionLocal, init_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    settings.ensure_directories()
    init_database()
    _bootstrap_admin()
    yield


def _bootstrap_admin() -> None:
    if not settings.bootstrap_admin_username or not settings.bootstrap_admin_password:
        return
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            db.add(User(username=settings.bootstrap_admin_username, password_hash=hash_password(settings.bootstrap_admin_password), role="admin"))
            db.commit()
            logging.getLogger(__name__).info("Bootstrap administrator created")
    finally:
        db.close()


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_exception_handler(AppError, app_error_handler)
app.add_middleware(LocalRateLimitMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins), allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
app.include_router(api_router)
