"""Man hinh Ket noi thiet bi (chỉ admin) Desktop"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox, QFrame, QHBoxLayout, QMessageBox
)
from PySide6.QtCore import Qt
from desktop.api.api_client import ApiError


class ConnectionWidget(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api_client = api_client
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(20)

        title = QLabel("Ket noi thiet bi (Serial)")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        # Port selection card
        self.card = QFrame()
        self.card.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        card_layout = QVBoxLayout(self.card)

        port_row = QHBoxLayout()
        port_row.addWidget(QLabel("Cong COM:"))
        self.port_combo = QComboBox()
        self.port_combo.setFixedHeight(40)
        port_row.addWidget(self.port_combo)
        self.refresh_btn = QPushButton("Cap nhat danh sach")
        self.refresh_btn.setFixedHeight(40)
        self.refresh_btn.clicked.connect(self.refresh_ports)
        port_row.addWidget(self.refresh_btn)
        card_layout.addLayout(port_row)

        baud_row = QHBoxLayout()
        baud_row.addWidget(QLabel("Baudrate:"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["115200"])
        self.baud_combo.setFixedHeight(40)
        baud_row.addWidget(self.baud_combo)
        baud_row.addStretch()
        card_layout.addLayout(baud_row)

        btn_row = QHBoxLayout()
        self.connect_btn = QPushButton("Ket noi")
        self.connect_btn.setFixedHeight(48)
        self.connect_btn.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; border-radius: 12px; font-size: 14px;")
        self.connect_btn.clicked.connect(self._do_connect)
        btn_row.addWidget(self.connect_btn)

        self.disconnect_btn = QPushButton("Ngat ket noi")
        self.disconnect_btn.setFixedHeight(48)
        self.disconnect_btn.setStyleSheet("background-color: #DC2626; color: white; font-weight: bold; border-radius: 12px; font-size: 14px;")
        self.disconnect_btn.clicked.connect(self._do_disconnect)
        btn_row.addWidget(self.disconnect_btn)
        card_layout.addLayout(btn_row)

        layout.addWidget(self.card)

        self.status_label = QLabel("Chua ket noi")
        self.status_label.setStyleSheet("font-size: 14px; color: #64748B;")
        layout.addWidget(self.status_label)

        layout.addStretch()

    def refresh_ports(self):
        try:
            ports = self.api_client.get_serial_ports()
            self.port_combo.clear()
            for p in ports:
                self.port_combo.addItem(f"{p['port']} - {p.get('description', '')}", p['port'])
            if not ports:
                self.port_combo.addItem("Khong tim cong COM nao", None)
            self.status_label.setText(f"Tim thay {len(ports)} cong COM")
        except ApiError as e:
            self.status_label.setText(f"Loi: {e.detail}")
        except Exception as e:
            self.status_label.setText(f"Loi ket noi: {str(e)}")

    def _do_connect(self):
        port = self.port_combo.currentData()
        baudrate = int(self.baud_combo.currentText())
        if not port:
            QMessageBox.warning(self, "Loi", "Vui long chon cong COM")
            return
        try:
            self.api_client.connect_serial(port, baudrate)
            self.status_label.setText(f"Da ket noi {port}")
            QMessageBox.information(self, "Thanh cong", f"Da ket noi den {port}")
        except ApiError as e:
            QMessageBox.critical(self, "Loi", f"Khong the ket noi: {e.detail}")
        except Exception as e:
            QMessageBox.critical(self, "Loi", f"Loi ket noi: {str(e)}")

    def _do_disconnect(self):
        try:
            self.api_client.disconnect_serial()
            self.status_label.setText("Da ngat ket noi")
            QMessageBox.information(self, "Thanh cong", "Da ngat ket noi thiet bi")
        except ApiError as e:
            QMessageBox.critical(self, "Loi", f"Khong the ngat ket noi: {e.detail}")
        except Exception as e:
            QMessageBox.critical(self, "Loi", f"Loi: {str(e)}")