"""Kiểm thử Giai đoạn 1: cấu hình và đọc ảnh."""

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from config.settings import ProcessingSettings
from preprocessing.image_loader import ImageLoadError, load_image
from preprocessing.filtering import apply_gaussian, apply_median
from preprocessing.thresholding import threshold_image
from preprocessing.morphology import apply_morphology
from preprocessing.deskew import deskew_image, estimate_deskew_angle


class PhaseOneTests(unittest.TestCase):
    def test_load_valid_unicode_png_and_keep_original(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "anh_sơ_đồ.png"
            image = np.full((900, 2200, 3), 255, dtype=np.uint8)
            success, encoded = cv2.imencode(".png", image)
            self.assertTrue(success)
            encoded.tofile(path)
            settings = ProcessingSettings(max_processing_dimension=1800)
            loaded = load_image(path, settings)
            self.assertEqual(loaded.original.shape[:2], (900, 2200))
            self.assertLessEqual(
                max(loaded.processing.shape[:2]),
                settings.max_processing_dimension,
            )
            self.assertLess(loaded.scale, 1.0)

    def test_load_invalid_extension_raises_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "diagram.txt"
            path.write_text("not image", encoding="utf-8")
            with self.assertRaisesRegex(ImageLoadError, "Định dạng"):
                load_image(path)

    def test_preprocessing_steps_return_binary(self) -> None:
        image = np.full((200, 300), 255, dtype=np.uint8)
        cv2.rectangle(image, (80, 50), (220, 150), 20, 4)
        gaussian = apply_gaussian(image)
        median = apply_median(gaussian)
        binary, chosen = threshold_image(median, "Otsu")
        cleaned = apply_morphology(binary)
        self.assertGreater(chosen, 0)
        self.assertEqual(cleaned.dtype, np.uint8)
        self.assertTrue(set(np.unique(cleaned)).issubset({0, 255}))

    def test_settings_reject_invalid_kernel(self) -> None:
        settings = ProcessingSettings(gaussian_kernel=4)
        with self.assertRaises(ValueError):
            settings.validate()

    def test_deskew_module_keeps_valid_image_and_size(self) -> None:
        image = np.full((220, 360, 3), 255, dtype=np.uint8)
        cv2.line(image, (20, 110), (340, 110), (0, 0, 0), 3)
        angle = estimate_deskew_angle(
            cv2.threshold(
                cv2.cvtColor(image, cv2.COLOR_BGR2GRAY),
                127,
                255,
                cv2.THRESH_BINARY_INV,
            )[1]
        )
        corrected = deskew_image(image, angle)
        self.assertEqual(corrected.ndim, 3)
        self.assertGreater(corrected.shape[0], 0)
        self.assertGreater(corrected.shape[1], 0)


if __name__ == "__main__":
    unittest.main()
