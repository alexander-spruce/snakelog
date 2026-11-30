import uuid

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    error = HTTPException(status.HTTP_401_UNAUTHORIZED, "Nieprawidłowy token")
    try:
        payload = decode_token(token)
        if payload.get("purpose"):
            raise ValueError("to nie jest token dostępu")
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise error
    user = db.get(User, user_id)
    if user is None or user.is_blocked:
        raise error
    return user

def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wymagana rola administratora")
    return user

oauth2_optional = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_optional_user(
    token: str | None = Depends(oauth2_optional), db: Session = Depends(get_db)
) -> User | None:
    """Gość lub zalogowany: zły albo wygasły token traktujemy jak gościa."""
    if not token:
        return None
    try:
        payload = decode_token(token)
        if payload.get("purpose"):
            return None
        user = db.get(User, uuid.UUID(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    if user is None or user.is_blocked:
        return None
    return user


def require_moderator(user: User = Depends(get_current_user)) -> User:
    if user.role not in ("moderator", "admin"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wymagana rola moderatora")
    return user