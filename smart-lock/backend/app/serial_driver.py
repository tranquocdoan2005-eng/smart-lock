from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class SerialDriver(ABC):
    """Abstract interface for serial communication with Arduino."""

    @abstractmethod
    def connect(self, port: str, baudrate: int = 115200) -> None:
        ...

    @abstractmethod
    def disconnect(self) -> None:
        ...

    @abstractmethod
    def is_connected(self) -> bool:
        ...

    @abstractmethod
    def send_command(self, command_id: str, cmd: str, **payload) -> None:
        ...

    @abstractmethod
    def read_telemetry(self) -> Optional[Dict[str, Any]]:
        ...

    @abstractmethod
    def get_mode(self) -> str:
        """Return 'hardware' or 'mock'"""
        ...