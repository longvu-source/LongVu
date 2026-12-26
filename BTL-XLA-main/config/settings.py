"""Cấu hình mặc định có thể thay đổi từ giao diện."""

from dataclasses import dataclass


@dataclass
class ProcessingSettings:
    """Tham số tiền xử lý ảnh."""

    gaussian_kernel: int = 5
    median_kernel: int = 3
    median_enabled: bool = False
    binary_method: str = "Otsu"
    fixed_threshold: int = 127
    adaptive_block_size: int = 11
    adaptive_c: float = 2.0
    opening_kernel_size: int = 3
    closing_kernel_size: int = 3
    auto_resize_enabled: bool = True
    max_processing_dimension: int = 1800
    deskew_enabled: bool = True

    def validate(self) -> None:
        if self.gaussian_kernel < 1:
            raise ValueError("Kernel Gaussian phải lớn hơn 0.")
        if self.gaussian_kernel % 2 == 0:
            raise ValueError("Kernel Gaussian phải là số lẻ.")
        if self.median_kernel < 1 or self.median_kernel % 2 == 0:
            raise ValueError("Kernel Median phải là số lẻ dương.")
        if self.binary_method not in {"Otsu", "Adaptive", "Fixed"}:
            raise ValueError("Phương pháp nhị phân hóa không hợp lệ.")
        if not 0 <= self.fixed_threshold <= 255:
            raise ValueError("Ngưỡng cố định phải nằm trong khoảng 0-255.")
        if self.adaptive_block_size < 3 or self.adaptive_block_size % 2 == 0:
            raise ValueError("Block size Adaptive phải là số lẻ lớn hơn hoặc bằng 3.")
        if self.opening_kernel_size < 1 or self.closing_kernel_size < 1:
            raise ValueError("Kernel Morphology phải lớn hơn 0.")
        if self.max_processing_dimension < 320:
            raise ValueError("Kích thước xử lý tối đa phải ít nhất 320 px.")
