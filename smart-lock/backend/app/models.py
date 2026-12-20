from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(16), nullable=False, default="operator")  # admin | operator
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class DeviceStatus(Base):
    __tablename__ = "device_status"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(64), default="door-01")
    mode = Column(String(16))  # hardware | mock
    connection = Column(String(16))  # online | offline | stale
    door = Column(String(16))  # closed | open | unknown
    bolt_commanded = Column(String(16))  # locked | unlocked | unknown
    lockout_remaining_s = Column(Integer, default=0)
    failed_attempts = Column(Integer, default=0)
    distance_outside_cm = Column(Integer, nullable=True)
    distance_inside_cm = Column(Integer, nullable=True)
    alarm = Column(String(32), default="none")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Command(Base):
    __tablename__ = "commands"

    id = Column(String(36), primary_key=True, index=True)  # request_id UUID
    cmd = Column(String(32), nullable=False)  # unlock | lock | change_pin
    status = Column(String(16), default="pending")  # pending | succeeded | failed | timed_out
    code = Column(String(32), nullable=True)
    message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Event(Base):
    __tablename__ = "events"

    id = Column(String(36), primary_key=True, index=True)
    device_id = Column(String(64), default="door-01")
    timestamp = Column(DateTime(timezone=True))
    event = Column(String(64), nullable=False)
    source = Column(String(16), nullable=False)  # KEYPAD | WEB | MOBILE | DESKTOP | SYSTEM
    actor_id = Column(String(36), nullable=True)
    request_id = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())