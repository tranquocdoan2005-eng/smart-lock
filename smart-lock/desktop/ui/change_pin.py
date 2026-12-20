"""Man hinh Doi PIN Desktop"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFrame, QMessageBox
from PySide6.QtCore import Qt
from desktop.api.api_client import ApiError
import uuid


class ChangePinWidget(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api_client = api_client
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(20)

        title = QLabel("Doi PIN")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        self.card = QFrame()
        self.card.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        card_layout = QVBoxLayout(self.card)

        self.old_pin_input = QLineEdit()
        self.old_pin_input.setPlaceholderText("PIN cu")
        self.old_pin_input.setEchoMode(QLineEdit.Password)
        self.old_pin_input.setFixedHeight(48)
        card_layout.addWidget(self.old_pin_input)

        self.new_pin_input = QLineEdit()
        self.new_pin_input.setPlaceholderText("PIN moi")
        self.new_pin_input.setEchoMode(QLineEdit.Password)
        self.new_pin_input.setFixedHeight(48)
        card_layout.addWidget(self.new_pin_input)

        self.confirm_pin_input = QLineEdit()
        self.confirm_pin_input.setPlaceholderText("Xac nhan PIN moi")
        self.confirm_pin_input.setEchoMode(QLineEdit.Password)
        self.confirm_pin_input.setFixedHeight(48)
        card_layout.addWidget(self.confirm_pin_input)

        self.change_btn = QPushButton("Doi PIN")
        self.change_btn.setFixedHeight(48)
        self.change_btn.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; border-radius: 12px; font-size: 14px;")
        self.change_btn.clicked.connect(self._do_change_pin)
        card_layout.addWidget(self.change_btn)

        layout.addWidget(self.card)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #DC2626; font-size: 12px;")
        layout.addWidget(self.error_label)

        layout.addStretch()

    def _do_change_pin(self):
        old_pin = self.old_pin_input.text().strip()
        new_pin = self.new_pin_input.text().strip()
        confirm_pin = self.confirm_pin_input.text().strip()

        if not old_pin or not new_pin or not confirm_pin:
            self.error_label.setText("Vui long nhap day du thong tin")
            return
        if new_pin != confirm_pin:
            self.error_label.setText("PIN moi va xac nhan khong khop")
            return

        request_id = str(uuid.uuid4())
        try:
            self.api_client.change_pin(request_id, old_pin, new_pin)
            self.error_label.setText("")
            QMessageBox.information(self, "Dang xu ly", "Yeu qua doi PIN da duoc gui. Vui long kiem tra ket qua o lich su su kien.")
            self.old_pin_input.clear()
            self.new_pin_input.clear()
            self.confirm_pin_input.clear()
        except ApiError as e:
            self.error_label.setText(f"Loi: {e.detail}")
        except Exception as e:
            self.error_label.setText(f"Loi ket noi: {str(e)}")