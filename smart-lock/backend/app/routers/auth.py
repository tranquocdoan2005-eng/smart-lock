from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
from app import schemas, auth, crud
from app.database import SessionLocal

router = APIRouter(prefix="/auth", tags=["auth"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/login", response_model=schemas.TokenResponse)
def login(req: schemas.LoginRequest):
    user = auth.authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Sai tai khoan hoac mat khau")
    token = auth.create_token(user.username, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 28800,
        "user": {"id": user.id, "username": user.username, "role": user.role},
    }


@router.post("/register", status_code=201)
def register(req: schemas.RegisterRequest):
    db = SessionLocal()
    try:
        if req.password != req.confirm_password:
            raise HTTPException(status_code=400, detail="Mat khau nhap lai khong khop")
        if crud.get_user(db, req.username):
            raise HTTPException(status_code=400, detail="Tai khoan da ton tai")
        password_hash = auth.hash_password(req.password)
        user = crud.create_user(db, req.username, password_hash, role="operator")
        return {
            "message": "Dang ky thanh cong. Vui long dang nhap.",
            "user": {"id": user.id, "username": user.username, "role": user.role},
        }
    finally:
        db.close()


@router.post("/logout", status_code=204)
def logout(authorization: Optional[str] = Header(None)):
    if authorization and authorization.startswith("Bearer "):
        auth.revoke_token(authorization[7:])
    return None

