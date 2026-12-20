"""Man hinh Dieu khien Desktop"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QGridLayout
)
from PySide6.QtCore import Qt
from desktop.api.api_client import ApiError
import uuid


class ControlWidget(QWidget):
    def __init__(self, api_client, on_command_result):
        super().__init__()
        self.api_client = api_client
        self.on_command_result = on_command_result
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(24)

        title = QLabel("Dieu khien khoa mo cua")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        # Status card
        self.status_card = QFrame()
        self.status_card.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        self.status_card.setFixedHeight(200)
        status_layout = QVBoxLayout(self.status_card)

        self.status_label = QLabel("Dang tai trang thai...")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: 600; color: #0F172A;")
        status_layout.addWidget(self.status_label)

        self.door_label = QLabel("Cua: -")
        self.door_label.setStyleSheet("font-size: 14px; color: #64748B;")
        status_layout.addWidget(self.door_label)

        self.bolt_label = QLabel("Bulon: -")
        self.bolt_label.setStyleSheet("font-size: 14px; color: #64748B;")
        status_layout.addWidget(self.bolt_label)

        self.mode_label = QLabel("Che do: -")
        self.mode_label.setStyleSheet("font-size: 14px; color: #64748B;")
        status_layout.addWidget(self.mode_label)

        self.conn_label = QLabel("Ket noi: -")
        self.conn_label.setStyleSheet("font-size: 14px; color: #64748B;")
        status_layout.addWidget(self.conn_label)

        layout.addWidget(self.status_card)

        # Control buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(16)

        self.unlock_btn = QPushButton("Mo khoa")
        self.unlock_btn.setFixedHeight(56)
        self.unlock_btn.setStyleSheet("background-color: #16A34A; color: white; font-weight: bold; border-radius: 12px; font-size: 16px;")
        self.unlock_btn.clicked.connect(self._do_unlock)
        btn_layout.addWidget(self.unlock_btn)

        self.lock_btn = QPushButton("Dong khoa")
        self.lock_btn.setFixedHeight(56)
        self.lock_btn.setStyleSheet("background-color: #DC2626; color: white; font-weight: bold; border-radius: 12px; font-size: 16px;")
        self.lock_btn.clicked.connect(self._do_lock)
        btn_layout.addWidget(self.lock_btn)

        layout.addLayout(btn_layout)
        layout.addStretch()

    def refresh_status(self):
        try:
            status = self.api_client.get_status()
            self.on_status_updated(status)
        except ApiError as e:
            self.status_label.setText(f"Loi: {e.detail}")
        except Exception as e:
            self.status_label.setText(f"Loi ket noi: {str(e)}")

    def on_status_updated(self, status: dict):
        self.status_label.setText(f"Trang thai thiet bi")
        self.door_label.setText(f"Cua: {status.get('door', '-')}")
        self.bolt_label.setText(f"Bulon: {status.get('bolt_commanded', '-')}")
        self.mode_label.setText(f"Che do: {status.get('mode', '-')}")
        self.conn_label.setText(f"Ket noi: {status.get('connection', '-')}")

    def _do_unlock(self):
        pin, ok = self._prompt_pin("Mo khoa", "Nhap PIN de mo khoa:")
        if not ok or not pin:
            return
        request_id = str(uuid.uuid4())
        try:
            self.api_client.unlock(request_id, pin)
            self.current_request_id = request_id
            self._check_result(request_id)
        except ApiError as e:
            self._show_result(request_id, "failed", "", e.detail)
        except Exception as e:
            self._show_result(request_id, "failed", "", str(e))

    def _do_lock(self):
        request_id = str(uuid.uuid4())
        try:
            self.api_client.lock(request_id)
            self.current_request_id = request_id
            self._check_result(request_id)
        except ApiError as e:
            self._show_result(request_id, "failed", "", e.detail)
        except Exception as e:
            self._show_result(request_id, "failed", "", str(e))

    def _prompt_pin(self, title: str, label: str):
        from PySide6.QtWidgets import QInputDialog
        pin, ok = QInputDialog.getText(self, title, label, echo=QInputDialog.Password)
        return pin, ok

    def _check_result(self, request_id: str):
        from PySide6.QtCore import QTimer
        self._poll_timer = QTimer(self)
        self._poll_timer.setSingleShot(True)
        self._poll_timer.timeout.connect(lambda: self._fetch_result(request_id))
        self._poll_timer.start(3000)

    def _fetch_result(self, request_id: str):
        try:
            result = self.api_client.get_command_result(request_id)
            self._show_result(
                request_id,
                result.get("status", "pending"),
                result.get("code", ""),
                result.get("message", ""),
            )
        except ApiError as e:
            if e.status_code == 404:
                # Still pending, retry once more
                self._check_result(request_id)
            else:
                self._show_result(request_id, "failed", "", e.detail)
        except Exception as e:
            self._show_result(request_id, "failed", "", str(e))

    def _show_result(self, request_id: str, status: str, code: str, message: str):
        self.on_command_result(request_id, status, code, message)