import csv
import io
from fastapi import APIRouter, HTTPException, Header, Depends, Query
from fastapi.responses import StreamingResponse
from typing import Optional
from app import schemas, auth, crud
from app.database import SessionLocal

router = APIRouter(prefix="/events", tags=["events"])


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


@router.get("/export")
def export_events_csv(
    source: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    limit: int = Query(500, le=2000),
    current_admin: dict = Depends(get_current_admin),
    db=Depends(get_db),
):
    items, _ = crud.get_events(db, limit=limit, source=source, q=q)
    buf = io.StringIO()
    buf.write("\ufeff")  # UTF-8 BOM for Excel
    writer = csv.writer(buf)
    writer.writerow(["ID", "Device", "Timestamp", "Event", "Source", "Actor", "Request ID"])
    for e in items:
        writer.writerow([
            e.id,
            e.device_id,
            e.timestamp.isoformat() if e.timestamp else "",
            e.event,
            e.source,
            e.actor_id or "",
            e.request_id or "",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=smartlock_events.csv"},
    )


@router.get("", response_model=schemas.EventsResponse)
def list_events(
    limit: int = Query(50, le=100),
    before_id: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items, next_cursor = crud.get_events(db, limit=limit, before_id=before_id, source=source, q=q)
    return {
        "items": [
            {
                "id": e.id,
                "device_id": e.device_id,
                "timestamp": e.timestamp.isoformat() if e.timestamp else "",
                "event": e.event,
                "source": e.source,
                "actor_id": e.actor_id,
                "request_id": e.request_id,
            }
            for e in items
        ],
        "next_cursor": next_cursor,
    }
