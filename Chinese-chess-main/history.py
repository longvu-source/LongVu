import sqlite3
from datetime import datetime
from pathlib import Path
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt

HISTORY_FILE = Path(__file__).with_name("history.db")

def _ensure_table():
    with sqlite3.connect(HISTORY_FILE) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS matches "
            "(player1 TEXT, player2 TEXT, winner TEXT, date TEXT)"
        )

def save_match(player1, player2, winner):
    _ensure_table()
    with sqlite3.connect(HISTORY_FILE) as conn:
        conn.execute(
            "INSERT INTO matches (player1, player2, winner, date) VALUES (?, ?, ?, ?)",
            (player1, player2, winner, datetime.now().strftime("%d/%m/%Y %H:%M"))
        )

def load_matches(username=None):
    _ensure_table()
    with sqlite3.connect(HISTORY_FILE) as conn:
        if username:
            cursor = conn.execute(
                "SELECT player1, player2, winner, date FROM matches "
                "WHERE player1 = ? OR player2 = ? ORDER BY rowid DESC",
                (username, username)
            )
        else:
            cursor = conn.execute(
                "SELECT player1, player2, winner, date FROM matches ORDER BY rowid DESC"
            )
        return cursor.fetchall()

class HistoryWindow(QWidget):
    def __init__(self, username=None):
        super().__init__()
        self.setWindowTitle("Cờ Tướng | Lịch sử trận đấu")
        self.resize(620, 460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("LỊCH SỬ TRẬN ĐẤU")
        title.setFont(QFont("Georgia", 23, QFont.Bold))
        title.setObjectName("title")

        subtitle = QLabel(f"Các ván đấu của {username}" if username else "Tất cả các ván đấu")
        subtitle.setObjectName("subtitle")

        rows = load_matches(username)

        count = QLabel(f"{len(rows):02d} MATCHES")
        count.setObjectName("count")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(count)

        listw = QListWidget()
        listw.setObjectName("matchList")
        if rows:
            for player1, player2, winner, date in rows:
                listw.addItem(f"{player1}  vs  {player2}    |    {winner} thắng    |    {date}")
        else:
            empty_label = QLabel("Chưa có trận đấu nào được lưu.")
            empty_label.setAlignment(Qt.AlignCenter)
            empty_label.setObjectName("empty")
            layout.addWidget(empty_label)

        layout.addLayout(header)
        layout.addWidget(subtitle)
        layout.addWidget(listw)

        self.setStyleSheet("""
            QWidget {
                background-color: #081116;
                color: #d9e4e8;
                font-family: "Segoe UI";
            }
            QLabel#title {
                color: #f1f7f8;
            }
            QLabel#subtitle, QLabel#empty {
                color: #78929a;
                font-size: 14px;
            }
            QLabel#count {
                color: #55d6e5;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
            }
            QListWidget#matchList {
                background-color: #101d23;
                border: 1px solid #294952;
                border-radius: 12px;
                padding: 8px;
                font-size: 14px;
                color: #d9e4e8;
            }
            QListWidget#matchList::item {
                padding: 12px 8px;
                border-bottom: 1px solid #203840;
            }
            QListWidget#matchList::item:selected {
                background-color: #1b4650;
                color: #ffffff;
            }
        """)

def show_history(username=None):
    window = HistoryWindow(username)
    window.show()
    return window
