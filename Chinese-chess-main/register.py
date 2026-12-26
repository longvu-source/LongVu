import sys, json, os
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QFrame, QGraphicsDropShadowEffect
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt

DATA_FILE = "accounts.json"

def load_accounts():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_accounts(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

class RegisterWindow(QWidget):
    def __init__(self, login_window=None):
        super().__init__()
        self.login_window = login_window
        self.setWindowTitle("Cờ Tướng | Tạo tài khoản")
        self.setMinimumSize(820, 560)
        self.resize(900, 600)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(28)

        welcome_panel = QFrame()
        welcome_panel.setObjectName("welcomePanel")
        welcome_layout = QVBoxLayout(welcome_panel)
        welcome_layout.setContentsMargins(34, 34, 34, 34)
        welcome_layout.setSpacing(14)

        brand = QLabel("CỜ TƯỚNG")
        brand.setObjectName("brand")
        brand.setFont(QFont("Georgia", 26, QFont.Bold))

        emblem = QLabel("帥  楚河  將")
        emblem.setObjectName("emblem")
        emblem.setAlignment(Qt.AlignCenter)
        emblem.setFont(QFont("SimSun", 30, QFont.Bold))

        welcome_title = QLabel("Bắt đầu hành trình\ncủa riêng bạn.")
        welcome_title.setObjectName("welcomeTitle")
        welcome_title.setFont(QFont("Georgia", 27, QFont.Bold))

        welcome_text = QLabel("Tạo tài khoản để lưu lại lịch sử\nvà bước vào những ván cờ mới.")
        welcome_text.setObjectName("welcomeText")
        welcome_text.setWordWrap(True)

        welcome_layout.addWidget(brand)
        welcome_layout.addStretch()
        welcome_layout.addWidget(emblem)
        welcome_layout.addWidget(welcome_title)
        welcome_layout.addWidget(welcome_text)
        welcome_layout.addStretch()

        form_card = QFrame()
        form_card.setObjectName("formCard")
        form_card.setMaximumWidth(410)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(38, 32, 38, 32)
        form_layout.setSpacing(12)

        title = QLabel("Tạo tài khoản mới")
        title.setObjectName("formTitle")
        title.setFont(QFont("Georgia", 23, QFont.Bold))

        subtitle = QLabel("Điền thông tin để tham gia sảnh chơi")
        subtitle.setObjectName("formSubtitle")

        self.username = QLineEdit()
        self.username.setObjectName("input")
        self.username.setPlaceholderText("Tên đăng nhập")
        self.username.setClearButtonEnabled(True)

        self.password = QLineEdit()
        self.password.setObjectName("input")
        self.password.setPlaceholderText("Mật khẩu")
        self.password.setEchoMode(QLineEdit.Password)

        self.confirm_password = QLineEdit()
        self.confirm_password.setObjectName("input")
        self.confirm_password.setPlaceholderText("Xác nhận mật khẩu")
        self.confirm_password.setEchoMode(QLineEdit.Password)

        self.phone = QLineEdit()
        self.phone.setObjectName("input")
        self.phone.setPlaceholderText("Số điện thoại")

        self.email = QLineEdit()
        self.email.setObjectName("input")
        self.email.setPlaceholderText("Email")

        btn_register = QPushButton("Xác nhận đăng ký")
        btn_register.setObjectName("registerBtn")
        btn_register.clicked.connect(self.register)

        btn_back = QPushButton("⬅ Quay lại đăng nhập")
        btn_back.setObjectName("backBtn")
        btn_back.clicked.connect(self.back_to_login)

        self.confirm_password.returnPressed.connect(self.register)

        form_layout.addWidget(title)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(10)
        form_layout.addWidget(self.username)
        form_layout.addWidget(self.password)
        form_layout.addWidget(self.confirm_password)
        form_layout.addWidget(self.phone)
        form_layout.addWidget(self.email)
        form_layout.addSpacing(6)
        form_layout.addWidget(btn_register)
        form_layout.addWidget(btn_back)

        layout.addWidget(welcome_panel, 1)
        layout.addWidget(form_card, 0, Qt.AlignVCenter)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(32)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 70))
        form_card.setGraphicsEffect(shadow)

        self.setStyleSheet("""
            QWidget {
                background-color: #f2eadb;
                color: #2b2925;
                font-family: "Segoe UI";
            }
            QFrame#welcomePanel {
                background-color: #252a2a;
                border-radius: 18px;
            }
            QLabel#brand {
                color: #e4b56b;
                letter-spacing: 2px;
                background: transparent;
            }
            QLabel#emblem {
                color: #e4b56b;
                padding: 20px;
                border: 1px solid #5e625c;
                border-radius: 12px;
                background-color: #303635;
            }
            QLabel#welcomeTitle {
                color: #fff8ea;
                background: transparent;
            }
            QLabel#welcomeText {
                color: #bfc2b9;
                font-size: 14px;
                background: transparent;
            }
            QFrame#formCard {
                background-color: #fffdf8;
                border-radius: 18px;
            }
            QLabel#formTitle {
                color: #292a26;
                background: transparent;
            }
            QLabel#formSubtitle {
                color: #85877e;
                font-size: 14px;
                background: transparent;
            }
            QLineEdit#input {
                min-height: 20px;
                border: 1px solid #d9d5cb;
                border-radius: 9px;
                padding: 10px 12px;
                font-size: 14px;
                background-color: #f8f6f0;
                color: #292a26;
            }
            QLineEdit#input:focus {
                border: 2px solid #b87333;
                background-color: #ffffff;
            }
            QPushButton {
                min-height: 22px;
                border-radius: 9px;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton#registerBtn {
                background-color: #b87333;
                color: #fffdf8;
                border: none;
            }
            QPushButton#registerBtn:hover {
                background-color: #9a5d27;
            }
            QPushButton#registerBtn:pressed {
                background-color: #824b20;
            }
            QPushButton#backBtn {
                background-color: transparent;
                color: #9a5d27;
                border: 1px solid #d9c2a4;
            }
            QPushButton#backBtn:hover {
                background-color: #fbf1e4;
                border-color: #b87333;
            }
        """)

    def register(self):
        accounts = load_accounts()
        user = self.username.text().strip()
        pwd = self.password.text().strip()
        confirm_pwd = self.confirm_password.text().strip()
        phone = self.phone.text().strip()
        email = self.email.text().strip()

        if not user or not pwd or (not phone and not email):
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ tên, mật khẩu và SĐT hoặc Email!")
            return

        if pwd != confirm_pwd:
            QMessageBox.warning(self, "Mật khẩu chưa khớp", "Vui lòng nhập lại hai mật khẩu giống nhau!")
            self.confirm_password.selectAll()
            self.confirm_password.setFocus()
            return

        if user in accounts:
            QMessageBox.warning(self, "Tồn tại", "Tên đăng nhập đã có, chọn tên khác!")
        else:
            accounts[user] = {"password": pwd, "phone": phone, "email": email}
            save_accounts(accounts)
            QMessageBox.information(self, "Thành công", "Đăng ký thành công, bạn có thể đăng nhập!")
            self.back_to_login()

    def back_to_login(self):
        if self.login_window:
            self.login_window.show()
            self.login_window.activateWindow()
            self.login_window.raise_()
        else:
            from login import LoginWindow
            self.login_window = LoginWindow()
            self.login_window.show()
        self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = RegisterWindow()
    win.show()
    sys.exit(app.exec())
