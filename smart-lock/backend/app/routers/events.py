from fastapi import APIRouter, HTTPException, Header, Depends, Query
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


@router.get("", response_model=schemas.EventsResponse)
def list_events(
    limit: int = Query(50, le=100),
    before_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items, next_cursor = crud.get_events(db, limit=limit, before_id=before_id)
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