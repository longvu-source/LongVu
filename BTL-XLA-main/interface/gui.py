"""Giao diện Tkinter cho ứng dụng nhận dạng sơ đồ khối."""

import json
import logging
import time
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk
from typing import Any

import cv2
import matplotlib
matplotlib.use("TkAgg")
import networkx as nx
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from PIL import Image, ImageTk

from config.settings import ProcessingSettings
from interface.workers import ImageAnalysisWorker
from editor.graph_editor import (
    SHAPE_NAMES,
    add_edge,
    add_node,
    change_edge_direction,
    change_node_shape,
    remove_edge,
    remove_node,
)
from export.data_exporter import (
    export_excel,
    export_graph_json,
    export_nodes_edges_csv,
    load_graph_json,
)
from export.image_exporter import export_image
from export.report_generator import export_html_report, export_pdf_report
from graph.graph_builder import build_flowchart_graph
from graph.graph_matching import rank_references
from graph.graph_templates import (
    add_template,
    delete_template,
    load_template_items,
    load_templates,
    restore_default_templates,
    update_template,
)
from graph.graph_validator import validate_graph
from recognition.flowchart_recognizer import recognize_flowchart
from recognition.result_analyzer import analyze_result
from preprocessing.grayscale import convert_to_grayscale
from preprocessing.noise_removal import gaussian_blur
from preprocessing.threshold import clean_binary, make_binary
from preprocessing.image_loader import ImageLoadError, load_image
from preprocessing.filtering import apply_gaussian, apply_median
from preprocessing.thresholding import threshold_image
from preprocessing.morphology import apply_morphology
from preprocessing.deskew import deskew_image, estimate_deskew_angle
from segmentation.contour_detection import (
    Component,
    annotate_components,
    detect_components,
    detect_connections,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class FlowchartApp:
    """Cửa sổ chính và điều phối các bước xử lý."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Nhận dạng ký hiệu hoặc sơ đồ đơn giản dựa trên đồ thị")
        self.root.geometry("1500x930")
        self.root.minsize(1180, 760)
        icon_path = PROJECT_ROOT / "app_icon.ico"
        if icon_path.exists():
            try:
                self.root.iconbitmap(icon_path)
            except tk.TclError:
                icon_path = None

        self.image: np.ndarray | None = None
        self.original_image: np.ndarray | None = None
        self.image_path: Path | None = None
        self.gray: np.ndarray | None = None
        self.blurred: np.ndarray | None = None
        self.binary: np.ndarray | None = None
        self.components: list[Component] = []
        self.connections: list[dict[str, Any]] = []
        self.graph: nx.DiGraph | None = None
        self.annotated: np.ndarray | None = None
        self.analysis: dict[str, Any] | None = None
        self._photos: dict[str, ImageTk.PhotoImage] = {}
        self.settings = ProcessingSettings()
        self.preview_zoom = 1.0
        self.templates = load_templates()
        self.logger = logging.getLogger("flowchart_app")
        self.worker = ImageAnalysisWorker(max_workers=2)

        self._configure_style()
        self._build_ui()
        self._poll_worker()

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        background = "#f4f7fb"
        surface = "#ffffff"
        primary = "#2563eb"
        text = "#172033"
        border = "#cbd5e1"
        self.root.configure(bg=background)

        style.configure(".", background=background, foreground=text)
        style.configure("TFrame", background=background)
        style.configure("Title.TLabel",
                        background=background,
                        foreground="#0f172a",
                        font=("Segoe UI", 18, "bold"))
        style.configure("Status.TLabel",
                        background="#e2e8f0",
                        foreground="#334155",
                        padding=(10, 6),
                        font=("Segoe UI", 9))
        style.configure("CardTitle.TLabel",
                        background=surface,
                        foreground=primary,
                        font=("Segoe UI", 10, "bold"))
        style.configure("TLabelFrame",
                        background=surface,
                        foreground=text,
                        bordercolor=border,
                        lightcolor=surface,
                        darkcolor=border)
        style.configure("TLabelFrame.Label",
                        background=surface,
                        foreground=primary,
                        font=("Segoe UI", 9, "bold"))
        style.configure("Action.TButton",
                        background=primary,
                        foreground="#ffffff",
                        bordercolor=primary,
                        focusthickness=0,
                        padding=(10, 7),
                        font=("Segoe UI", 9, "bold"))
        style.map("Action.TButton",
                  background=[("active", "#1d4ed8"), ("pressed", "#1e40af")],
                  foreground=[("active", "#ffffff")])
        style.configure("Accent.TButton",
                        background="#059669",
                        foreground="#ffffff",
                        bordercolor="#059669",
                        padding=(10, 7),
                        font=("Segoe UI", 9, "bold"))
        style.map("Accent.TButton",
                  background=[("active", "#047857"), ("pressed", "#065f46")])
        style.configure("Warning.TButton",
                        background="#ea580c",
                        foreground="#ffffff",
                        bordercolor="#ea580c",
                        padding=(10, 7),
                        font=("Segoe UI", 9, "bold"))
        style.map("Warning.TButton",
                  background=[("active", "#c2410c"), ("pressed", "#9a3412")])
        style.configure("TNotebook",
                        background=background,
                        borderwidth=0)
        style.configure("TNotebook.Tab",
                        background="#e2e8f0",
                        foreground="#475569",
                        padding=(16, 8),
                        font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab",
                  background=[("selected", "#ffffff"), ("active", "#dbeafe")],
                  foreground=[("selected", "#1d4ed8")])
        style.configure("Horizontal.TProgressbar",
                        troughcolor="#e2e8f0",
                        background="#2563eb",
                        bordercolor="#cbd5e1",
                        lightcolor="#60a5fa",
                        darkcolor="#1d4ed8")
        style.configure("Treeview",
                        background="#ffffff",
                        fieldbackground="#ffffff",
                        foreground=text,
                        rowheight=24,
                        bordercolor=border)
        style.configure("Treeview.Heading",
                        background="#dbeafe",
                        foreground="#1e3a8a",
                        padding=(6, 5),
                        font=("Segoe UI", 9, "bold"))
        style.map("Treeview",
                  background=[("selected", "#bfdbfe")],
                  foreground=[("selected", "#1e3a8a")])

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=12)
        container.pack(fill="both", expand=True)
        accent_bar = tk.Frame(container, bg="#2563eb", height=4)
        accent_bar.pack(fill="x", pady=(0, 8))
        ttk.Label(
            container,
            text="NHẬN DẠNG KÝ HIỆU HOẶC SƠ ĐỒ ĐƠN GIẢN DỰA TRÊN ĐỒ THỊ",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        toolbar = ttk.Frame(container, style="TFrame")
        toolbar.pack(fill="x", pady=(0, 8))
        actions = [
            ("Mở ảnh", self.open_image),
            ("Tạo ảnh mẫu", self.create_samples),
            ("Làm mới", self.reset_application),
            ("Tiền xử lý", self.preprocess_image),
            ("Phân đoạn + tạo đồ thị", self.analyze_image),
            ("Xử lý thư mục", self.process_folder),
            ("Chỉnh sửa đồ thị", self.open_graph_editor),
            ("Tải đồ thị JSON", self.load_graph),
            ("Thư viện mẫu", self.open_template_manager),
            ("Lưu ảnh kết quả", self.save_annotated),
            ("Xuất CSV/Excel/HTML", self.export_analysis),
            ("Hướng dẫn", self.show_help),
            ("Thu nhỏ", lambda: self.change_preview_zoom(-0.25)),
            ("Phóng to", lambda: self.change_preview_zoom(0.25)),
            ("Thoát", self.root.destroy),
        ]
        accent_labels = {
            "Mở ảnh", "Tạo ảnh mẫu", "Tiền xử lý",
            "Phân đoạn + tạo đồ thị", "Xuất CSV/Excel/HTML",
        }
        warning_labels = {"Làm mới", "Thoát"}
        for label, command in actions:
            style_name = "Action.TButton"
            if label in accent_labels:
                style_name = "Accent.TButton"
            elif label in warning_labels:
                style_name = "Warning.TButton"
            ttk.Button(
                toolbar, text=label, command=command, style=style_name
            ).pack(side="left", padx=(0, 6))
        self.status = tk.StringVar(value="Chọn một ảnh sơ đồ khối để bắt đầu.")
        ttk.Label(toolbar, textvariable=self.status, style="Status.TLabel").pack(
            side="right", padx=8
        )
        self.progress = ttk.Progressbar(
            container, orient="horizontal", mode="determinate", maximum=100
        )
        self.progress.pack(fill="x", pady=(0, 6))
        style = ttk.Style(self.root)
        style.configure("Info.TLabel",
                        background="#eff6ff",
                        foreground="#1e40af",
                        padding=(10, 6),
                        font=("Segoe UI", 9))
        self.image_info = ttk.Label(
            container,
            text="Chưa có ảnh đầu vào",
            style="Info.TLabel",
        )
        self.image_info.pack(anchor="w", pady=(0, 8))

        self.tabs = ttk.Notebook(container)
        self.tabs.pack(fill="both", expand=True)
        self.analysis_tab = ttk.Frame(self.tabs, padding=8)
        self.steps_tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(self.analysis_tab, text="Phân tích sơ đồ")
        self.tabs.add(self.steps_tab, text="Các bước tiền xử lý")
        self._build_analysis_tab()
        self._build_steps_tab()

    def _build_analysis_tab(self) -> None:
        previews = ttk.Frame(self.analysis_tab)
        previews.pack(fill="x", expand=False)
        self.preview_labels: dict[str, ttk.Label] = {}
        for column, (key, title) in enumerate((
            ("original", "Ảnh gốc"),
            ("binary", "Ảnh nhị phân"),
            ("annotated", "Thành phần đã nhận dạng"),
        )):
            card = ttk.LabelFrame(previews, text=title, padding=6)
            card.grid(row=0, column=column, sticky="nsew", padx=4)
            label = ttk.Label(card, text="Chưa có ảnh", anchor="center")
            label.configure(background="#f8fafc")
            label.pack(fill="both", expand=True)
            self.preview_labels[key] = label
            previews.columnconfigure(column, weight=1)
        previews.rowconfigure(0, weight=1)

        lower = ttk.Panedwindow(self.analysis_tab, orient="horizontal")
        lower.pack(fill="both", expand=True, pady=(8, 0))
        graph_frame = ttk.LabelFrame(lower, text="Đồ thị có hướng", padding=5)
        detail_frame = ttk.LabelFrame(lower, text="Nút, cạnh và so sánh mẫu", padding=5)
        lower.add(graph_frame, weight=3)
        lower.add(detail_frame, weight=2)

        self.figure = Figure(
            figsize=(6.2, 4.0),
            dpi=90,
            tight_layout=True,
            facecolor="#f8fafc",
        )
        self.graph_axis = self.figure.add_subplot(111)
        self.graph_axis.set_facecolor("#f8fafc")
        self.graph_axis.axis("off")
        self.figure_canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.figure_canvas.get_tk_widget().pack(fill="both", expand=True)
        detail_tabs = ttk.Notebook(detail_frame)
        detail_tabs.pack(fill="both", expand=True)
        self.details = tk.Text(
            detail_tabs,
            wrap="word",
            font=("Consolas", 9),
            bg="#ffffff",
            fg="#172033",
            insertbackground="#2563eb",
            relief="flat",
            padx=10,
            pady=10,
        )
        self.node_tree = ttk.Treeview(
            detail_tabs,
            columns=("id", "shape", "x", "y", "width", "height", "area"),
            show="headings",
        )
        self.edge_tree = ttk.Treeview(
            detail_tabs,
            columns=("source", "target", "direction", "length", "method"),
            show="headings",
        )
        self.process_text = tk.Text(
            detail_tabs,
            wrap="word",
            font=("Consolas", 9),
            bg="#ffffff",
            fg="#172033",
            insertbackground="#2563eb",
            relief="flat",
            padx=10,
            pady=10,
        )
        self.match_tree = ttk.Treeview(
            detail_tabs,
            columns=("name", "nodes", "edges", "ged", "similarity"),
            show="headings",
        )
        detail_tabs.add(self.details, text="Tóm tắt")
        detail_tabs.add(self.node_tree, text="Node")
        detail_tabs.add(self.edge_tree, text="Edge")
        detail_tabs.add(self.process_text, text="Quy trình")
        detail_tabs.add(self.match_tree, text="So sánh")

        for tree, headings in (
            (self.node_tree, (
                ("id", "ID", 45), ("shape", "Loại", 120),
                ("x", "X", 55), ("y", "Y", 55),
                ("width", "W", 55), ("height", "H", 55),
                ("area", "Diện tích", 75),
            )),
            (self.edge_tree, (
                ("source", "Bắt đầu", 70), ("target", "Kết thúc", 70),
                ("direction", "Hướng", 90), ("length", "Dài", 60),
                ("method", "Phương pháp", 100),
            )),
            (self.match_tree, (
                ("name", "Mẫu", 160), ("nodes", "Node", 55),
                ("edges", "Edge", 55), ("ged", "GED", 65),
                ("similarity", "Tương đồng", 90),
            )),
        ):
            for column, title, width in headings:
                tree.heading(column, text=title)
                tree.column(column, width=width, anchor="w")
        self.details.insert("1.0", "Thông tin phân tích sẽ hiển thị tại đây.")
        self.details.configure(state="disabled")

    def _build_steps_tab(self) -> None:
        settings_frame = ttk.LabelFrame(
            self.steps_tab, text="Tham số tiền xử lý", padding=8
        )
        settings_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.binary_method_var = tk.StringVar(value=self.settings.binary_method)
        ttk.Label(settings_frame, text="Nhị phân hóa").grid(row=0, column=0, sticky="w")
        binary_combo = ttk.Combobox(
            settings_frame,
            textvariable=self.binary_method_var,
            values=("Otsu", "Adaptive", "Fixed"),
            state="readonly",
            width=12,
        )
        binary_combo.grid(row=0, column=1, padx=(6, 16))
        self.fixed_threshold_var = tk.IntVar(value=self.settings.fixed_threshold)
        ttk.Label(settings_frame, text="Ngưỡng cố định").grid(row=0, column=2, sticky="w")
        ttk.Scale(
            settings_frame,
            from_=0,
            to=255,
            variable=self.fixed_threshold_var,
        ).grid(row=0, column=3, sticky="ew", padx=(6, 16))
        settings_frame.columnconfigure(3, weight=1)
        self.gaussian_kernel_var = tk.IntVar(value=self.settings.gaussian_kernel)
        ttk.Label(settings_frame, text="Gaussian kernel").grid(row=0, column=4, sticky="w")
        ttk.Spinbox(
            settings_frame,
            from_=1,
            to=31,
            increment=2,
            textvariable=self.gaussian_kernel_var,
            width=7,
        ).grid(row=0, column=5, padx=(6, 16))
        self.median_enabled_var = tk.BooleanVar(value=self.settings.median_enabled)
        ttk.Checkbutton(
            settings_frame,
            text="Median Blur",
            variable=self.median_enabled_var,
        ).grid(row=0, column=6, sticky="w")
        self.deskew_enabled_var = tk.BooleanVar(
            value=self.settings.deskew_enabled
        )
        ttk.Checkbutton(
            settings_frame,
            text="Tự căn chỉnh nghiêng",
            variable=self.deskew_enabled_var,
        ).grid(row=0, column=7, sticky="w")

        descriptions = (
            ("gray", "Ảnh xám"),
            ("blurred", "Gaussian Blur"),
            ("binary", "Otsu Threshold"),
            ("clean", "Opening + Closing"),
        )
        self.step_labels: dict[str, ttk.Label] = {}
        for index, (key, title) in enumerate(descriptions):
            row, column = divmod(index, 2)
            row += 1
            card = ttk.LabelFrame(self.steps_tab, text=title, padding=6)
            card.grid(row=row, column=column, sticky="nsew", padx=5, pady=5)
            label = ttk.Label(card, text="Chưa xử lý", anchor="center")
            label.configure(background="#f8fafc")
            label.pack(fill="both", expand=True)
            self.step_labels[key] = label
            self.steps_tab.columnconfigure(column, weight=1)
            self.steps_tab.rowconfigure(row, weight=1)

    def create_samples(self) -> None:
        """Tạo bộ mẫu tổng hợp có nhãn; không dùng kết quả này làm accuracy thực."""
        try:
            from images.generate_dataset import generate_dataset
            generate_dataset()
            messagebox.showinfo(
                "Đã tạo ảnh mẫu",
                "Đã tạo 20 ảnh tổng hợp và labels.csv trong "
                "images/input/generated_20.",
            )
        except (OSError, cv2.error, ValueError) as error:
            self._show_error("Không tạo được ảnh mẫu", error)

    def reset_application(self) -> None:
        """Làm mới trạng thái nhưng không ghi đè ảnh hoặc kết quả trên đĩa."""
        self.image = None
        self.original_image = None
        self.image_path = None
        self.gray = self.blurred = self.binary = None
        self.components = []
        self.connections = []
        self.graph = None
        self.annotated = None
        self.analysis = None
        self.preview_zoom = 1.0
        self.progress.configure(value=0)
        self.image_info.configure(text="Chưa có ảnh đầu vào")
        self.status.set("Đã làm mới. Chọn ảnh hoặc tạo ảnh mẫu.")
        for key in ("original", "binary", "annotated"):
            self.preview_labels[key].configure(image="", text="Chưa có ảnh")
        for key, label in self.step_labels.items():
            label.configure(image="", text="Chưa xử lý")
        self._clear_graph("Chưa tạo đồ thị")
        self._set_details("Chưa có dữ liệu phân tích.")

    def open_image(self) -> None:
        selected = filedialog.askopenfilename(
            title="Chọn ảnh sơ đồ khối",
            filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.bmp"), ("Tất cả", "*.*")],
        )
        if not selected:
            return
        path = Path(selected)
        try:
            loaded = load_image(path, self.settings)
        except (ImageLoadError, OSError, ValueError) as error:
            messagebox.showerror("Không đọc được ảnh", str(error))
            return
        image = loaded.original
        processing_image = loaded.processing
        self.original_image = image
        image = processing_image
        self.image = image
        self.image_path = path
        self.gray = self.blurred = self.binary = None
        self.components = []
        self.connections = []
        self.graph = None
        self.annotated = None
        self.analysis = None
        height, width = image.shape[:2]
        self.progress.configure(value=0)
        original_height, original_width = loaded.original.shape[:2]
        scale_note = ""
        if loaded.scale < 1.0:
            scale_note = f"    |    Xử lý theo tỷ lệ {loaded.scale:.2f}"
        self.image_info.configure(
            text=(
                f"Tệp: {path.name}    |    Gốc: {original_width} × {original_height} px"
                f"    |    Xử lý: {width} × {height} px"
                f"{scale_note}"
            )
        )
        self._show_image("original", loaded.original)
        for key in ("binary", "annotated"):
            self.preview_labels[key].configure(image="", text="Chưa xử lý")
            self._photos.pop(key, None)
        for key, label in self.step_labels.items():
            label.configure(image="", text="Chưa xử lý")
            self._photos.pop(f"step_{key}", None)
        self._clear_graph("Chưa tạo đồ thị")
        self._set_details("Ảnh đã được mở. Hãy chạy Tiền xử lý.")
        self.status.set("Đã đọc ảnh.")

    def _run_preprocessing(self) -> np.ndarray:
        """Chạy đúng các tham số người dùng chọn và lưu từng ảnh trung gian."""
        kernel = int(self.gaussian_kernel_var.get())
        if kernel % 2 == 0:
            kernel += 1
        self.settings.gaussian_kernel = kernel
        self.settings.median_enabled = bool(self.median_enabled_var.get())
        self.settings.binary_method = str(self.binary_method_var.get())
        self.settings.fixed_threshold = int(self.fixed_threshold_var.get())
        self.settings.deskew_enabled = bool(self.deskew_enabled_var.get())
        self.settings.validate()

        self.gray = convert_to_grayscale(self.image)
        self.blurred = apply_gaussian(self.gray, kernel)
        if self.settings.median_enabled:
            self.blurred = apply_median(
                self.blurred,
                self.settings.median_kernel,
            )
        preliminary_binary, _ = threshold_image(
            self.blurred,
            method=self.settings.binary_method,
            fixed_threshold=self.settings.fixed_threshold,
            adaptive_block_size=self.settings.adaptive_block_size,
            adaptive_c=self.settings.adaptive_c,
        )
        raw_binary = preliminary_binary
        self.deskew_angle = 0.0
        if self.settings.deskew_enabled:
            self.deskew_angle = estimate_deskew_angle(preliminary_binary)
            if abs(self.deskew_angle) > 0.5:
                deskewed = deskew_image(self.image, -self.deskew_angle)
                self.image = deskewed
                self.gray = convert_to_grayscale(deskewed)
                self.blurred = apply_gaussian(self.gray, kernel)
                if self.settings.median_enabled:
                    self.blurred = apply_median(
                        self.blurred,
                        self.settings.median_kernel,
                    )
                raw_binary, _ = threshold_image(
                    self.blurred,
                    method=self.settings.binary_method,
                    fixed_threshold=self.settings.fixed_threshold,
                    adaptive_block_size=self.settings.adaptive_block_size,
                    adaptive_c=self.settings.adaptive_c,
                )
        self.binary = apply_morphology(
            raw_binary,
            self.settings.opening_kernel_size,
            self.settings.closing_kernel_size,
        )
        return raw_binary

    def preprocess_image(self) -> None:
        if self.image is None:
            messagebox.showwarning("Thiếu ảnh", "Hãy mở ảnh trước khi tiền xử lý.")
            return
        try:
            raw_binary = self._run_preprocessing()
            self._show_image("binary", self.binary)
            self._show_step("gray", self.gray)
            self._show_step("blurred", self.blurred)
            self._show_step("binary", raw_binary)
            self._show_step("clean", self.binary)
            self.progress.configure(value=100)
            self.tabs.select(self.steps_tab)
            self.status.set("Đã hoàn thành: Grayscale → Gaussian → Otsu → Morphology.")
        except (ValueError, cv2.error) as error:
            self._show_error("Lỗi tiền xử lý", error)

    def analyze_image(self) -> None:
        if self.image is None:
            messagebox.showwarning("Thiếu ảnh", "Hãy mở ảnh trước khi phân tích.")
            return
        try:
            self.status.set("Đang phân tích trong luồng nền...")
            self.progress.configure(value=35)
            image = self.image.copy()
            templates = dict(self.templates)
            binary = None if self.binary is None else self.binary.copy()
            settings_snapshot = ProcessingSettings(
                gaussian_kernel=int(self.gaussian_kernel_var.get()),
                median_enabled=bool(self.median_enabled_var.get()),
                binary_method=str(self.binary_method_var.get()),
                fixed_threshold=int(self.fixed_threshold_var.get()),
                deskew_enabled=bool(self.deskew_enabled_var.get()),
                adaptive_block_size=self.settings.adaptive_block_size,
                adaptive_c=self.settings.adaptive_c,
                opening_kernel_size=self.settings.opening_kernel_size,
                closing_kernel_size=self.settings.closing_kernel_size,
            )
            self.worker.submit(
                lambda: self._analyze_task(
                    image,
                    binary,
                    settings_snapshot,
                    templates,
                ),
                on_done=self._apply_analysis_result,
                on_error=lambda error: self._show_error(
                    "Không thể phân tích sơ đồ",
                    error,
                ),
            )
        except RuntimeError as error:
            self._show_error("Tác vụ đang chạy", error)

    def _analyze_task(
        self,
        image: np.ndarray,
        binary: np.ndarray | None,
        settings: ProcessingSettings,
        templates: dict[str, nx.DiGraph],
    ) -> dict[str, Any]:
        """Thực thi xử lý nặng ngoài luồng Tkinter."""
        started = time.perf_counter()
        if binary is None:
            gray = convert_to_grayscale(image)
            kernel = settings.gaussian_kernel
            if kernel % 2 == 0:
                kernel += 1
            blurred = apply_gaussian(gray, kernel)
            if settings.median_enabled:
                blurred = apply_median(blurred, settings.median_kernel)
            raw_binary, _ = threshold_image(
                blurred,
                method=settings.binary_method,
                fixed_threshold=settings.fixed_threshold,
                adaptive_block_size=settings.adaptive_block_size,
                adaptive_c=settings.adaptive_c,
            )
            if settings.deskew_enabled:
                angle = estimate_deskew_angle(raw_binary)
                if abs(angle) > 0.5:
                    image = deskew_image(image, -angle)
                    gray = convert_to_grayscale(image)
                    blurred = apply_gaussian(
                        gray,
                        settings.gaussian_kernel,
                    )
                    if settings.median_enabled:
                        blurred = apply_median(
                            blurred,
                            settings.median_kernel,
                        )
                    raw_binary, _ = threshold_image(
                        blurred,
                        method=settings.binary_method,
                        fixed_threshold=settings.fixed_threshold,
                        adaptive_block_size=settings.adaptive_block_size,
                        adaptive_c=settings.adaptive_c,
                    )
            if settings.deskew_enabled:
                angle = estimate_deskew_angle(raw_binary)
                if abs(angle) > 0.5:
                    image = deskew_image(image, -angle)
                    gray = convert_to_grayscale(image)
                    blurred = apply_gaussian(gray, kernel)
                    if settings.median_enabled:
                        blurred = apply_median(blurred, settings.median_kernel)
                    raw_binary, _ = threshold_image(
                        blurred,
                        method=settings.binary_method,
                        fixed_threshold=settings.fixed_threshold,
                        adaptive_block_size=settings.adaptive_block_size,
                        adaptive_c=settings.adaptive_c,
                    )
            binary = apply_morphology(
                raw_binary,
                settings.opening_kernel_size,
                settings.closing_kernel_size,
            )
        else:
            gray = convert_to_grayscale(image)
            blurred = apply_gaussian(gray, settings.gaussian_kernel)
            raw_binary = binary
        components = detect_components(binary)
        connections = detect_connections(binary, components)
        graph = build_flowchart_graph(components, connections)
        annotated = annotate_components(image, components, connections)
        recognition = recognize_flowchart(graph, templates, timeout_seconds=2.0)
        elapsed = time.perf_counter() - started
        return {
            "image": image,
            "gray": gray,
            "blurred": blurred,
            "raw_binary": raw_binary,
            "binary": binary,
            "components": components,
            "connections": connections,
            "graph": graph,
            "annotated": annotated,
            "recognition": recognition,
            "elapsed": elapsed,
        }

    def _apply_analysis_result(self, result: dict[str, Any]) -> None:
        """Cập nhật Tkinter chỉ trong callback của luồng chính."""
        self.image = result["image"]
        self.gray = result["gray"]
        self.blurred = result["blurred"]
        self.binary = result["binary"]
        self.components = result["components"]
        self.connections = result["connections"]
        self.graph = result["graph"]
        self.annotated = result["annotated"]
        elapsed = result["elapsed"]
        recognition = result["recognition"]
        ranking = recognition["matches"]

        self._show_step("gray", self.gray)
        self._show_step("blurred", self.blurred)
        self._show_step("binary", result["raw_binary"])
        self._show_step("clean", self.binary)
        self._draw_graph(self.graph)
        self._show_image("binary", self.binary)
        self._show_image("annotated", self.annotated)
        self.progress.configure(value=100)
        if self.graph.number_of_nodes() == 0:
            self.analysis = None
            self._set_details(
                "Không phát hiện thành phần sơ đồ. Hãy thử ảnh có nét rõ, "
                "nền sáng và hình khối đủ lớn."
            )
            self.status.set(f"Không tìm thấy khối ({elapsed:.2f} giây).")
        else:
            self.analysis = {
                "source": str(self.image_path) if self.image_path else None,
                "image_size": list(self.image.shape[:2][::-1]),
                "elapsed_seconds": elapsed,
                "nodes": [component.to_dict() for component in self.components],
                "edges": self.connections,
                "matches": ranking,
                "best_match": ranking[0]["template"] if ranking else None,
                "warning": (
                    "Điểm GED là điểm tương đồng với mẫu, không phải độ chính xác."
                ),
            }
            self._render_details(ranking, elapsed)
            self.status.set(
                f"Đã phát hiện {len(self.components)} nút, "
                f"{len(self.connections)} cạnh ({elapsed:.2f} giây)."
            )
        self.tabs.select(self.analysis_tab)

    def _render_details(self, ranking: list[dict[str, Any]], elapsed: float) -> None:
        for tree in (self.node_tree, self.edge_tree, self.match_tree):
            for item in tree.get_children():
                tree.delete(item)
        for node, data in self.graph.nodes(data=True):
            bbox = data.get("bbox", (0, 0, 0, 0))
            center = data.get("center", (0, 0))
            self.node_tree.insert(
                "",
                "end",
                values=(
                    node,
                    data.get("shape", ""),
                    center[0],
                    center[1],
                    bbox[2],
                    bbox[3],
                    round(float(data.get("area", 0.0)), 1),
                ),
            )
        for edge in self.connections:
            self.edge_tree.insert(
                "",
                "end",
                values=(
                    edge["source"],
                    edge["target"],
                    edge.get("direction", "không xác định"),
                    edge.get("length", ""),
                    edge.get("method", ""),
                ),
            )
        for match in ranking:
            self.match_tree.insert(
                "",
                "end",
                values=(
                    match["template"],
                    match["reference_nodes"],
                    match["reference_edges"],
                    f"{match['ged']:.2f}",
                    f"{match['similarity']:.1f}%",
                ),
            )
        self.process_text.configure(state="normal")
        self.process_text.delete("1.0", "end")
        self.process_text.insert(
            "1.0",
            "1. Đọc ảnh: thành công\n"
            "2. Grayscale: thành công\n"
            "3. Lọc nhiễu: thành công\n"
            "4. Nhị phân hóa: thành công\n"
            "5. Morphology: thành công\n"
            "6. Contour và phân loại hình: thành công\n"
            "7. Phát hiện cạnh: thành công\n"
            "8. Xây dựng đồ thị có hướng: thành công\n"
            f"9. So khớp GED: thành công ({elapsed:.3f} giây)",
        )
        self.process_text.configure(state="disabled")
        lines = [
            f"Nút: {len(self.components)}    Cạnh: {len(self.connections)}",
            f"Thời gian xử lý: {elapsed:.3f} giây",
            "",
            "DANH SÁCH NÚT",
        ]
        for node, data in self.graph.nodes(data=True):
            lines.append(f"  {node}: {data['shape']} | tâm={data['center']}")
        lines.extend(["", "DANH SÁCH CẠNH"])
        if self.connections:
            lines.extend(
                f"  {edge['source']} → {edge['target']} ({edge['direction']})"
                for edge in self.connections
            )
        else:
            lines.append("  Chưa phát hiện cạnh.")
        lines.extend(["", "SO SÁNH GRAPH EDIT DISTANCE"])
        lines.append("Mẫu                     Nút   Cạnh   GED   Tương đồng")
        for match in ranking:
            lines.append(
                f"{match['template']:<24} "
                f"{match['reference_nodes']:>2}    {match['reference_edges']:>2}   "
                f"{match['ged']:>5.2f}  {match['similarity']:>6.1f}%"
            )
        if ranking:
            lines.extend([
                "",
                f"Mẫu gần nhất: {ranking[0]['template']}",
                "Lưu ý: điểm tương đồng không phải độ chính xác đã kiểm chứng.",
            ])
        self._set_details("\n".join(lines))

    def _draw_graph(self, graph: nx.DiGraph) -> None:
        self.graph_axis.clear()
        self.graph_axis.axis("off")
        if graph.number_of_nodes():
            positions = {
                node: (data["center"][0], -data["center"][1])
                for node, data in graph.nodes(data=True)
            }
            labels = {
                node: f"{node}\n{data['shape']}"
                for node, data in graph.nodes(data=True)
            }
            shape_colors = {
                "Bắt đầu/Kết thúc": "#fef3c7",
                "Quy trình": "#dbeafe",
                "Quyết định": "#ede9fe",
                "Ra quyết định": "#ede9fe",
                "Đầu vào/Đầu ra": "#dcfce7",
            }
            shape_markers = {
                "Bắt đầu/Kết thúc": "s",
                "Quy trình": "s",
                "Quyết định": "D",
                "Ra quyết định": "D",
                "Đầu vào/Đầu ra": "p",
            }
            nodes_by_shape: dict[str, list[str]] = {}
            for node, data in graph.nodes(data=True):
                nodes_by_shape.setdefault(data["shape"], []).append(node)

            nx.draw_networkx_edges(
                graph,
                pos=positions,
                ax=self.graph_axis,
                edge_color="#64748b",
                width=2,
                arrows=True,
                arrowsize=18,
                arrowstyle="-|>",
                connectionstyle="arc3,rad=0.04",
            )
            for shape, nodes in nodes_by_shape.items():
                nx.draw_networkx_nodes(
                    graph,
                    pos=positions,
                    nodelist=nodes,
                    ax=self.graph_axis,
                    node_shape=shape_markers.get(shape, "o"),
                    node_color=shape_colors.get(shape, "#e2e8f0"),
                    edgecolors="#334155",
                    linewidths=1.5,
                    node_size=1700,
                )
            nx.draw_networkx_labels(
                graph,
                pos=positions,
                labels=labels,
                ax=self.graph_axis,
                font_size=8,
                font_family="sans-serif",
                font_color="#172033",
            )
            self.graph_axis.set_title(
                "Đồ thị theo vị trí các khối",
                fontsize=11,
                fontweight="bold",
                pad=10,
            )
            self.graph_axis.set_aspect("equal", adjustable="datalim")
            self.graph_axis.margins(0.12)
        else:
            self.graph_axis.text(
                0.5, 0.5, "Chưa có nút", ha="center", va="center",
                transform=self.graph_axis.transAxes,
            )
        self.figure_canvas.draw_idle()

    def _clear_graph(self, message: str) -> None:
        self.graph_axis.clear()
        self.graph_axis.axis("off")
        self.graph_axis.text(
            0.5, 0.5, message, ha="center", va="center",
            transform=self.graph_axis.transAxes,
        )
        self.figure_canvas.draw_idle()

    def _show_image(self, key: str, image: np.ndarray) -> None:
        if image.ndim == 2:
            rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        else:
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        width = round(520 * self.preview_zoom)
        height = round(320 * self.preview_zoom)
        self._set_photo(self.preview_labels[key], key, rgb, (width, height))

    def change_preview_zoom(self, delta: float) -> None:
        """Thay đổi kích thước hiển thị; không thay đổi kích thước ảnh gốc."""
        self.preview_zoom = max(0.5, min(2.0, self.preview_zoom + delta))
        if self.image is not None:
            self._show_image("original", self.image)
        if self.binary is not None:
            self._show_image("binary", self.binary)
        if self.annotated is not None:
            self._show_image("annotated", self.annotated)

    def _show_step(self, key: str, image: np.ndarray) -> None:
        if image.ndim == 2:
            rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        else:
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        self._set_photo(self.step_labels[key], f"step_{key}", rgb, (620, 350))

    def _set_photo(
        self, label: ttk.Label, key: str, rgb: np.ndarray, size: tuple[int, int]
    ) -> None:
        pil_image = Image.fromarray(rgb)
        pil_image.thumbnail(size, Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(pil_image)
        self._photos[key] = photo
        label.configure(image=photo, text="")

    def _set_details(self, text: str) -> None:
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", text)
        self.details.configure(state="disabled")

    def open_graph_editor(self) -> None:
        """Mở cửa sổ chỉnh sửa node/edge; không chỉnh ảnh gốc."""
        if self.graph is None:
            messagebox.showwarning(
                "Chưa có đồ thị",
                "Hãy phân đoạn sơ đồ trước khi chỉnh sửa.",
            )
            return
        window = tk.Toplevel(self.root)
        window.title("Chỉnh sửa đồ thị")
        window.geometry("620x520")

        node_frame = ttk.LabelFrame(window, text="Node", padding=8)
        node_frame.pack(fill="x", padx=8, pady=8)
        ttk.Label(node_frame, text="ID").grid(row=0, column=0)
        node_id = ttk.Entry(node_frame, width=10)
        node_id.grid(row=0, column=1, padx=5)
        ttk.Label(node_frame, text="Loại").grid(row=0, column=2)
        shape = ttk.Combobox(
            node_frame,
            values=SHAPE_NAMES,
            state="readonly",
            width=24,
        )
        shape.current(1)
        shape.grid(row=0, column=3, padx=5)

        def add_node_action() -> None:
            try:
                add_node(self.graph, node_id.get().strip(), shape.get())
                self._refresh_edited_graph()
            except (KeyError, ValueError) as error:
                messagebox.showerror("Không thể thêm node", str(error))

        def change_shape_action() -> None:
            try:
                change_node_shape(self.graph, node_id.get().strip(), shape.get())
                self._refresh_edited_graph()
            except KeyError as error:
                messagebox.showerror("Không thể đổi loại", str(error))

        def remove_node_action() -> None:
            try:
                remove_node(self.graph, node_id.get().strip())
                self._refresh_edited_graph()
            except KeyError as error:
                messagebox.showerror("Không thể xóa node", str(error))

        ttk.Button(node_frame, text="Thêm", command=add_node_action).grid(row=0, column=4)
        ttk.Button(node_frame, text="Đổi loại", command=change_shape_action).grid(row=0, column=5)
        ttk.Button(node_frame, text="Xóa", command=remove_node_action).grid(row=0, column=6)

        edge_frame = ttk.LabelFrame(window, text="Edge", padding=8)
        edge_frame.pack(fill="x", padx=8, pady=8)
        ttk.Label(edge_frame, text="Nguồn").grid(row=0, column=0)
        source = ttk.Entry(edge_frame, width=10)
        source.grid(row=0, column=1, padx=5)
        ttk.Label(edge_frame, text="Đích").grid(row=0, column=2)
        target = ttk.Entry(edge_frame, width=10)
        target.grid(row=0, column=3, padx=5)
        ttk.Label(edge_frame, text="Hướng").grid(row=0, column=4)
        direction = ttk.Entry(edge_frame, width=14)
        direction.insert(0, "không xác định")
        direction.grid(row=0, column=5, padx=5)

        def add_edge_action() -> None:
            try:
                add_edge(
                    self.graph,
                    source.get().strip(),
                    target.get().strip(),
                    direction.get().strip(),
                )
                self._refresh_edited_graph()
            except (KeyError, ValueError) as error:
                messagebox.showerror("Không thể thêm edge", str(error))

        def remove_edge_action() -> None:
            try:
                remove_edge(
                    self.graph,
                    source.get().strip(),
                    target.get().strip(),
                )
                self._refresh_edited_graph()
            except KeyError as error:
                messagebox.showerror("Không thể xóa edge", str(error))

        def change_direction_action() -> None:
            try:
                change_edge_direction(
                    self.graph,
                    source.get().strip(),
                    target.get().strip(),
                    direction.get().strip(),
                )
                self._refresh_edited_graph()
            except KeyError as error:
                messagebox.showerror("Không thể đổi hướng", str(error))

        ttk.Button(edge_frame, text="Thêm", command=add_edge_action).grid(row=0, column=6)
        ttk.Button(edge_frame, text="Xóa", command=remove_edge_action).grid(row=0, column=7)
        ttk.Button(edge_frame, text="Đổi hướng", command=change_direction_action).grid(row=0, column=8)

        text = tk.Text(window, wrap="word", font=("Consolas", 9))
        text.pack(fill="both", expand=True, padx=8, pady=8)
        text.insert("1.0", "Điều chỉnh node/edge sẽ cập nhật đồ thị, bảng dữ liệu và kết quả.")
        text.configure(state="disabled")

    def _refresh_edited_graph(self) -> None:
        if self.graph is None:
            return
        self.connections = [
            {
                "source": source,
                "target": target,
                "direction": data.get("direction", "không xác định"),
                "method": data.get("method", "manual"),
            }
            for source, target, data in self.graph.edges(data=True)
        ]
        self._draw_graph(self.graph)
        recognition = recognize_flowchart(self.graph, self.templates)
        ranking = recognition["matches"]
        elapsed = 0.0
        self._render_details(ranking, elapsed)
        if ranking:
            self.analysis = {
                "source": str(self.image_path) if self.image_path else None,
                "elapsed_seconds": elapsed,
                "node_count": self.graph.number_of_nodes(),
                "edge_count": self.graph.number_of_edges(),
                "matches": ranking,
                "best_match": recognition["best_match"]["template"],
                "warnings": recognition["validation"]["warnings"],
            }
        self.status.set(
            f"Đã chỉnh sửa đồ thị: {self.graph.number_of_nodes()} node, "
            f"{self.graph.number_of_edges()} edge"
        )

    def open_template_manager(self) -> None:
        """Cho phép xem danh sách và xóa mẫu; thêm/sửa dùng JSON hợp lệ."""
        window = tk.Toplevel(self.root)
        window.title("Thư viện đồ thị mẫu")
        window.geometry("620x420")
        tree = ttk.Treeview(
            window,
            columns=("name", "description", "nodes", "edges"),
            show="headings",
        )
        tree.heading("name", text="Tên mẫu")
        tree.heading("description", text="Mô tả")
        tree.heading("nodes", text="Node")
        tree.heading("edges", text="Edge")
        tree.column("name", width=180)
        tree.column("description", width=220)
        tree.column("nodes", width=60)
        tree.column("edges", width=60)
        tree.pack(fill="both", expand=True, padx=8, pady=8)
        items = load_template_items()
        for item in items:
            tree.insert(
                "",
                "end",
                values=(
                    item["name"],
                    item.get("description", ""),
                    len(item["nodes"]),
                    len(item["edges"]),
                ),
            )

        def delete_selected() -> None:
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Chưa chọn mẫu", "Hãy chọn một mẫu.")
                return
            name = str(tree.item(selected[0], "values")[0])
            if not messagebox.askyesno("Xóa mẫu", f"Xóa mẫu '{name}'?"):
                return
            try:
                delete_template(name)
                tree.delete(selected[0])
                self.templates = load_templates()
            except (KeyError, ValueError) as error:
                messagebox.showerror("Không thể xóa mẫu", str(error))

        def edit_template_dialog() -> None:
            selected = tree.selection()
            original_name = None
            if selected:
                original_name = str(tree.item(selected[0], "values")[0])
                original_item = next(
                    item for item in load_template_items()
                    if item["name"] == original_name
                )
                initial_text = json.dumps(
                    original_item, ensure_ascii=False, indent=2
                )
            else:
                initial_text = json.dumps(
                    {
                        "name": "G6 - Mẫu mới",
                        "description": "Mô tả mẫu",
                        "nodes": [
                            {"id": "S", "shape": "Bắt đầu/Kết thúc"},
                            {"id": "P", "shape": "Quy trình"},
                            {"id": "E", "shape": "Bắt đầu/Kết thúc"},
                        ],
                        "edges": [["S", "P"], ["P", "E"]],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            dialog = tk.Toplevel(window)
            dialog.title("Thêm hoặc sửa mẫu")
            dialog.geometry("600x520")
            editor = tk.Text(dialog, font=("Consolas", 10), wrap="word")
            editor.pack(fill="both", expand=True, padx=8, pady=8)
            editor.insert("1.0", initial_text)

            def save_template_action() -> None:
                try:
                    item = json.loads(editor.get("1.0", "end"))
                    if original_name:
                        update_template(original_name, item)
                    else:
                        add_template(item)
                    self.templates = load_templates()
                    dialog.destroy()
                    messagebox.showinfo("Đã lưu", "Thư viện mẫu đã được cập nhật.")
                except (json.JSONDecodeError, KeyError, ValueError) as error:
                    messagebox.showerror("Mẫu không hợp lệ", str(error))

            ttk.Button(
                dialog,
                text="Lưu mẫu",
                command=save_template_action,
            ).pack(pady=8)

        def restore_templates_action() -> None:
            if not messagebox.askyesno(
                "Khôi phục mẫu",
                "Khôi phục toàn bộ G1-G5 mặc định?",
            ):
                return
            try:
                restore_default_templates()
                self.templates = load_templates()
                for item in tree.get_children():
                    tree.delete(item)
                for item in load_template_items():
                    tree.insert(
                        "",
                        "end",
                        values=(
                            item["name"],
                            item.get("description", ""),
                            len(item["nodes"]),
                            len(item["edges"]),
                        ),
                    )
            except (KeyError, ValueError, OSError) as error:
                messagebox.showerror("Không thể khôi phục", str(error))

        button_frame = ttk.Frame(window)
        button_frame.pack(pady=8)
        ttk.Button(
            button_frame,
            text="Thêm mẫu",
            command=edit_template_dialog,
        ).pack(side="left", padx=4)
        ttk.Button(
            button_frame,
            text="Sửa mẫu",
            command=edit_template_dialog,
        ).pack(side="left", padx=4)
        ttk.Button(
            button_frame,
            text="Xóa mẫu",
            command=delete_selected,
        ).pack(side="left", padx=4)
        ttk.Button(
            button_frame,
            text="Khôi phục mặc định",
            command=restore_templates_action,
        ).pack(side="left", padx=4)

    def load_graph(self) -> None:
        selected = filedialog.askopenfilename(
            title="Tải đồ thị JSON",
            filetypes=[("JSON", "*.json")],
        )
        if not selected:
            return
        try:
            self.graph = load_graph_json(selected)
            self.components = []
            self.connections = [
                {
                    "source": source,
                    "target": target,
                    "direction": data.get("direction", "không xác định"),
                    "method": data.get("method", "manual"),
                }
                for source, target, data in self.graph.edges(data=True)
            ]
            self._draw_graph(self.graph)
            recognition = recognize_flowchart(self.graph, self.templates)
            ranking = recognition["matches"]
            self._render_details(ranking, 0.0)
            self.status.set(
                f"Đã tải đồ thị: {self.graph.number_of_nodes()} node"
            )
        except (ValueError, KeyError, json.JSONDecodeError) as error:
            self._show_error("Không tải được đồ thị", error)

    def export_analysis(self) -> None:
        if self.graph is None:
            messagebox.showwarning("Chưa có kết quả", "Hãy phân tích hoặc tải đồ thị.")
            return
        target = filedialog.asksaveasfilename(
            title="Xuất báo cáo",
            initialdir=PROJECT_ROOT / "results",
            defaultextension=".xlsx",
            filetypes=[
                ("Excel", "*.xlsx"),
                ("CSV", "*.csv"),
                ("Đồ thị JSON", "*.json"),
                ("Báo cáo HTML", "*.html"),
                ("Báo cáo PDF", "*.pdf"),
            ],
        )
        if not target:
            return
        try:
            path = Path(target)
            ranking = rank_references(self.graph, self.templates)
            if path.suffix.lower() == ".xlsx":
                exported = export_excel(path, self.graph, ranking)
            elif path.suffix.lower() == ".csv":
                export_nodes_edges_csv(path, self.graph)
                exported = path
            elif path.suffix.lower() == ".json":
                exported = export_graph_json(path, self.graph)
            elif path.suffix.lower() == ".html":
                report = {
                    "source": str(self.image_path) if self.image_path else "Đồ thị tải từ JSON",
                    "elapsed_seconds": 0.0,
                    "node_count": self.graph.number_of_nodes(),
                    "edge_count": self.graph.number_of_edges(),
                    "best_match": ranking[0]["template"] if ranking else None,
                    "matches": ranking,
                    "warnings": validate_graph(self.graph)["warnings"],
                }
                exported = export_html_report(
                    path,
                    report,
                    self.annotated,
                )
            else:
                report = {
                    "source": str(self.image_path) if self.image_path else "Đồ thị tải từ JSON",
                    "elapsed_seconds": 0.0,
                    "node_count": self.graph.number_of_nodes(),
                    "edge_count": self.graph.number_of_edges(),
                    "best_match": ranking[0]["template"] if ranking else None,
                    "matches": ranking,
                    "warnings": validate_graph(self.graph)["warnings"],
                }
                exported = export_pdf_report(
                    path,
                    report,
                    self.annotated,
                )
            self.status.set(f"Đã xuất báo cáo: {exported.name}")
            messagebox.showinfo("Xuất thành công", str(exported))
        except (ValueError, OSError, nx.NetworkXException) as error:
            self._show_error("Không xuất được báo cáo", error)

    def show_help(self) -> None:
        messagebox.showinfo(
            "Hướng dẫn",
            "1. Chọn ảnh PNG/JPG/JPEG/BMP.\n"
            "2. Chọn tham số tiền xử lý nếu cần.\n"
            "3. Nhấn Tiền xử lý và Phân đoạn + tạo đồ thị.\n"
            "4. Kiểm tra Node/Edge trong các tab chi tiết.\n"
            "5. Chỉnh sửa đồ thị thủ công khi phát hiện sai.\n"
            "6. Xuất CSV, Excel, JSON hoặc HTML.",
        )

    def process_folder(self) -> None:
        """Xử lý thư mục trong worker; callback chỉ chạy trong luồng Tkinter."""
        source_directory = filedialog.askdirectory(title="Chọn thư mục ảnh đầu vào")
        if not source_directory:
            return
        try:
            self.status.set("Đang xử lý thư mục trong luồng nền...")
            self.progress.configure(value=10)
            source = Path(source_directory)
            templates = dict(self.templates)
            settings = ProcessingSettings(
                gaussian_kernel=int(self.gaussian_kernel_var.get()),
                median_enabled=bool(self.median_enabled_var.get()),
                binary_method=str(self.binary_method_var.get()),
                fixed_threshold=int(self.fixed_threshold_var.get()),
                deskew_enabled=bool(self.deskew_enabled_var.get()),
                adaptive_block_size=self.settings.adaptive_block_size,
                adaptive_c=self.settings.adaptive_c,
                opening_kernel_size=self.settings.opening_kernel_size,
                closing_kernel_size=self.settings.closing_kernel_size,
            )
            self.worker.submit(
                lambda: self._process_folder_task(source, settings, templates),
                on_done=self._apply_batch_result,
                on_error=lambda error: self._show_error(
                    "Không xử lý được thư mục",
                    error,
                ),
            )
        except RuntimeError as error:
            self._show_error("Tác vụ đang chạy", error)

    def _process_folder_task(
        self,
        source: Path,
        settings: ProcessingSettings,
        templates: dict[str, nx.DiGraph],
    ) -> dict[str, Any]:
        supported = {".png", ".jpg", ".jpeg", ".bmp"}
        image_paths = sorted(
            path for path in source.iterdir()
            if path.is_file() and path.suffix.lower() in supported
        )
        output_directory = PROJECT_ROOT / "results" / "batch"
        output_directory.mkdir(parents=True, exist_ok=True)
        successful = 0
        failures: list[str] = []
        for path in image_paths:
            try:
                loaded = load_image(path, settings)
                image = loaded.processing
                started = time.perf_counter()
                gray = convert_to_grayscale(image)
                blurred = apply_gaussian(
                    gray,
                    settings.gaussian_kernel,
                )
                if settings.median_enabled:
                    blurred = apply_median(blurred, settings.median_kernel)
                raw_binary, _ = threshold_image(
                    blurred,
                    method=settings.binary_method,
                    fixed_threshold=settings.fixed_threshold,
                    adaptive_block_size=settings.adaptive_block_size,
                    adaptive_c=settings.adaptive_c,
                )
                binary = apply_morphology(
                    raw_binary,
                    settings.opening_kernel_size,
                    settings.closing_kernel_size,
                )
                components = detect_components(binary)
                connections = detect_connections(binary, components)
                graph = build_flowchart_graph(components, connections)
                annotated = annotate_components(image, components, connections)
                ranking = rank_references(graph, templates)
                elapsed = time.perf_counter() - started

                success, encoded = cv2.imencode(
                    ".png",
                    annotated,
                )
                if not success:
                    raise OSError("Không mã hóa được ảnh kết quả.")
                encoded.tofile(output_directory / f"{path.stem}_annotated.png")
                report = {
                    "source": str(path),
                    "image_size": [image.shape[1], image.shape[0]],
                    "elapsed_seconds": elapsed,
                    "nodes": [component.to_dict() for component in components],
                    "edges": connections,
                    "matches": ranking,
                    "best_match": ranking[0]["template"] if ranking else None,
                }
                (output_directory / f"{path.stem}_analysis.json").write_text(
                    json.dumps(report, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                successful += 1
            except (ValueError, cv2.error, nx.NetworkXException, TimeoutError, OSError) as error:
                failures.append(f"{path.name}: {error}")
        summary = {
            "source_directory": str(source),
            "output_directory": str(output_directory),
            "total": len(image_paths),
            "successful": successful,
            "failed": len(failures),
            "failures": failures,
        }
        (output_directory / "batch_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return summary

    def _apply_batch_result(self, summary: dict[str, Any]) -> None:
        self.progress.configure(value=100)
        self.status.set(
            f"Xử lý thư mục hoàn tất: "
            f"{summary['successful']}/{summary['total']} ảnh"
        )
        messagebox.showinfo(
            "Hoàn tất xử lý thư mục",
            f"Thành công: {summary['successful']}/{summary['total']}\n"
            f"Kết quả: {summary['output_directory']}",
        )

    def _process_folder_synchronous(self) -> None:
        """Tiền xử lý và phân tích tất cả ảnh hợp lệ trong một thư mục."""
        source_directory = filedialog.askdirectory(title="Chọn thư mục ảnh đầu vào")
        if not source_directory:
            return
        source = Path(source_directory)
        supported = {".png", ".jpg", ".jpeg", ".bmp"}
        image_paths = sorted(
            path for path in source.iterdir()
            if path.is_file() and path.suffix.lower() in supported
        )
        if not image_paths:
            messagebox.showwarning(
                "Không có ảnh",
                "Thư mục không có PNG/JPG/JPEG/BMP.",
            )
            return

        output_directory = PROJECT_ROOT / "results" / "batch"
        output_directory.mkdir(parents=True, exist_ok=True)
        self.progress.configure(value=0)
        successful = 0
        failures: list[str] = []
        for index, path in enumerate(image_paths, 1):
            try:
                started = time.perf_counter()
                loaded = load_image(path, self.settings)
                image = loaded.processing
                gray = convert_to_grayscale(image)
                blurred = gaussian_blur(gray)
                binary = clean_binary(make_binary(blurred))
                components = detect_components(binary)
                connections = detect_connections(binary, components)
                graph = build_flowchart_graph(components, connections)
                annotated = annotate_components(image, components, connections)
                ranking = rank_references(graph, self.templates)
                elapsed = time.perf_counter() - started

                output_image = output_directory / f"{path.stem}_annotated.png"
                success, encoded_output = cv2.imencode(".png", annotated)
                if not success:
                    raise OSError("Không mã hóa được ảnh kết quả.")
                encoded_output.tofile(output_image)

                report = {
                    "source": str(path),
                    "image_size": [image.shape[1], image.shape[0]],
                    "elapsed_seconds": elapsed,
                    "nodes": [component.to_dict() for component in components],
                    "edges": connections,
                    "matches": ranking,
                    "best_match": ranking[0]["template"] if ranking else None,
                    "warning": (
                        "Điểm GED là điểm tương đồng với mẫu, "
                        "không phải độ chính xác."
                    ),
                }
                (output_directory / f"{path.stem}_analysis.json").write_text(
                    json.dumps(report, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                successful += 1
            except (ValueError, cv2.error, nx.NetworkXException, TimeoutError, OSError) as error:
                failures.append(f"{path.name}: {error}")

            percent = 100.0 * index / len(image_paths)
            self.progress.configure(value=percent)
            self.status.set(
                f"Đang xử lý thư mục: {index}/{len(image_paths)} "
                f"- thành công {successful}"
            )
            self.root.update_idletasks()

        summary = {
            "source_directory": str(source),
            "output_directory": str(output_directory),
            "total": len(image_paths),
            "successful": successful,
            "failed": len(failures),
            "failures": failures,
        }
        (output_directory / "batch_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.status.set(
            f"Xử lý thư mục hoàn tất: {successful}/{len(image_paths)} ảnh"
        )
        messagebox.showinfo(
            "Hoàn tất xử lý thư mục",
            f"Thành công: {successful}/{len(image_paths)}\n"
            f"Kết quả: {output_directory}",
        )

    def save_annotated(self) -> None:
        if self.annotated is None:
            messagebox.showwarning(
                "Chưa có kết quả", "Hãy phân đoạn sơ đồ trước khi lưu ảnh."
            )
            return
        target = filedialog.asksaveasfilename(
            title="Lưu ảnh kết quả",
            initialdir=PROJECT_ROOT / "results",
            initialfile=(
                f"{self.image_path.stem}_annotated.png"
                if self.image_path else "flowchart_annotated.png"
            ),
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg"), ("BMP", "*.bmp")],
        )
        if target:
            try:
                self._write_image(Path(target), self.annotated)
                self.status.set(f"Đã lưu ảnh: {Path(target).name}")
            except OSError as error:
                self._show_error("Không lưu được ảnh", error)

    def save_report(self) -> None:
        if self.analysis is None:
            messagebox.showwarning(
                "Chưa có báo cáo", "Hãy phân tích ảnh trước khi lưu báo cáo."
            )
            return
        target = filedialog.asksaveasfilename(
            title="Lưu báo cáo phân tích",
            initialdir=PROJECT_ROOT / "results",
            initialfile=(
                f"{self.image_path.stem}_analysis.json"
                if self.image_path else "flowchart_analysis.json"
            ),
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
        )
        if target:
            try:
                Path(target).write_text(
                    json.dumps(self.analysis, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                self.status.set(f"Đã lưu báo cáo: {Path(target).name}")
            except OSError as error:
                self._show_error("Không lưu được báo cáo", error)

    @staticmethod
    def _write_image(path: Path, image: np.ndarray) -> None:
        extension = path.suffix.lower() or ".png"
        try:
            success, encoded = cv2.imencode(extension, image)
        except cv2.error as error:
            raise OSError(f"Không hỗ trợ định dạng ảnh {extension}.") from error
        if not success:
            raise OSError(f"Không mã hóa được ảnh với định dạng {extension}.")
        encoded.tofile(path)

    def _show_error(self, title: str, error: Exception) -> None:
        self.logger.exception("%s: %s", title, error)
        self.status.set(f"{title}: {error}")
        messagebox.showerror(title, str(error))

    def _poll_worker(self) -> None:
        """Chuyển kết quả worker sang luồng Tkinter an toàn."""
        self.worker.poll_completion()
        self.root.after(100, self._poll_worker)


def launch() -> None:
    """Khởi chạy giao diện."""
    root = tk.Tk()
    app = FlowchartApp(root)
    def on_close() -> None:
        app.worker.shutdown()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()