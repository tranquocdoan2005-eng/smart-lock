from fastapi import APIRouter, HTTPException, Header, Depends
from fastapi.responses import JSONResponse
from typing import Optional
import threading
from app import schemas, auth, crud, driver_manager
from app.database import SessionLocal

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


def _sync_telemetry(db):
    driver = driver_manager.get_driver()
    if driver and driver.is_connected():
        t = driver.read_telemetry()
        if t:
            crud.update_device_status(
                db,
                mode=driver.get_mode(),
                connection="online",
                door=t.get("door", "unknown"),
                bolt_commanded=t.get("bolt_commanded", "unknown"),
                lockout_remaining_s=t.get("lockout_remaining_s", 0),
                failed_attempts=t.get("failed_attempts", 0),
                distance_outside_cm=t.get("distance_outside_cm"),
                distance_inside_cm=t.get("distance_inside_cm"),
                alarm=t.get("alarm", "none"),
            )
    else:
        mode = driver.get_mode() if driver else "mock"
        crud.update_device_status(db, mode=mode, connection="offline")


def _record_result(db, request_id: str, cmd: str, actor: str, driver):
    result = driver.get_pending_result(request_id)
    if result:
        status = result.get("status", "pending")
        code = result.get("code")
        message = result.get("message")
        crud.update_command(db, request_id, status=status, code=code, message=message)
        crud.create_event(db, {
            "event": f"{cmd}:{code or status}",
            "source": "WEB",
            "actor_id": actor,
            "request_id": request_id,
        })
        _sync_telemetry(db)
        return status
    return "pending"


@router.get("/status", response_model=schemas.DeviceStatusResponse)
def get_status(current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    _sync_telemetry(db)
    status = crud.get_or_create_device_status(db)
    return {
        "device_id": status.device_id,
        "mode": status.mode or "mock",
        "connection": status.connection or "offline",
        "door": status.door or "unknown",
        "bolt_commanded": status.bolt_commanded or "unknown",
        "lockout_remaining_s": status.lockout_remaining_s or 0,
        "failed_attempts": status.failed_attempts or 0,
        "distance_outside_cm": status.distance_outside_cm,
        "distance_inside_cm": status.distance_inside_cm,
        "alarm": status.alarm or "none",
        "updated_at": status.updated_at.isoformat() if status.updated_at else "",
    }


@router.post("/unlock")
def unlock(req: schemas.UnlockRequest, current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    driver = driver_manager.get_driver()
    if not driver or not driver.is_connected():
        raise HTTPException(status_code=503, detail="Mat ket noi thiet bi")
    if not _command_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Dang xu ly lenh khac")

    try:
        if crud.get_command(db, req.request_id):
            existing = crud.get_command(db, req.request_id)
            return JSONResponse(
                content={"request_id": existing.id, "status": existing.status},
                status_code=202,
            )
        crud.create_command(db, req.request_id, "unlock")
        driver.send_command(req.request_id, "unlock", pin=req.pin)
        _record_result(db, req.request_id, "unlock", current_user.get("sub", "user"), driver)
        return JSONResponse(content={"request_id": req.request_id, "status": "pending"}, status_code=202)
    finally:
        _command_lock.release()


@router.post("/lock")
def lock(req: schemas.LockRequest, current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    driver = driver_manager.get_driver()
    if not driver or not driver.is_connected():
        raise HTTPException(status_code=503, detail="Mat ket noi thiet bi")
    if not _command_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Dang xu ly lenh khac")

    try:
        if crud.get_command(db, req.request_id):
            existing = crud.get_command(db, req.request_id)
            return JSONResponse(
                content={"request_id": existing.id, "status": existing.status},
                status_code=202,
            )
        crud.create_command(db, req.request_id, "lock")
        driver.send_command(req.request_id, "lock")
        _record_result(db, req.request_id, "lock", current_user.get("sub", "user"), driver)
        return JSONResponse(content={"request_id": req.request_id, "status": "pending"}, status_code=202)
    finally:
        _command_lock.release()


@router.post("/change-pin")
def change_pin(req: schemas.ChangePinRequest, current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    driver = driver_manager.get_driver()
    if not driver or not driver.is_connected():
        raise HTTPException(status_code=503, detail="Mat ket noi thiet bi")
    if not _command_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Dang xu ly lenh khac")

    try:
        if crud.get_command(db, req.request_id):
            existing = crud.get_command(db, req.request_id)
            return JSONResponse(
                content={"request_id": existing.id, "status": existing.status},
                status_code=202,
            )
        crud.create_command(db, req.request_id, "change_pin")
        driver.send_command(req.request_id, "change_pin", old_pin=req.old_pin, new_pin=req.new_pin)
        _record_result(db, req.request_id, "change_pin", current_user.get("sub", "user"), driver)
        return JSONResponse(content={"request_id": req.request_id, "status": "pending"}, status_code=202)
    finally:
        _command_lock.release()
