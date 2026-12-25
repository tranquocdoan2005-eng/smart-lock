from fastapi import APIRouter, HTTPException, Header, Depends, Query
from typing import Optional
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


def _serialize_user(u):
    return {
        "id": u.id,
        "username": u.username,
        "role": u.role,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }


@router.get("", response_model=dict)
def list_users(
    q: Optional[str] = Query(None),
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    users = crud.list_users(db, q=q)
    return {
        "items": [_serialize_user(u) for u in users],
        "next_cursor": None,
    }


@router.post("", response_model=schemas.UserOut, status_code=201)
def create_user(
    req: schemas.UserCreate,
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    username = req.username.strip()
    if not username or len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Tai khoan khong hop le hoac mat khau < 6 ky tu")
    if req.role not in ("admin", "operator"):
        raise HTTPException(status_code=400, detail="Vai tro phai la admin hoac operator")
    if crud.get_user(db, username):
        raise HTTPException(status_code=409, detail="Tai khoan da ton tai")
    password_hash = auth.hash_password(req.password)
    user = crud.create_user(db, username, password_hash, req.role)
    return _serialize_user(user)


@router.patch("/{user_id}", response_model=schemas.UserOut)
def update_user(
    user_id: str,
    req: schemas.UserUpdate,
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    target = crud.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Khong tim thay nguoi dung")

    new_role = req.role
    if new_role is not None:
        if new_role not in ("admin", "operator"):
            raise HTTPException(status_code=400, detail="Vai tro phai la admin hoac operator")
        if target.role == "admin" and new_role != "admin" and crud.count_admins(db) <= 1:
            raise HTTPException(status_code=400, detail="Khong the ha quyen admin cuoi cung")

    password_hash = None
    if req.password is not None and req.password != "":
        if len(req.password) < 6:
            raise HTTPException(status_code=400, detail="Mat khau phai it nhat 6 ky tu")
        password_hash = auth.hash_password(req.password)

    updated = crud.update_user(db, user_id, role=new_role, password_hash=password_hash)
    return _serialize_user(updated)


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: str,
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    target = crud.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Khong tim thay nguoi dung")
    if target.username == current_admin.get("sub"):
        raise HTTPException(status_code=400, detail="Khong the tu xoa tai khoan dang dang nhap")
    if target.role == "admin" and crud.count_admins(db) <= 1:
        raise HTTPException(status_code=400, detail="Khong the xoa admin cuoi cung")
    crud.delete_user(db, user_id)
    return None
