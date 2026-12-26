# Bộ dữ liệu mẫu

- `input/`: ảnh sơ đồ do người dùng hoặc người kiểm thử cung cấp.
- `templates/`: ảnh mẫu G1-G5 nếu được thu thập.
- `expected/`: ground-truth dạng JSON/CSV.

Không tự động coi ảnh tổng hợp trong `images/input/generated_20` là dữ liệu thực.
Thêm ảnh thực chỉ khi đã gán nhãn thủ công:

```text
labels.csv:
file,template,node_count,edge_count,ground_truth_nodes,ground_truth_edges
```

`ground_truth_nodes` là JSON danh sách có `shape` và `bbox`.
`ground_truth_edges` là JSON danh sách cặp index node.
