import sys
import time
from datetime import datetime

from PySide6.QtCore import Qt, QRegularExpression, QTimer
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


def numeric_pin_input():
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setMaxLength(8)
    field.setPlaceholderText("Nhập 4–8 chữ số")
    field.setMinimumHeight(48)

    # Chặn chữ cái, dấu cách và ký tự đặc biệt.
    validator = QRegularExpressionValidator(
        QRegularExpression("[0-9]{0,8}"),
        field,
    )
    field.setValidator(validator)
    return field


def valid_pin(value):
    return (
        4 <= len(value) <= 8
        and all("0" <= char <= "9" for char in value)
    )


class ChangePinDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner

        self.setWindowTitle("Đổi mã PIN giả lập")
        self.resize(420, 300)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.old_pin = numeric_pin_input()
        self.new_pin = numeric_pin_input()
        self.repeat_pin = numeric_pin_input()

        form.addRow("PIN hiện tại:", self.old_pin)
        form.addRow("PIN mới:", self.new_pin)
        form.addRow("Nhập lại PIN:", self.repeat_pin)

        self.message = QLabel(
            "PIN mới chỉ được lưu trong phiên giả lập này."
        )
        self.message.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Lưu")
        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Hủy")

        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(self.message)
        layout.addWidget(buttons)

    def save(self):
        if self.owner.is_blocked():
            self.message.setText(
                "Đang tạm khóa nhập. Hãy chờ hết thời gian."
            )
            return

        old = self.old_pin.text()
        new = self.new_pin.text()
        repeat = self.repeat_pin.text()

        if not all(valid_pin(x) for x in (old, new, repeat)):
            self.message.setText(
                "Mỗi mã PIN cần có từ 4 đến 8 chữ số."
            )
            return

        if old != self.owner.demo_pin:
            self.old_pin.clear()
            self.owner.register_failure("Sai PIN khi đổi mã")

            if self.owner.is_blocked():
                self.reject()
            else:
                self.message.setText("PIN hiện tại không đúng.")
            return

        if new != repeat:
            self.message.setText("Hai lần nhập PIN mới khác nhau.")
            return

        self.owner.demo_pin = new
        self.owner.failed_attempts = 0
        self.owner.pin_input.clear()
        self.owner.add_event("Đã đổi PIN giả lập")
        self.owner.feedback.setText("Đổi PIN thành công.")
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Nhat Lock - Desktop")
        self.resize(960, 720)

        # Chỉ dùng cho bản giả lập.
        self.demo_pin = "123456"
        self.locked = True
        self.door_closed = True
        self.failed_attempts = 0

        self.blocked_until = 0.0
        self.closed_since = None

        self.number_buttons = []

        self.build_ui()
        self.apply_style()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)

        self.add_event("Khởi động bản giả lập")
        self.refresh_ui()

    def build_ui(self):
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel("Nhat Lock")
        title.setObjectName("title")

        banner = QLabel(
            "CHẾ ĐỘ GIẢ LẬP • Chưa kết nối backend hoặc Arduino"
        )
        banner.setObjectName("demoBanner")
        banner.setWordWrap(True)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.build_control_tab(), "Điều khiển")
        self.tabs.addTab(self.build_history_tab(), "Lịch sử")
        self.tabs.addTab(self.build_settings_tab(), "Cài đặt")

        layout.addWidget(title)
        layout.addWidget(banner)
        layout.addWidget(self.tabs)

        self.setCentralWidget(root)

    def build_control_tab(self):
        page = QWidget()
        page_layout = QVBoxLayout(page)

        status_row = QHBoxLayout()

        self.bolt_status = QLabel()
        self.door_status = QLabel()

        for label in (self.bolt_status, self.door_status):
            label.setObjectName("statusCard")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(65)
            status_row.addWidget(label)

        page_layout.addLayout(status_row)

        content = QHBoxLayout()
        content.setSpacing(24)

        # Bàn phím số.
        keypad_box = QGroupBox("Nhập mã PIN")
        keypad_layout = QVBoxLayout(keypad_box)

        pin_row = QHBoxLayout()

        self.pin_input = numeric_pin_input()
        self.pin_input.returnPressed.connect(self.unlock)

        self.show_pin_button = QPushButton("Hiện")
        self.show_pin_button.setCheckable(True)
        self.show_pin_button.toggled.connect(self.toggle_pin_visibility)

        pin_row.addWidget(self.pin_input)
        pin_row.addWidget(self.show_pin_button)

        keypad_layout.addLayout(pin_row)

        grid = QGridLayout()
        grid.setSpacing(8)

        keys = [
            ["1", "2", "3"],
            ["4", "5", "6"],
            ["7", "8", "9"],
            ["Xóa", "0", "OK"],
        ]

        for row, values in enumerate(keys):
            for col, text in enumerate(values):
                button = QPushButton(text)
                button.setMinimumSize(75, 48)
                button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

                if text == "Xóa":
                    button.clicked.connect(self.backspace)
                elif text == "OK":
                    button.clicked.connect(self.unlock)
                else:
                    button.clicked.connect(
                        lambda checked=False, digit=text:
                        self.append_digit(digit)
                    )

                self.number_buttons.append(button)
                grid.addWidget(button, row, col)

        keypad_layout.addLayout(grid)

        clear_button = QPushButton("Xóa toàn bộ")
        clear_button.clicked.connect(self.pin_input.clear)
        keypad_layout.addWidget(clear_button)

        # Các nút điều khiển.
        action_box = QGroupBox("Thao tác")
        action_layout = QVBoxLayout(action_box)

        self.unlock_button = QPushButton("Mở khóa")
        self.unlock_button.setObjectName("primary")
        self.unlock_button.clicked.connect(self.unlock)

        self.lock_button = QPushButton("Khóa cửa")
        self.lock_button.clicked.connect(self.lock)

        self.change_pin_button = QPushButton("Đổi mã PIN")
        self.change_pin_button.clicked.connect(self.change_pin)

        self.door_button = QPushButton()
        self.door_button.clicked.connect(self.toggle_door)

        self.countdown = QLabel()
        self.countdown.setWordWrap(True)

        self.feedback = QLabel(
            "PIN giả lập ban đầu: 123456."
        )
        self.feedback.setWordWrap(True)

        for button in (
            self.unlock_button,
            self.lock_button,
            self.change_pin_button,
            self.door_button,
        ):
            button.setMinimumHeight(48)
            action_layout.addWidget(button)

        action_layout.addWidget(self.countdown)
        action_layout.addWidget(self.feedback)
        action_layout.addStretch()

        content.addWidget(keypad_box, 1)
        content.addWidget(action_box, 1)

        page_layout.addLayout(content)

        note = QLabel(
            "Nút giả lập cánh cửa thay cho cảm biến MC-38. "
            "Các trạng thái trên màn hình không phải dữ liệu "
            "từ phần cứng thật."
        )
        note.setWordWrap(True)
        page_layout.addWidget(note)

        return page

    def build_history_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addWidget(
            QLabel("Lịch sử giả lập trong phiên hiện tại")
        )

        self.history = QTableWidget(0, 2)
        self.history.setHorizontalHeaderLabels(
            ["Thời gian", "Sự kiện"]
        )
        self.history.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.history.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.history.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.history)
        return page

    def build_settings_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()

        self.auto_lock_seconds = QSpinBox()
        self.auto_lock_seconds.setRange(1, 60)
        self.auto_lock_seconds.setValue(5)
        self.auto_lock_seconds.setSuffix(" giây")

        form.addRow(
            "Tự khóa sau khi cửa đóng:",
            self.auto_lock_seconds,
        )

        layout.addLayout(form)

        note = QLabel(
            "Cài đặt này chỉ tác động mô hình giả lập.\n"
            "Khi nối backend, cấu hình cần được đồng bộ "
            "qua API của nhóm."
        )
        note.setWordWrap(True)

        layout.addWidget(note)
        layout.addStretch()
        return page

    def append_digit(self, digit):
        if not self.is_blocked():
            self.pin_input.setText(
                (self.pin_input.text() + digit)[:8]
            )

    def backspace(self):
        self.pin_input.setText(self.pin_input.text()[:-1])

    def toggle_pin_visibility(self, visible):
        self.pin_input.setEchoMode(
            QLineEdit.EchoMode.Normal
            if visible
            else QLineEdit.EchoMode.Password
        )
        self.show_pin_button.setText(
            "Ẩn" if visible else "Hiện"
        )

    def is_blocked(self):
        return time.monotonic() < self.blocked_until

    def register_failure(self, description):
        self.failed_attempts += 1
        self.add_event(description)

        if self.failed_attempts >= 3:
            self.blocked_until = time.monotonic() + 30
            self.pin_input.clear()
            self.feedback.setText(
                "Sai 3 lần. Tạm khóa nhập trong 30 giây."
            )
            self.add_event("Bắt đầu tạm khóa nhập 30 giây")
        else:
            self.feedback.setText(
                f"Sai mã PIN: {self.failed_attempts}/3 lần."
            )

        self.refresh_ui()

    def unlock(self):
        if self.is_blocked():
            return

        pin = self.pin_input.text()
        self.pin_input.clear()

        if not valid_pin(pin):
            self.feedback.setText(
                "Mã PIN cần có từ 4 đến 8 chữ số."
            )
            return

        if pin != self.demo_pin:
            self.register_failure("Nhập sai PIN mở khóa")
            return

        self.failed_attempts = 0

        if not self.locked:
            self.feedback.setText(
                "Chốt đã mở; không gia hạn thời gian tự khóa."
            )
            return

        self.locked = False
        self.closed_since = (
            time.monotonic() if self.door_closed else None
        )

        self.feedback.setText("Đã mở chốt trong mô hình giả lập.")
        self.add_event("Mở khóa bằng PIN thành công")
        self.refresh_ui()

    def lock(self, automatic=False):
        if not self.door_closed:
            self.feedback.setText(
                "Cánh cửa đang mở. Hãy đóng cửa trước."
            )
            self.add_event("Từ chối khóa vì cửa đang mở")
            return

        if self.locked:
            self.feedback.setText("Chốt đang khóa.")
            return

        self.locked = True
        self.closed_since = None

        self.feedback.setText(
            "Đã tự khóa giả lập."
            if automatic else
            "Đã khóa cửa giả lập."
        )

        self.add_event(
            "Tự động khóa"
            if automatic else
            "Khóa bằng nút điều khiển"
        )
        self.refresh_ui()

    def toggle_door(self):
        self.door_closed = not self.door_closed

        if self.door_closed:
            self.closed_since = (
                time.monotonic() if not self.locked else None
            )
            self.add_event("Cảm biến giả lập: cửa đóng")
            self.feedback.setText("Đã giả lập đóng cánh cửa.")
        else:
            self.closed_since = None
            self.add_event("Cảm biến giả lập: cửa mở")

            if self.locked:
                self.feedback.setText(
                    "CẢNH BÁO: Cửa mở khi chốt đang khóa!"
                )
                self.add_event("Cảnh báo mở cửa khi đang khóa")
            else:
                self.feedback.setText("Đã giả lập mở cánh cửa.")

        self.refresh_ui()

    def change_pin(self):
        if self.is_blocked():
            return

        ChangePinDialog(self).exec()
        self.refresh_ui()

    def add_event(self, description):
        self.history.insertRow(0)
        self.history.setItem(
            0, 0,
            QTableWidgetItem(
                datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            ),
        )
        self.history.setItem(
            0, 1, QTableWidgetItem(description)
        )

        # Giới hạn bộ nhớ của bản thử.
        if self.history.rowCount() > 300:
            self.history.removeRow(300)

    def tick(self):
        now = time.monotonic()

        if self.blocked_until and now >= self.blocked_until:
            self.blocked_until = 0
            self.failed_attempts = 0
            self.feedback.setText(
                "Hết thời gian chờ. Bạn có thể nhập lại."
            )
            self.add_event("Kết thúc tạm khóa nhập")

        if (
            not self.locked
            and self.door_closed
            and self.closed_since is not None
        ):
            elapsed = now - self.closed_since
            if elapsed >= self.auto_lock_seconds.value():
                self.lock(automatic=True)

        self.refresh_ui()

    def refresh_ui(self):
        blocked = self.is_blocked()

        self.bolt_status.setText(
            "CHỐT: ĐANG KHÓA"
            if self.locked else
            "CHỐT: ĐÃ MỞ"
        )
        self.bolt_status.setStyleSheet(
            "color: #DC2626;"
            if self.locked else
            "color: #16A34A;"
        )

        self.door_status.setText(
            "CÁNH CỬA: ĐÓNG"
            if self.door_closed else
            "CÁNH CỬA: MỞ"
        )

        self.door_button.setText(
            "Giả lập mở cánh cửa"
            if self.door_closed else
            "Giả lập đóng cánh cửa"
        )

        self.pin_input.setEnabled(not blocked)
        self.show_pin_button.setEnabled(not blocked)
        self.unlock_button.setEnabled(not blocked)
        self.change_pin_button.setEnabled(not blocked)

        for button in self.number_buttons:
            button.setEnabled(not blocked)

        if blocked:
            remaining = max(
                1,
                int(self.blocked_until - time.monotonic() + 0.999),
            )
            self.countdown.setText(
                f"Tạm khóa nhập: còn {remaining} giây."
            )
        elif not self.locked and self.door_closed:
            elapsed = (
                time.monotonic() - self.closed_since
                if self.closed_since is not None else 0
            )
            remaining = max(
                0,
                int(
                    self.auto_lock_seconds.value()
                    - elapsed + 0.999
                ),
            )
            self.countdown.setText(
                f"Tự khóa sau {remaining} giây."
            )
        elif not self.door_closed:
            self.countdown.setText(
                "Đang chờ đóng cánh cửa."
            )
        else:
            self.countdown.setText("Hệ thống sẵn sàng.")

    def apply_style(self):
        self.setStyleSheet("""
            QMainWindow, QDialog {
                background: #F4F7FB;
            }

            QWidget {
                font-family: "Segoe UI";
                font-size: 14px;
                color: #0F172A;
            }

            QLabel#title {
                font-size: 28px;
                font-weight: bold;
            }

            QLabel#demoBanner {
                background: #FEF3C7;
                color: #92400E;
                border-radius: 8px;
                padding: 10px;
            }

            QLabel#statusCard {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                font-weight: bold;
            }

            QGroupBox {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                margin-top: 15px;
                padding: 16px;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 5px;
            }

            QLineEdit, QSpinBox {
                background: white;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 8px;
            }

            QLineEdit:focus {
                border: 2px solid #2563EB;
            }

            QPushButton {
                background: #E2E8F0;
                border: none;
                border-radius: 8px;
                padding: 10px 14px;
            }

            QPushButton:hover {
                background: #CBD5E1;
            }

            QPushButton#primary {
                background: #2563EB;
                color: white;
                font-weight: bold;
            }

            QPushButton#primary:hover {
                background: #1D4ED8;
            }

            QPushButton:disabled {
                background: #E5E7EB;
                color: #9CA3AF;
            }

            QTabWidget::pane {
                border: 1px solid #E2E8F0;
                background: #F4F7FB;
            }

            QTabBar::tab {
                padding: 12px 24px;
            }

            QTabBar::tab:selected {
                color: #2563EB;
                background: white;
            }

            QTableWidget {
                background: white;
                gridline-color: #E2E8F0;
            }

            QHeaderView::section {
                background: #E2E8F0;
                padding: 10px;
                border: none;
            }
        """)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())