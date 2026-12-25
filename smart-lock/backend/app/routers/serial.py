from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
import serial.tools.list_ports
from app import schemas, auth, crud, driver_manager
from app.database import SessionLocal

router = APIRouter(prefix="/serial", tags=["serial"])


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


@router.get("/ports", response_model=dict)
def list_ports(current_admin: dict = Depends(get_current_admin)):
    ports = []
    for p in serial.tools.list_ports.comports():
        ports.append({"port": p.device, "description": p.description or ""})
    return {"items": ports}


@router.post("/connect")
def connect_serial(
    req: schemas.SerialConnectRequest,
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    driver = driver_manager.get_driver()
    if not driver:
        raise HTTPException(status_code=503, detail="Serial driver chua khoi tao")
    try:
        driver.connect(req.port, req.baudrate)
        mode = driver.get_mode()
        crud.update_device_status(db, mode=mode, connection="online")
        crud.create_event(db, {
            "event": f"serial:connected:{req.port}",
            "source": "SYSTEM",
            "actor_id": current_admin.get("sub"),
        })
        return {"status": "connected", "port": req.port, "mode": mode}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Khong the mo COM: {str(e)}")


@router.post("/disconnect", status_code=204)
def disconnect_serial(
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    driver = driver_manager.get_driver()
    if driver:
        driver.disconnect()
        crud.update_device_status(db, mode=driver.get_mode(), connection="offline")
        crud.create_event(db, {
            "event": "serial:disconnected",
            "source": "SYSTEM",
            "actor_id": current_admin.get("sub"),
        })
    return None
