"""Nạp ảnh đầu vào an toàn trên Windows và Python 3.13."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from config.constants import SUPPORTED_IMAGE_EXTENSIONS
from config.settings import ProcessingSettings


@dataclass(frozen=True)
class LoadedImage:
    """Kết quả nạp ảnh gốc và ảnh đã chuẩn bị kích thước."""

    path: Path
    original: np.ndarray
    processing: np.ndarray
    scale: float


class ImageLoadError(ValueError):
    """Lỗi dữ liệu đầu vào hoặc định dạng ảnh."""


def load_image(
    path: str | Path,
    settings: ProcessingSettings | None = None,
) -> LoadedImage:
    """Đọc JPEG/PNG/BMP bằng np.fromfile để hỗ trợ tên tệp có Unicode."""
    settings = settings or ProcessingSettings()
    settings.validate()
    image_path = Path(path).expanduser()
    if not image_path.exists():
        raise ImageLoadError(f"Không tìm thấy tệp ảnh: {image_path}")
    if not image_path.is_file():
        raise ImageLoadError(f"Đường dẫn không phải tệp ảnh: {image_path}")
    if image_path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ImageLoadError(
            f"Định dạng không hỗ trợ: {image_path.suffix or '(không có phần mở rộng)'}"
        )

    encoded = np.fromfile(image_path, dtype=np.uint8)
    if encoded.size == 0:
        raise ImageLoadError("Tệp ảnh rỗng.")
    original = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if original is None or original.size == 0:
        raise ImageLoadError("Không thể giải mã ảnh. Tệp có thể bị hỏng.")
    if original.ndim != 3 or original.shape[2] != 3:
        raise ImageLoadError("Ảnh đầu vào phải giải mã được thành ảnh BGR 3 kênh.")

    processing = original
    scale = 1.0
    height, width = original.shape[:2]
    longest_side = max(height, width)
    if settings.auto_resize_enabled and longest_side > settings.max_processing_dimension:
        scale = settings.max_processing_dimension / float(longest_side)
        new_width = max(1, round(width * scale))
        new_height = max(1, round(height * scale))
        processing = cv2.resize(
            original,
            (new_width, new_height),
            interpolation=cv2.INTER_AREA,
        )
    return LoadedImage(
        path=image_path,
        original=original,
        processing=processing,
        scale=scale,
    )
