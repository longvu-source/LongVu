# Nhận dạng sơ đồ khối dựa trên đồ thị

Đề tài: **Nhận dạng ký hiệu hoặc sơ đồ đơn giản dựa trên đồ thị**

Môn học: **Thực hành xử lý ảnh và thị giác máy tính**

Yêu cầu: tiền xử lý và phân đoạn thành phần sơ đồ; biểu diễn thành phần thành nút, quan hệ thành cạnh; xây dựng các mẫu đồ thị tham chiếu G1–G5; so sánh cấu trúc bằng Graph Edit Distance để nhận dạng sơ đồ.

Ứng dụng desktop Python/Tkinter xử lý ảnh theo hướng truyền thống: OpenCV phân đoạn thành phần, NetworkX xây dựng đồ thị có hướng và so sánh GED với bốn cấu trúc mẫu. Mã được chia module; `main.py` là điểm khởi chạy.

Phiên bản hiện hỗ trợ G1–G5, tạo bộ ảnh mẫu, làm mới, điều chỉnh tham số tiền xử lý, worker nền, chỉnh sửa Node/Edge thủ công, tải/lưu đồ thị JSON, xử lý hàng loạt, xuất CSV/Excel/JSON/HTML/PDF và ghi log vào `results/application.log`.

## Chạy trên Windows và VS Code

Mở PowerShell ở thư mục dự án:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Trong VS Code, mở thư mục này, chọn interpreter `.venv` và chạy `main.py`. Nếu PowerShell chặn kích hoạt môi trường, có thể gọi trực tiếp `.\.venv\Scripts\python.exe main.py`.

## Sử dụng

1. **Mở ảnh** PNG/JPG/JPEG/BMP. Kích thước hiển thị ngay dưới thanh công cụ.
2. **Tiền xử lý** để xem ảnh xám, Gaussian Blur, Otsu và morphology.
3. **Phân đoạn + tạo đồ thị** để vẽ bounding box, danh sách nút/cạnh, đồ thị và bảng GED.
4. **Xử lý thư mục** để phân tích hàng loạt tất cả PNG/JPG/JPEG/BMP trong thư mục; kết quả được lưu vào `results/batch` cùng báo cáo từng ảnh và `batch_summary.json`.
5. **Lưu ảnh kết quả** hoặc **Lưu báo cáo** (JSON).

Ảnh sơ đồ nên có nền sáng, nét tối rõ và các khối đủ lớn. Nhãn chữ bên trong khối được giữ trong contour nhưng không được OCR. Đường kết nối thẳng được phát hiện bằng Hough; đường gấp khúc, giao cắt, mũi tên chồng lên biên và ảnh nghiêng cần xác minh thủ công. Chiều cạnh hiện suy luận từ tọa độ (trên xuống, trái sang phải), không nhận dạng đầu mũi tên để xác định chiều trong mọi trường hợp.

## Thuật toán và module

| Module | Vai trò |
|---|---|
| `preprocessing/grayscale.py` | Chuyển ảnh BGR sang grayscale |
| `preprocessing/noise_removal.py` | Gaussian Blur giảm nhiễu |
| `preprocessing/threshold.py` | Otsu threshold, Opening/Closing |
| `segmentation/contour_detection.py` | Contour, bounding box, HoughLinesP, ảnh chú thích |
| `segmentation/shape_detection.py` | Polygon approximation, tỉ lệ khung, độ tròn để phân loại |
| `graph/graph_builder.py` | Tạo `networkx.DiGraph`, lưu hình và vị trí |
| `graph/graph_templates.py`, `graph/templates.json` | Đọc mẫu có thể mở rộng G1–G4 |
| `graph/graph_matching.py` | GED có hướng; chi phí thay thế nhãn hình và cấu trúc cạnh |
| `interface/gui.py` | Giao diện và điều phối các công đoạn |

GED có độ phức tạp cao trên đồ thị lớn. Ứng dụng đặt timeout cho từng mẫu và báo lỗi nếu không tính được; giảm kích thước sơ đồ khi gặp timeout. Phần trăm GED chỉ là **điểm tương đồng**, không phải accuracy.

## Bộ dữ liệu và kiểm thử

Tạo 20 sơ đồ tổng hợp có nhãn:

```powershell
python images\generate_dataset.py
python images\evaluate_dataset.py
```

Ảnh và `labels.csv` được ghi vào `images\input\generated_20`. Dữ liệu có 4 cấu trúc × 5 ảnh, gồm biến thể sạch, nhiễu, mờ và đổi kích thước. Đây là dữ liệu tổng hợp ban đầu; chưa được dùng để tuyên bố độ chính xác trên ảnh thực. Ghi số đo thực tế và phương pháp tính trong [report_guide.md](report/report_guide.md).

Lưu kết quả phân tích riêng vào `results`; không ghi đè ảnh đầu vào. Mẫu đồ thị có thể bổ sung/chỉnh sửa trong `graph/templates.json`.
