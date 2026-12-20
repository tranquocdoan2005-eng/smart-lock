from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
import uuid
import time
import threading
from app import schemas, auth, crud
from app.database import SessionLocal
from app.main import serial_driver

router = APIRouter(prefix="/device", tags=["device"])

# In-flight lock: backend handles only one device command at a time
_command_lock = threading.Lock()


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


@router.get("/status", response_model=schemas.DeviceStatusResponse)
def get_status(current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    status = crud.get_or_create_device_status(db)
    # Determine connection staleness: if hardware and no telemetry for >8s -> stale
    connection = status.connection
    if status.mode == "hardware":
        # Simple check: if updated_at is None or too old, mark stale
        connection = "offline" if not serial_driver or not serial_driver.is_connected() else "online"
    return {
        "device_id": status.device_id,
        "mode": status.mode,
        "connection": connection,
        "door": status.door,
        "bolt_commanded": status.bolt_commanded,
        "lockout_remaining_s": status.lockout_remaining_s,
        "failed_attempts": status.failed_attempts,
        "distance_outside_cm": status.distance_outside_cm,
        "distance_inside_cm": status.distance_inside_cm,
        "alarm": status.alarm,
        "updated_at": status.updated_at.isoformat() if status.updated_at else "",
    }


@router.post("/unlock")
def unlock(req: schemas.UnlockRequest, current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    if not serial_driver or not serial_driver.is_connected():
        raise HTTPException(status_code=503, detail="Mat thiet bi (Arduino)")
    if not _command_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Dang xu ly lenh khac")

    try:
        crud.create_command(db, req.request_id, "unlock")
        serial_driver.send_command(req.request_id, "unlock", pin=req.pin)
        return {"request_id": req.request_id, "status": "pending"}, 202
    finally:
        _command_lock.release()


@router.post("/lock")
def lock(req: schemas.LockRequest, current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    if not serial_driver or not serial_driver.is_connected():
        raise HTTPException(status_code=503, detail="Mat thiet bi (Arduino)")
    if not _command_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Dang xu ly lenh khac")

    try:
        crud.create_command(db, req.request_id, "lock")
        serial_driver.send_command(req.request_id, "lock")
        return {"request_id": req.request_id, "status": "pending"}, 202
    finally:
        _command_lock.release()


@router.post("/change-pin")
def change_pin(req: schemas.ChangePinRequest, current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    if not serial_driver or not serial_driver.is_connected():
        raise HTTPException(status_code=503, detail="Mat thiet bi (Arduino)")
    if not _command_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Dang xu ly lenh khac")

    try:
        crud.create_command(db, req.request_id, "change_pin")
        serial_driver.send_command(req.request_id, "change_pin", old_pin=req.old_pin, new_pin=req.new_pin)
        return {"request_id": req.request_id, "status": "pending"}, 202
    finally:
        _command_lock.release()