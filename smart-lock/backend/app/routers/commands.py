from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
from app import schemas, auth, crud
from app.database import SessionLocal
from app.main import serial_driver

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


@router.get("/{request_id}", response_model=schemas.CommandResult)
def get_command_result(
    request_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    # Try DB first
    cmd = crud.get_command(db, request_id)
    if cmd:
        return {
            "request_id": cmd.id,
            "status": cmd.status,
            "code": cmd.code,
            "message": cmd.message,
        }

    # Fallback: check driver pending results (mock/hardware)
    if serial_driver:
        result = serial_driver.get_pending_result(request_id)
        if result:
            return {
                "request_id": request_id,
                "status": result.get("status", "pending"),
                "code": result.get("code"),
                "message": result.get("message"),
            }

    raise HTTPException(status_code=404, detail="Khong tim thay lenh")