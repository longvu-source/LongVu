"""Tạo biểu tượng ứng dụng PNG/ICO bằng Pillow."""

from pathlib import Path

from PIL import Image, ImageDraw


def create_icon() -> tuple[Path, Path]:
    size = 256
    png_path = Path(__file__).resolve().parent / "app_icon.png"
    ico_path = Path(__file__).resolve().parent / "app_icon.ico"
    image = Image.new("RGBA", (size, size), (244, 247, 251, 255))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((18, 18, 238, 238), radius=42, fill=(37, 99, 235, 255))
    draw.rounded_rectangle((55, 48, 201, 104), radius=18, fill=(255, 255, 255, 255))
    draw.rounded_rectangle((55, 152, 201, 208), radius=18, fill=(220, 252, 231, 255))
    diamond = [(128, 106), (178, 128), (128, 150), (78, 128)]
    draw.polygon(diamond, fill=(237, 233, 254, 255))
    draw.line((128, 104, 128, 96), fill=(255, 255, 255, 255), width=8)
    draw.line((128, 150, 128, 152), fill=(255, 255, 255, 255), width=8)
    image.save(png_path)
    image.save(ico_path, format="ICO", sizes=((256, 256), (128, 128), (64, 64), (32, 32)))
    return png_path, ico_path


if __name__ == "__main__":
    png, ico = create_icon()
    print(f"Created {png}")
    print(f"Created {ico}")
