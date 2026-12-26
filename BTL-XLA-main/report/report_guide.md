# Hướng dẫn hoàn thiện báo cáo môn học

> Tài liệu này trình bày cơ sở và khung đánh giá. Không điền số liệu giả: các bảng kết quả phải được hoàn thiện sau khi chạy trên bộ dữ liệu có nhãn.

## Chương 1. Tổng quan đề tài

Trình bày lý do chọn bài toán sơ đồ khối, mục tiêu chuyển ảnh thành biểu diễn đồ thị có hướng, phạm vi xử lý ảnh sơ đồ nền sáng/nét tối, và phương pháp nghiên cứu theo pipeline: tiền xử lý → phân đoạn → nhận dạng hình → phát hiện kết nối → so khớp đồ thị.

## Chương 2. Cơ sở lý thuyết

* **Grayscale conversion:** chuyển BGR sang một kênh cường độ để giảm dữ liệu màu nhưng giữ tương phản nét.
* **Gaussian Blur:** tích chập ảnh với kernel Gaussian nhằm giảm nhiễu cao tần trước khi phân ngưỡng.
* **Otsu threshold:** tự chọn ngưỡng phân tách hai lớp dựa trên phương sai giữa lớp; ảnh nhị phân của ứng dụng quy ước nét vẽ là trắng.
* **Morphology:** Opening (erosion rồi dilation) loại nhiễu nhỏ; Closing (dilation rồi erosion) lấp khe hở nhỏ. Kích thước kernel ảnh hưởng trực tiếp nét mảnh.
* **Contour Detection:** `findContours` lấy biên vùng nét trắng; lọc theo diện tích/kích thước trước khi phân loại.
* **Polygon Approximation:** `approxPolyDP` rút gọn đường bao theo sai số tương đối chu vi. Số đỉnh, tỉ lệ khung và độ tròn hỗ trợ nhận diện hình.
* **Hough Line Transform:** `HoughLinesP` phát hiện đoạn thẳng trên ảnh nhị phân; hai đầu mút được ghép gần bounding box để tạo quan hệ có hướng. Các cạnh gấp khúc, giao cắt, mũi tên sát khối vẫn là giới hạn.
* **Đồ thị có hướng:** khối là nút, luồng nối là cạnh; nút lưu loại hình, vị trí và bounding box.
* **Graph Edit Distance (GED):** chi phí biến đổi tối thiểu gồm xóa/thêm nút, xóa/thêm cạnh và thay thế nhãn nút. GED chuẩn hóa tạo điểm tương đồng để xếp hạng mẫu, không thể diễn giải là accuracy.

## Chương 3. Phân tích và thiết kế

Kiến trúc module: `preprocessing` (ảnh xám, lọc, phân ngưỡng), `segmentation` (contour/hình/kết nối), `graph` (DiGraph, mẫu JSON, GED), `interface` (Tkinter), `images` (đầu vào và dữ liệu sinh), `results` (ảnh/báo cáo xuất), `report` (tài liệu môn học). Mô tả luồng dữ liệu và ảnh trung gian trên tab giao diện.

## Chương 4. Xây dựng và triển khai

Ghi phiên bản Python/thư viện thực tế trong môi trường; trình bày các hàm trong từng module, cấu trúc JSON mẫu G1–G5, giao diện và định dạng JSON báo cáo. Cách cài/chạy được ghi trong `README.md`.

## Chương 5. Thực nghiệm và đánh giá

`python images/generate_dataset.py` sinh 20 ảnh tổng hợp có CSV nhãn cho bốn cấu trúc và bốn biến thể chất lượng. Chạy `python images/evaluate_dataset.py` để đo precision/recall/F1 thành phần theo IoU, phân loại hình trên thành phần ghép đúng, precision/recall/F1 cạnh, accuracy nhận dạng mẫu và thời gian trung bình; kết quả JSON được ghi cùng bộ dữ liệu. Đây là bộ kiểm thử tổng hợp ban đầu, không đại diện cho ảnh chụp/tài liệu thực tế. Bổ sung thêm ảnh thực có nhãn và ghi rõ cách chia dữ liệu.

| Chỉ số | Cách tính |
|---|---|
| Phát hiện hình chính xác | số khối ghép đúng IoU có nhãn hình đúng / số khối đã ghép đúng |
| Phân đoạn thành phần | precision, recall, F1 khi ghép khối dự đoán với ground truth theo IoU ≥ 0,5 |
| Phát hiện kết nối | precision, recall, F1 trên tập cặp cạnh có hướng |
| Nhận dạng sơ đồ | số ảnh có mẫu gần nhất đúng / tổng số ảnh có nhãn |
| Thời gian xử lý | thời gian từng ảnh qua tiền xử lý, phát hiện và so khớp; nêu cấu hình máy |

| Tập dữ liệu | Ảnh | Precision nút | Recall nút | F1 phân đoạn | Đúng loại hình* | F1 cạnh | Nhận dạng đúng | Thời gian TB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Tổng hợp sinh bởi ứng dụng | 20 | 80,9% | 93,7% | 86,8% | 97,8% | 61,5% | 75,0% | 0,793 giây |

*Độ đúng loại hình được tính trên các thành phần ghép đúng. Các con số trên là kết quả thực tế của `images/evaluate_dataset.py` trên bộ tổng hợp hiện tại, không đại diện cho tài liệu/ảnh chụp thực tế; thời gian phụ thuộc máy và số lần GED hết timeout. Không xem điểm tương đồng GED là độ chính xác. Khi bảo vệ, nên bổ sung ảnh thực được gán nhãn, ghi cấu hình máy, và so sánh riêng lỗi do nét đứt, chữ, đường gấp khúc, giao cắt và độ nghiêng.

## Chương 6. Kết luận và hướng phát triển

Đánh giá kết quả dựa trên số liệu thực nghiệm; nêu rõ hệ thống hiện dùng quy tắc hình học truyền thống và kết nối Hough nên chưa đảm bảo mọi sơ đồ. Hướng phát triển: skeleton/đồ thị đường nét, ghép đường gấp khúc qua nút giao, hiệu chỉnh nghiêng, trích xuất nội dung khối, và bộ dữ liệu chuẩn lớn hơn.
