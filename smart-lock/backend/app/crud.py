from sqlalchemy.orm import Session
from app import models


def get_or_create_device_status(db: Session):
    status = db.query(models.DeviceStatus).first()
    if not status:
        status = models.DeviceStatus(
            device_id="door-01",
            mode="mock",
            connection="offline",
            door="unknown",
            bolt_commanded="unknown",
        )
        db.add(status)
        db.commit()
        db.refresh(status)
    return status


def update_device_status(db: Session, **kwargs):
    status = get_or_create_device_status(db)
    for key, value in kwargs.items():
        if hasattr(status, key):
            setattr(status, key, value)
    db.commit()
    db.refresh(status)
    return status


def create_command(db: Session, request_id: str, cmd: str):
    cmd_obj = models.Command(id=request_id, cmd=cmd, status="pending")
    db.add(cmd_obj)
    db.commit()
    db.refresh(cmd_obj)
    return cmd_obj


def get_command(db: Session, request_id: str):
    return db.query(models.Command).filter(models.Command.id == request_id).first()


def update_command(db: Session, request_id: str, status: str, code: str = None, message: str = None):
    cmd = get_command(db, request_id)
    if cmd:
        cmd.status = status
        cmd.code = code
        cmd.message = message
        db.commit()
        db.refresh(cmd)
    return cmd


def create_event(db: Session, event_data: dict):
    event = models.Event(**event_data)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_events(db: Session, limit: int = 50, before_id: str = None):
    query = db.query(models.Event).order_by(models.Event.created_at.desc())
    if before_id:
        query = query.filter(models.Event.id < before_id)
    items = query.limit(limit).all()
    next_cursor = items[-1].id if len(items) == limit else None
    return items, next_cursor


def get_user(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def create_user(db: Session, username: str, password_hash: str, role: str = "operator"):
    import uuid
    user = models.User(id=str(uuid.uuid4()), username=username, password_hash=password_hash, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session):
    return db.query(models.User).all()