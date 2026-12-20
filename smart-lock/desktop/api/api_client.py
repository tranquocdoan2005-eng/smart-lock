"""API client Desktop - goi HTTP den Backend, tach khoi UI"""
import requests
from typing import Optional, Dict, Any, List


class ApiError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API error {status_code}: {detail}")


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None
        self.timeout = 10

    def headers(self) -> Dict[str, str]:
        h = {}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def _handle_error(self, response: requests.Response) -> None:
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text
        raise ApiError(response.status_code, detail)

    # --- Auth ---
    def login(self, username: str, password: str, client: str = "DESKTOP") -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base_url}/api/v1/auth/login",
            json={"username": username, "password": password, "client": client},
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            self._handle_error(resp)
        data = resp.json()
        self.token = data.get("access_token")
        return data

    def logout(self) -> None:
        if not self.token:
            return
        try:
            requests.post(
                f"{self.base_url}/api/v1/auth/logout",
                headers=self.headers(),
                timeout=self.timeout,
            )
        except Exception:
            pass
        self.token = None

    # --- Device ---
    def get_status(self) -> Dict[str, Any]:
        resp = requests.get(
            f"{self.base_url}/api/v1/device/status",
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            self._handle_error(resp)
        return resp.json()

    def unlock(self, request_id: str, pin: str) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base_url}/api/v1/device/unlock",
            json={"request_id": request_id, "pin": pin},
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code not in (200, 202):
            self._handle_error(resp)
        return resp.json()

    def lock(self, request_id: str) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base_url}/api/v1/device/lock",
            json={"request_id": request_id},
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code not in (200, 202):
            self._handle_error(resp)
        return resp.json()

    def change_pin(self, request_id: str, old_pin: str, new_pin: str) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base_url}/api/v1/device/change-pin",
            json={"request_id": request_id, "old_pin": old_pin, "new_pin": new_pin},
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code not in (200, 202):
            self._handle_error(resp)
        return resp.json()

    # --- Commands ---
    def get_command_result(self, request_id: str) -> Dict[str, Any]:
        resp = requests.get(
            f"{self.base_url}/api/v1/commands/{request_id}",
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            self._handle_error(resp)
        return resp.json()

    # --- Events ---
    def get_events(self, limit: int = 50, before_id: Optional[str] = None) -> Dict[str, Any]:
        params: Dict[str, Any] = {"limit": limit}
        if before_id:
            params["before_id"] = before_id
        resp = requests.get(
            f"{self.base_url}/api/v1/events",
            params=params,
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            self._handle_error(resp)
        return resp.json()

    # --- Serial (Admin) ---
    def get_serial_ports(self) -> List[Dict[str, str]]:
        resp = requests.get(
            f"{self.base_url}/api/v1/serial/ports",
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            self._handle_error(resp)
        return resp.json().get("items", [])

    def connect_serial(self, port: str, baudrate: int = 115200) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base_url}/api/v1/serial/connect",
            json={"port": port, "baudrate": baudrate},
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            self._handle_error(resp)
        return resp.json()

    def disconnect_serial(self) -> None:
        resp = requests.post(
            f"{self.base_url}/api/v1/serial/disconnect",
            headers=self.headers(),
            timeout=self.timeout,
        )
        if resp.status_code not in (200, 204):
            self._handle_error(resp)