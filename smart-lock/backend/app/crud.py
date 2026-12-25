import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import or_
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
            lockout_remaining_s=0,
            failed_attempts=0,
            alarm="none",
            updated_at=datetime.now(timezone.utc),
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
    status.updated_at = datetime.now(timezone.utc)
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


def list_commands(db: Session, limit: int = 50, status: str = None):
    query = db.query(models.Command).order_by(models.Command.created_at.desc())
    if status:
        query = query.filter(models.Command.status == status)
    return query.limit(limit).all()


def update_command(db: Session, request_id: str, status: str, code: str = None, message: str = None):
    cmd = get_command(db, request_id)
    if cmd:
        cmd.status = status
        cmd.code = code
        cmd.message = message
        cmd.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(cmd)
    return cmd


def create_event(db: Session, event_data: dict):
    data = dict(event_data)
    data.setdefault("id", str(uuid.uuid4()))
    data.setdefault("device_id", "door-01")
    data.setdefault("timestamp", datetime.now(timezone.utc))
    event = models.Event(**data)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_events(
    db: Session,
    limit: int = 50,
    before_id: str = None,
    source: str = None,
    q: str = None,
):
    query = db.query(models.Event).order_by(models.Event.created_at.desc(), models.Event.id.desc())
    if source:
        query = query.filter(models.Event.source == source.upper())
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                models.Event.event.ilike(like),
                models.Event.source.ilike(like),
                models.Event.actor_id.ilike(like),
                models.Event.request_id.ilike(like),
            )
        )
    if before_id:
        anchor = db.query(models.Event).filter(models.Event.id == before_id).first()
        if anchor and anchor.created_at is not None:
            query = query.filter(
                or_(
                    models.Event.created_at < anchor.created_at,
                    (models.Event.created_at == anchor.created_at) & (models.Event.id < anchor.id),
                )
            )
        else:
            query = query.filter(models.Event.id < before_id)
    items = query.limit(limit).all()
    next_cursor = items[-1].id if len(items) == limit else None
    return items, next_cursor


def get_user(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_user_by_id(db: Session, user_id: str):
    return db.query(models.User).filter(models.User.id == user_id).first()


def create_user(db: Session, username: str, password_hash: str, role: str = "operator"):
    user = models.User(id=str(uuid.uuid4()), username=username, password_hash=password_hash, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user_id: str, role: str = None, password_hash: str = None):
    user = get_user_by_id(db, user_id)
    if not user:
        return None
    if role is not None:
        user.role = role
    if password_hash is not None:
        user.password_hash = password_hash
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: str):
    user = get_user_by_id(db, user_id)
    if not user:
        return False
    db.delete(user)
    db.commit()
    return True


def count_admins(db: Session) -> int:
    return db.query(models.User).filter(models.User.role == "admin").count()


def list_users(db: Session, q: str = None):
    query = db.query(models.User).order_by(models.User.created_at.desc())
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(models.User.username.ilike(like), models.User.role.ilike(like))
        )
    return query.all()


def get_admin_stats(db: Session):
    total_users = db.query(models.User).count()
    admin_users = count_admins(db)
    total_events = db.query(models.Event).count()
    total_commands = db.query(models.Command).count()
    succeeded_commands = db.query(models.Command).filter(models.Command.status == "succeeded").count()
    failed_commands = db.query(models.Command).filter(models.Command.status == "failed").count()
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    events_today = db.query(models.Event).filter(models.Event.created_at >= today_start).count()
    return {
        "total_users": total_users,
        "admin_users": admin_users,
        "operator_users": total_users - admin_users,
        "total_events": total_events,
        "events_today": events_today,
        "total_commands": total_commands,
        "succeeded_commands": succeeded_commands,
        "failed_commands": failed_commands,
    }
