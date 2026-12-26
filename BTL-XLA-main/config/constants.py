"""Các hằng số dùng chung."""

SUPPORTED_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".bmp"})
SUPPORTED_IMAGE_FILETYPES = [
    ("Ảnh sơ đồ", "*.png *.jpg *.jpeg *.bmp"),
    ("PNG", "*.png"),
    ("JPEG", "*.jpg *.jpeg"),
    ("Bitmap", "*.bmp"),
]

SUPPORTED_BINARY_METHODS = ("Otsu", "Adaptive", "Fixed")

