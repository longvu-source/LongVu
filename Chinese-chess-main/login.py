import sys, json, os
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QFrame, QGraphicsDropShadowEffect
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt
from menu import MenuWindow
from register import RegisterWindow

DATA_FILE = "accounts.json"

def load_accounts():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Cờ Tướng | Đăng nhập")
        self.setMinimumSize(820, 520)
        self.resize(900, 560)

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

        emblem = QLabel("將  楚河  帥")
        emblem.setObjectName("emblem")
        emblem.setAlignment(Qt.AlignCenter)
        emblem.setFont(QFont("SimSun", 30, QFont.Bold))

        welcome_title = QLabel("Mỗi nước đi\nđều có ý nghĩa.")
        welcome_title.setObjectName("welcomeTitle")
        welcome_title.setFont(QFont("Georgia", 28, QFont.Bold))

        welcome_text = QLabel("Đăng nhập để tiếp tục những ván cờ\nđầy tính toán và bản lĩnh.")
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
        form_card.setMaximumWidth(390)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(38, 34, 38, 34)
        form_layout.setSpacing(14)

        title = QLabel("Chào mừng trở lại")
        title.setObjectName("formTitle")
        title.setFont(QFont("Georgia", 23, QFont.Bold))

        subtitle = QLabel("Đăng nhập để vào sảnh chơi")
        subtitle.setObjectName("formSubtitle")

        self.user = QLineEdit()
        self.user.setObjectName("input")
        self.user.setPlaceholderText("Tên đăng nhập")
        self.user.setClearButtonEnabled(True)

        self.passwd = QLineEdit()
        self.passwd.setObjectName("input")
        self.passwd.setPlaceholderText("Mật khẩu")
        self.passwd.setEchoMode(QLineEdit.Password)
        self.passwd.returnPressed.connect(self.login)

        btn_login = QPushButton("Đăng nhập")
        btn_login.setObjectName("loginBtn")
        btn_login.clicked.connect(self.login)

        btn_register = QPushButton("Đăng ký tài khoản mới")
        btn_register.setObjectName("registerBtn")
        btn_register.clicked.connect(self.open_register)

        form_layout.addWidget(title)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(14)
        form_layout.addWidget(self.user)
        form_layout.addWidget(self.passwd)
        form_layout.addSpacing(8)
        form_layout.addWidget(btn_login)
        form_layout.addWidget(btn_register)
        form_layout.addStretch()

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
                min-height: 24px;
                border: 1px solid #d9d5cb;
                border-radius: 9px;
                padding: 11px 12px;
                font-size: 14px;
                background-color: #f8f6f0;
                color: #292a26;
            }
            QLineEdit#input:focus {
                border: 2px solid #b87333;
                background-color: #ffffff;
            }
            QPushButton {
                min-height: 24px;
                border-radius: 9px;
                padding: 11px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton#loginBtn {
                background-color: #b87333;
                color: #fffdf8;
                border: none;
            }
            QPushButton#loginBtn:hover {
                background-color: #9a5d27;
            }
            QPushButton#loginBtn:pressed {
                background-color: #824b20;
            }
            QPushButton#registerBtn {
                background-color: transparent;
                color: #9a5d27;
                border: 1px solid #d9c2a4;
            }
            QPushButton#registerBtn:hover {
                background-color: #fbf1e4;
                border-color: #b87333;
            }
        """)

    def login(self):
        accounts = load_accounts()
        user = self.user.text().strip()
        pwd = self.passwd.text().strip()
        if user in accounts and accounts[user]["password"] == pwd:
            self.menu = MenuWindow(user, login_window=self)  # truyền self
            self.menu.show()
            self.hide()
        else:
            QMessageBox.warning(self, "Sai", "Sai tài khoản hoặc mật khẩu!")


    def open_register(self):
        self.register = RegisterWindow(login_window=self)  # truyền tham chiếu
        self.register.show()
        self.hide()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = LoginWindow()
    win.show()
    sys.exit(app.exec())
