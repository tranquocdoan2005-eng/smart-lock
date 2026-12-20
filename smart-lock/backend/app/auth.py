import secrets
import time
from typing import Optional
from passlib.context import CryptContext
from app.database import SessionLocal
from app.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory token store (opaque tokens). In production, replace with Redis/DB.
TOKEN_STORE = {}  # token -> {"username": str, "role": str, "expires_at": float}
TOKEN_TTL_SECONDS = 28800  # 8 hours


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_token(username: str, role: str) -> str:
    token = secrets.token_urlsafe(32)
    TOKEN_STORE[token] = {
        "username": username,
        "role": role,
        "expires_at": time.time() + TOKEN_TTL_SECONDS,
    }
    return token


def verify_token(token: Optional[str] = None):
    if not token or token not in TOKEN_STORE:
        return None
    data = TOKEN_STORE[token]
    if time.time() > data["expires_at"]:
        del TOKEN_STORE[token]
        return None
    return data


def revoke_token(token: str):
    TOKEN_STORE.pop(token, None)


def get_user_by_username(username: str):
    db = SessionLocal()
    try:
        return db.query(User).filter(User.username == username).first()
    finally:
        db.close()


def authenticate_user(username: str, password: str):
    user = get_user_by_username(username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user