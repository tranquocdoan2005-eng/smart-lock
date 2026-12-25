from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# Auth
class LoginRequest(BaseModel):
    username: str
    password: str
    client: str  # WEB | MOBILE | DESKTOP


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 28800
    user: dict


# Device status
class DeviceStatusResponse(BaseModel):
    device_id: str
    mode: str
    connection: str
    door: str
    bolt_commanded: str
    lockout_remaining_s: int
    failed_attempts: int
    distance_outside_cm: Optional[int]
    distance_inside_cm: Optional[int]
    alarm: str
    updated_at: str


# Commands
class UnlockRequest(BaseModel):
    request_id: str
    pin: str


class LockRequest(BaseModel):
    request_id: str


class ChangePinRequest(BaseModel):
    request_id: str
    old_pin: str
    new_pin: str


class CommandResult(BaseModel):
    request_id: str
    status: str  # pending | succeeded | failed | timed_out
    code: Optional[str] = None
    message: Optional[str] = None


# Events
class EventItem(BaseModel):
    id: str
    device_id: str
    timestamp: str
    event: str
    source: str
    actor_id: Optional[str] = None
    request_id: Optional[str] = None


class EventsResponse(BaseModel):
    items: List[EventItem]
    next_cursor: Optional[str] = None


# Serial (Admin)
class SerialPort(BaseModel):
    port: str
    description: Optional[str] = None


class SerialConnectRequest(BaseModel):
    port: str
    baudrate: int = 115200


# Users (Admin)
class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "operator"


class UserUpdate(BaseModel):
    role: Optional[str] = None
    password: Optional[str] = None


class UserOut(BaseModel):
    id: str
    username: str
    role: str
    created_at: Optional[str] = None


# Auth register
class RegisterRequest(BaseModel):
    username: str
    password: str
    confirm_password: str
    client: str = "WEB"