"""Điểm khởi chạy ứng dụng nhận dạng sơ đồ khối."""

from pathlib import Path

from config.logging_setup import configure_logging
from interface.gui import launch


configure_logging(Path(__file__).resolve().parent / "results")


if __name__ == "__main__":
    launch()