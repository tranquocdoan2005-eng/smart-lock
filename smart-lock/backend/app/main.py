import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base
from app.routers import auth, device, commands, events, serial, users

APP_TITLE = "Nhat Lock Backend"
APP_VERSION = "1.0.0"

app = FastAPI(title=APP_TITLE, version=APP_VERSION)

# Create database tables
Base.metadata.create_all(bind=engine)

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

# Serial driver is initialized in lifespan / startup via dependencies
serial_driver = None


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "version": APP_VERSION}