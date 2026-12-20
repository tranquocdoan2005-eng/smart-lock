import time
import random
import threading
from typing import Optional, Dict, Any
from app.serial_driver import SerialDriver


class MockDriver(SerialDriver):
    """
    Mock driver simulating Arduino hardware.
    Data is clearly labeled as mock and separated from real hardware data.
    """

    def __init__(self):
        self._connected = False
        self._mode = "mock"
        self._pin = "123456"  # simulated EEPROM pin
        self._door = "closed"
        self._bolt = "locked"
        self._failed_attempts = 0
        self._lockout_until = 0.0
        self._alarm = "none"
        self._distance_outside = 100
        self._distance_inside = None
        self._pending_commands: Dict[str, dict] = {}
        self._lock = threading.Lock()
        self._telemetry_callback = None

    def connect(self, port: str, baudrate: int = 115200) -> None:
        with self._lock:
            self._connected = True

    def disconnect(self) -> None:
        with self._lock:
            self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def get_mode(self) -> str:
        return self._mode

    def send_command(self, command_id: str, cmd: str, **payload) -> None:
        with self._lock:
            if not self._connected:
                return

            now = time.time()

            # Check lockout
            if now < self._lockout_until:
                self._pending_commands[command_id] = {
                    "status": "failed",
                    "code": "LOCKOUT",
                    "message": "Bi khoa tam",
                }
                return

            if cmd == "unlock":
                pin = payload.get("pin", "")
                if not pin.isdigit() or len(pin) < 4 or len(pin) > 8:
                    self._pending_commands[command_id] = {
                        "status": "failed",
                        "code": "INVALID_PIN_FORMAT",
                        "message": "PIN khong hop le",
                    }
                    return
                if pin == self._pin:
                    self._door = "open"
                    self._bolt = "unlocked"
                    self._failed_attempts = 0
                    self._pending_commands[command_id] = {
                        "status": "succeeded",
                        "code": "UNLOCKED",
                        "message": "Da ra lenh mo chot",
                    }
                    # Auto-lock after 5 seconds if door closed (simulated)
                    threading.Timer(5.0, self._auto_lock).start()
                else:
                    self._failed_attempts += 1
                    if self._failed_attempts >= 3:
                        self._lockout_until = now + 30
                    self._pending_commands[command_id] = {
                        "status": "failed",
                        "code": "AUTH_FAILED",
                        "message": "Sai PIN",
                    }

            elif cmd == "lock":
                if self._door == "open":
                    self._pending_commands[command_id] = {
                        "status": "failed",
                        "code": "DOOR_OPEN",
                        "message": "Cua mo, khong the khoa",
                    }
                else:
                    self._bolt = "locked"
                    self._pending_commands[command_id] = {
                        "status": "succeeded",
                        "code": "LOCKED",
                        "message": "Da ra lenh khoa cua",
                    }

            elif cmd == "change_pin":
                old_pin = payload.get("old_pin", "")
                new_pin = payload.get("new_pin", "")
                if old_pin == self._pin and new_pin.isdigit() and 4 <= len(new_pin) <= 8:
                    self._pin = new_pin
                    self._pending_commands[command_id] = {
                        "status": "succeeded",
                        "code": "PIN_CHANGED",
                        "message": "Da doi PIN",
                    }
                else:
                    self._pending_commands[command_id] = {
                        "status": "failed",
                        "code": "AUTH_FAILED",
                        "message": "PIN cu khong chinh xac",
                    }

            elif cmd == "status":
                self._pending_commands[command_id] = {
                    "status": "succeeded",
                    "code": "STATUS",
                    "message": "Trang thai thiet bi",
                }

    def read_telemetry(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            now = time.time()
            lockout_remaining = max(0, int(self._lockout_until - now)) if now < self._lockout_until else 0
            return {
                "type": "telemetry",
                "door": self._door,
                "bolt_commanded": self._bolt,
                "failed_attempts": self._failed_attempts,
                "lockout_remaining_s": lockout_remaining,
                "distance_outside_cm": self._distance_outside,
                "distance_inside_cm": self._distance_inside,
                "alarm": self._alarm,
            }

    def get_pending_result(self, command_id: str) -> Optional[dict]:
        with self._lock:
            return self._pending_commands.get(command_id)

    def _auto_lock(self):
        with self._lock:
            if self._door == "closed":
                self._bolt = "locked"

    def simulate_event(self, event: str, source: str = "KEYPAD", actor_id: str = None, request_id: str = None):
        """Used by mock terminal tool to inject events."""
        return {
            "type": "event",
            "event": event,
            "source": source,
            "actor_id": actor_id,
            "request_id": request_id,
        }