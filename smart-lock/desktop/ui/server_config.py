"""Man hinh cau hinh URL backend Desktop"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFrame, QMessageBox
from PySide6.QtCore import Qt
from desktop.api.api_client import ApiClient


class ServerConfigWidget(QWidget):
    def __init__(self, api_client: ApiClient):
        super().__init__()
        self.api_client = api_client
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(20)

        title = QLabel("Cau hinh URL backend")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        self.card = QFrame()
        self.card.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        card_layout = QVBoxLayout(self.card)

        card_layout.addWidget(QLabel("Dia chi server Backend:"))

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("http://127.0.0.1:8000")
        self.url_input.setText(self.api_client.base_url)
        self.url_input.setFixedHeight(48)
        card_layout.addWidget(self.url_input)

        self.save_btn = QPushButton("Luu cau hinh")
        self.save_btn.setFixedHeight(48)
        self.save_btn.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; border-radius: 12px; font-size: 14px;")
        self.save_btn.clicked.connect(self._do_save)
        card_layout.addWidget(self.save_btn)

        layout.addWidget(self.card)

        self.hint_label = QLabel(
            "Mac dinh: http://127.0.0.1:8000\n"
            "Neu Mobile ket noi qua LAN: http://<IP-LAN>:8000 (vi du http://192.168.1.10:8000)"
        )
        self.hint_label.setStyleSheet("color: #64748B; font-size: 13px; line-height: 1.5;")
        layout.addWidget(self.hint_label)

        layout.addStretch()

    def _do_save(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Loi", "Vui long nhap URL")
            return
        if not url.startswith("http://") and not url.startswith("https://"):
            QMessageBox.warning(self, "Loi", "URL phai bat dau bang http:// hoac https://")
            return
        self.api_client.base_url = url.rstrip("/")
        QMessageBox.information(self, "Thanh cong", f"Da luu URL: {self.api_client.base_url}")