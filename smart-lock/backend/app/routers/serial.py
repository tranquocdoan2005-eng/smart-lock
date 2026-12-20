from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
import serial.tools.list_ports
from app import schemas, auth, crud
from app.database import SessionLocal
from app.main import serial_driver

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
def connect_serial(req: schemas.SerialConnectRequest, current_admin: dict = Depends(get_current_admin)):
    if not serial_driver:
        raise HTTPException(status_code=503, detail="Serial driver chua khoi tao")
    try:
        serial_driver.connect(req.port, req.baudrate)
        # Update DB status
        db = SessionLocal()
        try:
            crud.update_device_status(db, mode="hardware", connection="online")
        finally:
            db.close()
        return {"status": "connected", "port": req.port}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Khong the mo COM: {str(e)}")


@router.post("/disconnect", status_code=204)
def disconnect_serial(current_admin: dict = Depends(get_current_admin)):
    if serial_driver:
        serial_driver.disconnect()
        db = SessionLocal()
        try:
            crud.update_device_status(db, mode="mock", connection="offline")
        finally:
            db.close()
    return None