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
from backend.app.database.models import BankTransaction, User
from backend.app.database.session import SessionLocal, init_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    settings.ensure_directories()
    init_database()
    _bootstrap_admin()
    _bootstrap_bank_transactions()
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


def _bootstrap_bank_transactions() -> None:
    """Seed local development records only; production bank data is external."""
    if settings.is_production:
        return
    db = SessionLocal()
    try:
        if db.query(BankTransaction).count() or not db.query(User).count():
            return
        user = db.query(User).order_by(User.id).first()
        if not user:
            return
        db.add_all(
            [
                BankTransaction(txn_id="TXN9A2F4C1B", amount=100, beneficiary="Rahul Sharma", account="XXXX1234", ifsc="SBIN0001234", bank_name="State Bank of India", status="completed", note="Development verification record", created_by=user.id),
                BankTransaction(txn_id="TXN7B8D2E3F", amount=1000, beneficiary="Priya Verma", account="XXXX5678", ifsc="HDFC0005678", bank_name="HDFC Bank", status="completed", note="Development verification record", created_by=user.id),
            ]
        )
        db.commit()
    finally:
        db.close()


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_exception_handler(AppError, app_error_handler)
app.add_middleware(LocalRateLimitMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins), allow_credentials=True, allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"])
app.include_router(api_router)
