from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional, List
import uuid
from app import schemas, auth, crud
from app.database import SessionLocal

router = APIRouter(prefix="/users", tags=["users"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_admin(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Het phien hoac chua dang nhap")
    token = authorization[7:]
    data = auth.verify_token(token)
    if not data:
        raise HTTPException(status_code=401, detail="Het phien hoac chua dang nhap")
    if data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Thieu quyen admin")
    return data


@router.get("", response_model=dict)
def list_users(current_admin: dict = Depends(get_current_admin), db=Depends(get_db)):
    users = crud.list_users(db)
    return {
        "items": [
            {"id": u.id, "username": u.username, "role": u.role} for u in users
        ],
        "next_cursor": None,
    }


@router.post("", response_model=schemas.UserOut)
def create_user(req: schemas.UserCreate, current_admin: dict = Depends(get_current_admin), db=Depends(get_db)):
    existing = crud.get_user(db, req.username)
    if existing:
        raise HTTPException(status_code=409, detail="Tai khoan da ton tai")
    password_hash = auth.hash_password(req.password)
    user = crud.create_user(db, req.username, password_hash, req.role)
    return {"id": user.id, "username": user.username, "role": user.role}