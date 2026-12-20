"""Worker poll trang thai thiet bi, khong chan main thread"""
from PySide6.QtCore import QThread, Signal
from desktop.api.api_client import ApiClient


class PollWorker(QThread):
    status_updated = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, api_client: ApiClient, interval_ms: int = 3000):
        super().__init__()
        self.api_client = api_client
        self.interval_ms = interval_ms
        self._running = False

    def run(self):
        self._running = True
        while self._running:
            try:
                status = self.api_client.get_status()
                self.status_updated.emit(status)
            except Exception as e:
                self.error_occurred.emit(str(e))
            self.msleep(self.interval_ms)

    def stop(self):
        self._running = False
        self.wait()