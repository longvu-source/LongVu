import sys
import subprocess
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QFrame, QInputDialog, QMessageBox, QStackedWidget
)
from PySide6.QtGui import QPixmap, QFont
from PySide6.QtCore import Qt

class MenuWindow(QWidget):
    def __init__(self, username, login_window=None):
        super().__init__()
        self.username = username
        self.login_window = login_window
        self.game_process = None
        self.setWindowTitle("Trang chủ")
        self.setMinimumSize(1040, 640)
        self.resize(1180, 720)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(22)

        board_frame = QFrame()
        board_frame.setObjectName("boardFrame")
        board_layout = QVBoxLayout(board_frame)
        board_layout.setContentsMargins(24, 22, 24, 24)
        board_layout.setSpacing(12)

        board_header = QHBoxLayout()
        board_label_title = QLabel("BÀN CỜ TRỰC TUYẾN")
        board_label_title.setObjectName("sectionLabel")
        board_status = QLabel("● SẴN SÀNG")
        board_status.setObjectName("onlineStatus")
        board_header.addWidget(board_label_title)
        board_header.addStretch()
        board_header.addWidget(board_status)

        board_label = QLabel()
        board_label.setObjectName("boardPreview")
        board_label.setPixmap(QPixmap("chessboard.png").scaled(650, 600, Qt.KeepAspectRatio))
        board_label.setAlignment(Qt.AlignCenter)
        board_layout.addLayout(board_header)
        board_layout.addWidget(board_label)

        menu_frame = QFrame()
        menu_frame.setObjectName("menuFrame")
        menu_layout = QVBoxLayout(menu_frame)
        menu_layout.setContentsMargins(26, 28, 26, 28)
        menu_layout.setSpacing(12)

        eyebrow = QLabel("CỜ TƯỚNG // COMMAND CENTER")
        eyebrow.setObjectName("eyebrow")

        title = QLabel(f"Xin chào, {username}")
        title.setObjectName("menuTitle")
        title.setFont(QFont("Segoe UI", 22, QFont.Bold))

        subtitle = QLabel("Chọn chế độ và bắt đầu ván đấu")
        subtitle.setObjectName("menuSubtitle")

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFixedHeight(1)

        mode_label = QLabel("CHẾ ĐỘ CHƠI")
        mode_label.setObjectName("sectionLabel")

        mode_stack = QStackedWidget()
        mode_stack.setObjectName("modeStack")

        mode_page = QWidget()
        mode_layout = QVBoxLayout(mode_page)
        mode_layout.setContentsMargins(0, 0, 0, 0)
        mode_layout.setSpacing(12)

        btn_ai = QPushButton("🤖 Đấu với AI")
        btn_ai.setObjectName("aiMode")
        btn_ai.clicked.connect(lambda: mode_stack.setCurrentIndex(1))

        btn_pvp = QPushButton("👥 PVP · Chơi 2 người")
        btn_pvp.setObjectName("pvp")
        btn_pvp.clicked.connect(lambda: self.launch_game("pvp"))

        mode_layout.addWidget(btn_ai)
        mode_layout.addWidget(btn_pvp)
        mode_stack.addWidget(mode_page)

        difficulty_page = QWidget()
        difficulty_layout = QVBoxLayout(difficulty_page)
        difficulty_layout.setContentsMargins(0, 0, 0, 0)
        difficulty_layout.setSpacing(10)

        difficulty_label = QLabel("CHỌN ĐỘ KHÓ")
        difficulty_label.setObjectName("sectionLabel")

        btn_easy = QPushButton("🌱 Dễ  ·  phù hợp người mới")
        btn_easy.setObjectName("aiEasy")
        btn_easy.clicked.connect(lambda: self.launch_game("ai", "easy"))

        btn_medium = QPushButton("🧠 Trung bình  ·  cân bằng")
        btn_medium.setObjectName("aiMedium")
        btn_medium.clicked.connect(lambda: self.launch_game("ai", "medium"))

        btn_hard = QPushButton("⚡ Khó  ·  thử thách")
        btn_hard.setObjectName("aiHard")
        btn_hard.clicked.connect(lambda: self.launch_game("ai", "hard"))

        btn_back_modes = QPushButton("← Quay lại chọn chế độ")
        btn_back_modes.setObjectName("backModes")
        btn_back_modes.clicked.connect(lambda: mode_stack.setCurrentIndex(0))

        difficulty_layout.addWidget(difficulty_label)
        difficulty_layout.addWidget(btn_easy)
        difficulty_layout.addWidget(btn_medium)
        difficulty_layout.addWidget(btn_hard)
        difficulty_layout.addWidget(btn_back_modes)
        mode_stack.addWidget(difficulty_page)

        btn_history = QPushButton("📜 Xem lịch sử")
        btn_history.setObjectName("history")
        btn_history.clicked.connect(self.open_history)

        # Nút đăng xuất
        btn_logout = QPushButton("🚪 Đăng xuất")
        btn_logout.setObjectName("logout")
        btn_logout.clicked.connect(self.logout)

        footer = QLabel("SYSTEM ONLINE  •  v1.0  •  LOCAL SESSION")
        footer.setObjectName("footer")

        menu_layout.addWidget(eyebrow)
        menu_layout.addWidget(title)
        menu_layout.addWidget(subtitle)
        menu_layout.addSpacing(18)
        menu_layout.addWidget(divider)
        menu_layout.addSpacing(12)
        menu_layout.addWidget(mode_label)
        menu_layout.addWidget(mode_stack)
        menu_layout.addWidget(btn_history)
        menu_layout.addStretch()
        menu_layout.addWidget(btn_logout)
        menu_layout.addWidget(footer)

        main_layout.addWidget(board_frame, 2)
        main_layout.addWidget(menu_frame, 1)

        self.setStyleSheet("""
            QWidget {
                background-color: #081116;
                color: #d9e4e8;
                font-family: "Segoe UI";
            }
            QFrame#boardFrame, QFrame#menuFrame {
                background-color: #101d23;
                border: 1px solid #203840;
                border-radius: 16px;
            }
            QLabel#sectionLabel {
                color: #83a0a8;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                background: transparent;
            }
            QLabel#onlineStatus {
                color: #8fe388;
                font-size: 11px;
                font-weight: bold;
                background: transparent;
            }
            QLabel#boardPreview {
                background-color: #0b151a;
                border: 1px solid #294952;
                border-radius: 12px;
            }
            QLabel#eyebrow {
                color: #55d6e5;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 2px;
                background: transparent;
            }
            QLabel#menuTitle {
                color: #f1f7f8;
                background: transparent;
            }
            QLabel#menuSubtitle, QLabel#footer {
                color: #78929a;
                font-size: 13px;
                background: transparent;
            }
            QLabel#footer {
                color: #4f7079;
                font-size: 10px;
            }
            QFrame#divider {
                background-color: #24424b;
            }
            QPushButton {
                min-height: 30px;
                border-radius: 8px;
                padding: 12px 14px;
                font-size: 14px;
                font-weight: bold;
                text-align: left;
                color: #d9e4e8;
                background-color: #172930;
                border: 1px solid #2d505a;
            }
            QPushButton:hover {
                background-color: #21404a;
                border-color: #55d6e5;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #102128;
            }
            QPushButton#aiEasy {
                border-color: #8fe388;
            }
            QPushButton#aiEasy:hover {
                background-color: #315837;
            }
            QPushButton#aiMedium {
                border-color: #e0bb68;
            }
            QPushButton#aiMedium:hover {
                background-color: #554721;
            }
            QPushButton#aiHard {
                border-color: #55d6e5;
            }
            QPushButton#aiHard:hover {
                background-color: #1b5962;
            }
            QPushButton#aiMode {
                border-color: #55d6e5;
            }
            QPushButton#aiMode:hover {
                background-color: #1b5962;
            }
            QPushButton#pvp {
                border-color: #8fe388;
            }
            QPushButton#pvp:hover {
                background-color: #315837;
            }
            QPushButton#history {
                border-color: #e0bb68;
            }
            QPushButton#history:hover {
                background-color: #554721;
            }
            QPushButton#backModes {
                color: #9bb2b8;
                background-color: transparent;
                border-color: #35515a;
            }
            QPushButton#backModes:hover {
                color: #ffffff;
                background-color: #172930;
                border-color: #55d6e5;
            }
            QPushButton#logout {
                color: #e59b9b;
                border-color: #704244;
            }
            QPushButton#logout:hover {
                background-color: #4a292d;
                border-color: #e59b9b;
            }
        """)

    def logout(self):
        if self.login_window:
            self.login_window.show()
            self.login_window.activateWindow()
            self.login_window.raise_()
        else:
            from login import LoginWindow
            self.login_window = LoginWindow()
            self.login_window.show()
        self.close()

    def launch_game(self, mode, difficulty=None):
        game_path = Path(__file__).with_name("main.py")
        command = [sys.executable, str(game_path), mode, self.username]
        if difficulty:
            command.append(difficulty)
        try:
            self.game_process = subprocess.Popen(
                command,
                cwd=str(game_path.parent)
            )
        except OSError as error:
            QMessageBox.critical(self, "Không thể mở game", f"Không thể khởi động bàn cờ:\n{error}")

    def open_history(self):
        from history import HistoryWindow
        self.history_window = HistoryWindow(self.username)
        self.history_window.show()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    username, ok = QInputDialog.getText(None, "Đăng nhập", "Nhập tên người dùng:")
    if ok and username.strip():
        win = MenuWindow(username.strip())
        win.show()
        sys.exit(app.exec())
    else:
        print("Bạn chưa nhập tên, thoát chương trình.")
