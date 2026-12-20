"""Cua so chinh Desktop - Nguoi 3 phat trien sau (da hoan thien)"""
import sys
import uuid
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QPushButton, QLabel, QFrame, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from desktop.api.api_client import ApiClient, ApiError
from desktop.api.worker import PollWorker
from desktop.ui.login import LoginWidget
from desktop.ui.control import ControlWidget
from desktop.ui.connection import ConnectionWidget
from desktop.ui.change_pin import ChangePinWidget
from desktop.ui.history import HistoryWidget
from desktop.ui.server_config import ServerConfigWidget

COLORS = {
    "background": "#F4F7FB", "surface": "#FFFFFF", "text": "#0F172A",
    "muted": "#64748B", "primary": "#2563EB", "success": "#16A34A",
    "warning": "#D97706", "danger": "#DC2626", "border": "#E2E8F0",
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nhat Lock - Desktop")
        self.resize(1000, 700)
        self.setMinimumSize(800, 600)

        self.api_client = ApiClient("http://127.0.0.1:8000")
        self.poll_worker = None
        self.current_request_id = None

        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setFixedWidth(200)
        self.sidebar.setStyleSheet(f"background-color: {COLORS['surface']}; border-right: 1px solid {COLORS['border']};")
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(16, 24, 16, 24)
        sidebar_layout.setSpacing(8)

        self.app_title = QLabel("Nhat Lock")
        self.app_title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {COLORS['primary']};")
        sidebar_layout.addWidget(self.app_title)
        sidebar_layout.addSpacing(24)

        self.nav_buttons = {}
        nav_items = [
            ("login", "Dang nhap", self._show_login),
            ("control", "Dieu khien", self._show_control),
            ("connection", "Ket noi thiet bi", self._show_connection),
            ("change_pin", "Doi PIN", self._show_change_pin),
            ("history", "Lich su su kien", self._show_history),
            ("server_config", "Cau hinh server", self._show_server_config),
        ]

        for key, label, callback in nav_items:
            btn = QPushButton(label)
            btn.setFixedHeight(40)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(self._nav_btn_style(False))
            btn.clicked.connect(callback)
            self.nav_buttons[key] = btn
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()

        self.logout_btn = QPushButton("Dang xuat")
        self.logout_btn.setFixedHeight(40)
        self.logout_btn.setCursor(Qt.PointingHandCursor)
        self.logout_btn.setStyleSheet(self._nav_btn_style(False, danger=True))
        self.logout_btn.clicked.connect(self._handle_logout)
        self.logout_btn.setVisible(False)
        sidebar_layout.addWidget(self.logout_btn)

        self.stack = QStackedWidget()

        self.login_widget = LoginWidget(self.api_client, self._on_login_success)
        self.control_widget = ControlWidget(self.api_client, self._on_command_result)
        self.connection_widget = ConnectionWidget(self.api_client)
        self.change_pin_widget = ChangePinWidget(self.api_client)
        self.history_widget = HistoryWidget(self.api_client)
        self.server_config_widget = ServerConfigWidget(self.api_client)

        self.stack.addWidget(self.login_widget)
        self.stack.addWidget(self.control_widget)
        self.stack.addWidget(self.connection_widget)
        self.stack.addWidget(self.change_pin_widget)
        self.stack.addWidget(self.history_widget)
        self.stack.addWidget(self.server_config_widget)

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.stack)

        self.stack.setCurrentWidget(self.login_widget)
        self._set_nav_active("login")

    def _apply_styles(self):
        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {COLORS['background']}; }}
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 14px;
                font-weight: 500;
                padding: 8px 16px;
            }}
            QPushButton:hover {{ background-color: #1d4ed8; }}
            QPushButton:disabled {{ background-color: #cbd5e1; }}
            QLineEdit {{
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 14px;
                background-color: {COLORS['surface']};
            }}
            QLineEdit:focus {{ border: 1px solid {COLORS['primary']}; }}
            QLabel {{ color: {COLORS['text']}; }}
        """)

    def _nav_btn_style(self, active: bool, danger: bool = False) -> str:
        if danger:
            base = COLORS['danger']; hover = "#b91c1c"
        else:
            base = COLORS['primary'] if active else "transparent"
            hover = "#1d4ed8" if active else "#f1f5f9"
        text = "white" if active or danger else COLORS['text']
        return f"""
            QPushButton {{
                background-color: {base};
                color: {text};
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 500;
                padding: 8px 12px;
                text-align: left;
            }}
            QPushButton:hover {{ background-color: {hover}; }}
        """

    def _set_nav_active(self, key: str):
        for k, btn in self.nav_buttons.items():
            btn.setStyleSheet(self._nav_btn_style(k == key))

    def _show_login(self):
        self.stack.setCurrentWidget(self.login_widget)
        self._set_nav_active("login")
        self.logout_btn.setVisible(False)
        self._stop_poll()

    def _show_control(self):
        if not self.api_client.token:
            QMessageBox.warning(self, "Chua dang nhap", "Vui long dang nhap truoc.")
            self._show_login()
            return
        self.stack.setCurrentWidget(self.control_widget)
        self._set_nav_active("control")
        self.logout_btn.setVisible(True)
        self.control_widget.refresh_status()
        self._start_poll()

    def _show_connection(self):
        if not self.api_client.token:
            QMessageBox.warning(self, "Chua dang nhap", "Vui long dang nhap truoc.")
            self._show_login()
            return
        self.stack.setCurrentWidget(self.connection_widget)
        self._set_nav_active("connection")
        self.logout_btn.setVisible(True)
        self.connection_widget.refresh_ports()
        self._stop_poll()

    def _show_change_pin(self):
        if not self.api_client.token:
            QMessageBox.warning(self, "Chua dang nhap", "Vui long dang nhap truoc.")
            self._show_login()
            return
        self.stack.setCurrentWidget(self.change_pin_widget)
        self._set_nav_active("change_pin")
        self.logout_btn.setVisible(True)
        self._stop_poll()

    def _show_history(self):
        if not self.api_client.token:
            QMessageBox.warning(self, "Chua dang nhap", "Vui long dang nhap truoc.")
            self._show_login()
            return
        self.stack.setCurrentWidget(self.history_widget)
        self._set_nav_active("history")
        self.logout_btn.setVisible(True)
        self.history_widget.refresh_events()
        self._stop_poll()

    def _show_server_config(self):
        self.stack.setCurrentWidget(self.server_config_widget)
        self._set_nav_active("server_config")
        self.logout_btn.setVisible(False)
        self._stop_poll()

    def _on_login_success(self):
        self.logout_btn.setVisible(True)
        self._show_control()

    def _handle_logout(self):
        self._stop_poll()
        self.api_client.logout()
        self._show_login()

    def _on_command_result(self, request_id: str, status: str, code: str, message: str):
        self._stop_poll()
        msg = QMessageBox(self)
        if status == "succeeded":
            msg.setIcon(QMessageBox.Information)
        else:
            msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("Ket qua lenh")
        msg.setText(f"Ma yeu cau: {request_id}\nTrang thai: {status}\nMa: {code or '-'}\nThong diep: {message or '-'}")
        msg.exec()
        self.control_widget.refresh_status()
        self._start_poll()

    def _start_poll(self):
        if self.poll_worker is None:
            self.poll_worker = PollWorker(self.api_client)
            self.poll_worker.status_updated.connect(self.control_widget.on_status_updated)
            self.poll_worker.error_occurred.connect(self._on_poll_error)
            self.poll_worker.start()

    def _stop_poll(self):
        if self.poll_worker is not None:
            self.poll_worker.stop()
            self.poll_worker = None

    def _on_poll_error(self, error_msg: str):
        print(f"[Poll error] {error_msg}")

    def closeEvent(self, event):
        self._stop_poll()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    font = QFont("Noto Sans", 10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())