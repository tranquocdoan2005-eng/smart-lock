"""Man hinh dang nhap Desktop"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QPushButton, QLabel, QMessageBox
from PySide6.QtCore import Qt
from desktop.api.api_client import ApiError


class LoginWidget(QWidget):
    def __init__(self, api_client, on_login_success):
        super().__init__()
        self.api_client = api_client
        self.on_login_success = on_login_success
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(16)
        layout.setContentsMargins(40, 40, 40, 40)

        title = QLabel("Dang nhap - Nhat Lock")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Tai khoan")
        self.username_input.setFixedHeight(48)
        layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Mat khau")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setFixedHeight(48)
        layout.addWidget(self.password_input)

        self.login_btn = QPushButton("Dang nhap")
        self.login_btn.setFixedHeight(48)
        self.login_btn.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; border-radius: 12px; font-size: 14px;")
        self.login_btn.clicked.connect(self._handle_login)
        layout.addWidget(self.login_btn)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #DC2626; font-size: 12px;")
        layout.addWidget(self.error_label)

    def _handle_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            self.error_label.setText("Vui long nhap tai khoan va mat khau")
            return
        try:
            self.api_client.login(username, password, "DESKTOP")
            self.error_label.setText("")
            self.on_login_success()
        except ApiError as e:
            self.error_label.setText(f"Loi: {e.detail}")
        except Exception as e:
            self.error_label.setText(f"Loi ket noi: {str(e)}")