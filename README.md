# README — 3DM Algorithm Comparator (main_app.py)

## 1. Giới thiệu

File `main_app.py` là **tầng tích hợp hệ thống (System Integration Layer)** cho dự án giải toán Ghép cặp 3 chiều (3-Dimensional Matching — 3DM).

**Mục đích**:
- Cung cấp giao diện đồ hoạ (GUI) cho người dùng để chạy và so sánh 4 thuật toán.
- **Không** chứa bất kỳ logic thuật toán nào. Toàn bộ phần xử lý được uỷ quyền hoàn toàn cho 4 file thuật toán gốc.

---

## 2. Kiến trúc

```
main_app.py   (Integration Layer — GUI + Wrapper)
     │
     ├── import greedy_3dm          ← greedy.py
     ├── import backtracking_3dm    ← backtracking_3dm.py
     ├── import solve_3DM_from_csv  ← ILP_3dm.py
     └── import run_ma              ← memetic_algorithm_3dm.py
```

| Tầng | File | Trách nhiệm |
|---|---|---|
| **Tầng thuật toán** | `greedy.py`, `backtracking_3dm.py`, `ILP_3dm.py`, `memetic_algorithm_3dm.py` | Chứa toàn bộ logic giải toán |
| **Tầng tích hợp** | `main_app.py` | Import, wrapper call, GUI, biểu đồ |

### Cơ chế an toàn
- **Graceful Import**: Nếu thiếu thư viện (ví dụ: ortools), app vẫn mở được. Chỉ thuật toán thiếu thư viện bị disable.
- **Thread-safe UI**: Mọi update giao diện từ background thread đi qua `queue.Queue` + `self.after()`.
- **Button Lock**: Không cho phép chạy nhiều tác vụ song song.

---

## 3. Luồng hoạt động

```
[Người dùng chọn CSV]
        ↓
[validate_csv()] — kiểm tra header, dữ liệu, encoding
        ↓
[Wrapper function] — chạy trong daemon thread
    run_greedy_wrapper()      → gọi greedy_3dm(n, triples)
    run_backtracking_wrapper()→ gọi backtracking_3dm(n, triples, max_n, timeout)
    run_ilp_wrapper()         → gọi solve_3DM_from_csv(file_path)
    run_memetic_wrapper()     → gọi run_ga(file_path)
        ↓
[Nhận dict kết quả chuẩn] — không parse stdout
        ↓
[format_result()] → queue → main thread → ScrolledText
        ↓
[Vẽ Bar Chart so sánh thời gian bằng matplotlib]
```

---

## 4. Danh sách thuật toán sử dụng

> ⚠️ Các mô tả dưới đây chỉ mang tính tham khảo. **Không có logic thuật toán nào trong `main_app.py`.**

| # | Thuật toán | File nguồn | Hàm được gọi | Return type | Đặc điểm |
|---|---|---|---|---|---|
| 1 | **ILP** | `ILP_3dm.py` | `solve_3DM_from_csv(filename)` | dict | Tối ưu toàn cục, dùng OR-Tools SCIP |
| 2 | **Backtracking** | `backtracking_3dm.py` | `backtracking_3dm(n, triples, max_n, timeout)` | dict | Vét cạn, có timeout + max_n guard |
| 3 | **Memetic Algorithm** | `memetic_algorithm_3dm.py` | `run_ga(file_path)` | dict | Heuristic, phù hợp dữ liệu lớn |
| 4 | **Greedy** | `greedy.py` | `greedy_3dm(n, triples)` | list | Nhanh, không đảm bảo tối ưu |

---

## 5. Giao diện (GUI Tkinter)

| Thành phần | Loại | Chức năng |
|---|---|---|
| **Chọn File CSV** | Button | Mở hộp thoại `filedialog`, lưu đường dẫn file |
| **Label đường dẫn** | Label | Hiển thị tên file đang được chọn |
| **Dropdown thuật toán** | Combobox | Chọn 1 trong 4 thuật toán hoặc "Tất cả" |
| **Chạy Thuật Toán** | Button | Gọi wrapper, bị disable khi đang chạy |
| **Textbox kết quả** | ScrolledText | Hiển thị kết quả matching, fitness, thời gian |
| **Vẽ Biểu Đồ** | Button | Mở cửa sổ bar chart so sánh thời gian |
| **Xoá Kết Quả** | Button | Xoá textbox và dữ liệu timing |
| **Status bar** | Label | Thông báo trạng thái hiện tại |

---

## 6. Đo thời gian & Biểu đồ

### Cách đo
- Sử dụng `time.perf_counter()` trước và sau khi gọi hàm thuật toán.
- Kết quả lưu trong `timing_data = {tên_thuật_toán: elapsed}`.

### Biểu đồ (matplotlib)
- **Loại**: Bar chart trong cửa sổ Tkinter Toplevel.
- **Trục X**: Tên 4 thuật toán.
- **Trục Y**: Thời gian thực thi (giây).
- **Ý nghĩa**: So sánh trực quan hiệu năng tốc độ giữa các phương pháp.

---

## 7. Ràng buộc quan trọng

- **KHÔNG** chỉnh sửa bất kỳ file thuật toán gốc nào từ main_app.
- **CHỈ** import và gọi hàm đã được định nghĩa sẵn.
- Mọi thay đổi về logic giải toán phải thực hiện trong file thuật toán tương ứng.

---

## 8. Hướng dẫn chạy

### Yêu cầu

```bash
pip install matplotlib ortools
```

### Chạy ứng dụng

```bash
cd Source_doan
python main_app.py
```

### Chạy standalone từng thuật toán

```bash
python greedy.py --file ../final_3dm_medium.csv
python backtracking_3dm.py --file ../final_3dm_tiny.csv --max-n 15 --timeout 30
python ILP_3dm.py --file ../final_3dm_small.csv
python memetic_algorithm_3dm.py --file ../final_3dm_small.csv
```

### Quy trình sử dụng

1. Nhấn **📁 Chọn File CSV** → chọn file dữ liệu (ví dụ: `final_3dm_small.csv`).
2. Chọn thuật toán từ dropdown (hoặc chọn "Tất cả" để chạy so sánh).
3. Nhấn **▶ Chạy Thuật Toán** (button tự disable khi đang chạy).
4. Xem kết quả matching + fitness + thời gian trong Textbox.
5. Nhấn **📊 Vẽ Biểu Đồ So Sánh** để xem bar chart.

---

*Tài liệu kỹ thuật này mô tả vai trò của `main_app.py` như một **System Integrator**, không phải thuật toán.*
