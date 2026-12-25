import os
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base, SessionLocal
from app import auth as auth_service, crud, driver_manager
from app.routers import auth, device, commands, events, serial, users

APP_TITLE = "SmartLock Backend"
APP_VERSION = "1.1.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    driver = driver_manager.init_driver()
    db = SessionLocal()
    try:
        crud.update_device_status(
            db,
            mode=driver.get_mode(),
            connection="online" if driver.is_connected() else "offline",
        )
    finally:
        db.close()
    yield


app = FastAPI(title=APP_TITLE, version=APP_VERSION, lifespan=lifespan)

# CORS: cho phep Flutter Web (localhost:7357) goi API tu origin khac
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:7357", "http://127.0.0.1:7357"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check MUST be declared before static "/" mount
@app.get("/api/v1/health")
def health():
    driver = driver_manager.get_driver()
    return {
        "status": "ok",
        "version": APP_VERSION,
        "mode": driver.get_mode() if driver else "unknown",
        "connected": driver.is_connected() if driver else False,
    }


def _require_admin(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Het phien hoac chua dang nhap")
    data = auth_service.verify_token(authorization[7:])
    if not data:
        raise HTTPException(status_code=401, detail="Het phien hoac chua dang nhap")
    if data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Thieu quyen admin")
    return data


@app.get("/api/v1/admin/stats")
def admin_stats(_: dict = Depends(_require_admin)):
    db = SessionLocal()
    try:
        return crud.get_admin_stats(db)
    finally:
        db.close()


# Include API routers (all under /api/v1)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(device.router, prefix="/api/v1")
app.include_router(commands.router, prefix="/api/v1")
app.include_router(events.router, prefix="/api/v1")
app.include_router(serial.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")

# Serve Web UI from FastAPI (same origin)
WEB_DIR = os.path.join(os.path.dirname(__file__), "..", "web")
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
