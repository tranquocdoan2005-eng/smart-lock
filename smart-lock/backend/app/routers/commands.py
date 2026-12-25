from fastapi import APIRouter, HTTPException, Header, Depends, Query
from typing import Optional
from app import schemas, auth, crud, driver_manager
from app.database import SessionLocal

router = APIRouter(prefix="/commands", tags=["commands"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Het phien hoac chua dang nhap")
    token = authorization[7:]
    data = auth.verify_token(token)
    if not data:
        raise HTTPException(status_code=401, detail="Het phien hoac chua dang nhap")
    return data


def get_current_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Thieu quyen admin")
    return current_user


@router.get("", response_model=dict)
def list_commands(
    limit: int = Query(50, le=200),
    status: Optional[str] = Query(None),
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    items = crud.list_commands(db, limit=limit, status=status or None)
    return {
        "items": [
            {
                "id": c.id,
                "cmd": c.cmd,
                "status": c.status,
                "code": c.code,
                "message": c.message,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in items
        ]
    }


@router.get("/{request_id}", response_model=schemas.CommandResult)
def get_command_result(
    request_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    driver = driver_manager.get_driver()
    cmd = crud.get_command(db, request_id)
    if driver and cmd and cmd.status == "pending":
        result = driver.get_pending_result(request_id)
        if result:
            cmd = crud.update_command(
                db,
                request_id,
                status=result.get("status", "pending"),
                code=result.get("code"),
                message=result.get("message"),
            )

    if cmd:
        return {
            "request_id": cmd.id,
            "status": cmd.status,
            "code": cmd.code,
            "message": cmd.message,
        }

    if driver:
        result = driver.get_pending_result(request_id)
        if result:
            return {
                "request_id": request_id,
                "status": result.get("status", "pending"),
                "code": result.get("code"),
                "message": result.get("message"),
            }

    raise HTTPException(status_code=404, detail="Khong tim thay lenh")
