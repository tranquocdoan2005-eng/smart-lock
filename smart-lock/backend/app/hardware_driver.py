import json
import threading
import time
from typing import Optional, Dict, Any
import serial
from app.serial_driver import SerialDriver


class HardwareDriver(SerialDriver):
    """
    Real hardware driver communicating with Arduino UNO R4 Minima via USB Serial.
    Only the backend opens the COM port to avoid conflicts.
    """

    def __init__(self):
        self._serial: Optional[serial.Serial] = None
        self._port: Optional[str] = None
        self._baudrate: int = 115200
        self._connected = False
        self._mode = "hardware"
        self._lock = threading.Lock()
        self._pending_results: Dict[str, dict] = {}
        self._latest_telemetry: Optional[Dict[str, Any]] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_reader = threading.Event()

    def connect(self, port: str, baudrate: int = 115200) -> None:
        with self._lock:
            self.disconnect()
            self._serial = serial.Serial(port, baudrate, timeout=1)
            self._port = port
            self._baudrate = baudrate
            self._connected = True
            self._stop_reader.clear()
            self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._reader_thread.start()

    def disconnect(self) -> None:
        self._stop_reader.set()
        with self._lock:
            if self._serial and self._serial.is_open:
                try:
                    self._serial.close()
                except Exception:
                    pass
            self._serial = None
            self._connected = False

    def is_connected(self) -> bool:
        return self._connected and self._serial is not None and self._serial.is_open

    def get_mode(self) -> str:
        return self._mode

    def send_command(self, command_id: str, cmd: str, **payload) -> None:
        if not self.is_connected():
            return
        message = {"id": command_id, "cmd": cmd, **payload}
        line = json.dumps(message) + "\n"
        with self._lock:
            try:
                self._serial.write(line.encode("utf-8"))
                self._serial.flush()
            except Exception:
                self._connected = False

    def read_telemetry(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            return dict(self._latest_telemetry) if self._latest_telemetry else None

    def get_pending_result(self, command_id: str) -> Optional[dict]:
        with self._lock:
            return self._pending_results.pop(command_id, None)

    def _read_loop(self):
        while not self._stop_reader.is_set():
            if not self.is_connected():
                break
            try:
                line = self._serial.readline()
                if not line:
                    continue
                text = line.decode("utf-8").strip()
                if not text:
                    continue
                data = json.loads(text)
                msg_type = data.get("type")
                if msg_type == "result":
                    with self._lock:
                        self._pending_results[data["id"]] = data
                elif msg_type == "telemetry":
                    with self._lock:
                        self._latest_telemetry = data
                elif msg_type == "event":
                    # Events are handled by the backend event bus
                    with self._lock:
                        self._latest_telemetry = {
                            "type": "event",
                            **{k: v for k, v in data.items() if k != "type"},
                        }
            except (json.JSONDecodeError, UnicodeDecodeError, serial.SerialException):
                continue
            except Exception:
                break
        self._connected = False