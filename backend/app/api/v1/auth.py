from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import hash_password, issue_token, verify_password
from backend.app.database.models import User
from backend.app.database.session import get_db
from backend.app.schemas.common import LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    username = payload.username.strip()
    if db.scalar(select(User.id).where(User.username == username)) is not None:
        raise HTTPException(status_code=409, detail="That username is already registered.")
    # The first account is the local administrator bootstrap. Public sign-ups
    # after that are consumers; elevated roles are never client-selectable.
    first_account = db.scalar(select(User.id).limit(1)) is None
    user = User(username=username, password_hash=hash_password(payload.password), role="admin" if first_account else "consumer")
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=issue_token(user.id, user.username, user.role), user=user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.username == payload.username))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(access_token=issue_token(user.id, user.username, user.role), user=user)
