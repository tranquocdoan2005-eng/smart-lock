"""Man hinh Lich su Desktop"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox
from PySide6.QtCore import Qt
from desktop.api.api_client import ApiError


class HistoryWidget(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api_client = api_client
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        title = QLabel("Lich su su kien")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Thoi gian", "Su kien", "Nguon", "Nguoi thuc hien", "Ma yeu cau", "Trang thai thiet bi", "Mo ta"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                gridline-color: #F1F5F9;
            }
            QHeaderView::section {
                background-color: #F8FAFC;
                padding: 8px;
                border: none;
                font-weight: 600;
                color: #0F172A;
            }
        """)
        layout.addWidget(self.table)

        btn_layout = QVBoxLayout()
        self.refresh_btn = QPushButton("Cap nhat lich su")
        self.refresh_btn.setFixedHeight(40)
        self.refresh_btn.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; border-radius: 8px; font-size: 13px;")
        self.refresh_btn.clicked.connect(self.refresh_events)
        btn_layout.addWidget(self.refresh_btn)
        layout.addLayout(btn_layout)

    def refresh_events(self):
        try:
            data = self.api_client.get_events(limit=50)
            items = data.get("items", [])
            self.table.setRowCount(len(items))
            for row, e in enumerate(items):
                self.table.setItem(row, 0, QTableWidgetItem(e.get("timestamp", "")))
                self.table.setItem(row, 1, QTableWidgetItem(e.get("event", "")))
                self.table.setItem(row, 2, QTableWidgetItem(e.get("source", "")))
                self.table.setItem(row, 3, QTableWidgetItem(e.get("actor_id") or "-"))
                self.table.setItem(row, 4, QTableWidgetItem(e.get("request_id") or "-"))
                self.table.setItem(row, 5, QTableWidgetItem("-"))
                self.table.setItem(row, 6, QTableWidgetItem(e.get("event", "")))
        except ApiError as e:
            QMessageBox.critical(self, "Loi", f"Khong tai duoc lich su: {e.detail}")
        except Exception as e:
            QMessageBox.critical(self, "Loi", f"Loi ket noi: {str(e)}")