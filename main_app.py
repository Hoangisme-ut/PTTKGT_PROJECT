import sys
import os
import csv
import time
import io
import contextlib
import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk, messagebox
import threading
import queue
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ==============================================================================
# IMPORT TRỰC TIẾP TỪ 4 FILE THUẬT TOÁN CÓ SẴN
# ==============================================================================
SOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
if SOURCE_DIR not in sys.path:
    sys.path.insert(0, SOURCE_DIR)

# Greedy
_GREEDY_OK = True
_GREEDY_ERR = None
try:
    from greedy import greedy_3dm
except ImportError as e:
    _GREEDY_OK = False
    _GREEDY_ERR = str(e)

# Backtracking
_BT_OK = True
_BT_ERR = None
try:
    from backtracking_3dm import backtracking_3dm
except ImportError as e:
    _BT_OK = False
    _BT_ERR = str(e)

# ILP
_ILP_OK = True
_ILP_ERR = None
try:
    from ILP_3dm import solve_3DM_from_csv
except ImportError as e:
    _ILP_OK = False
    _ILP_ERR = str(e)

# Memetic Algorithm
_MA_OK = True
_MA_ERR = None
try:
    from memetic_algorithm import run_ga, load_data_from_csv
except ImportError as e:
    _MA_OK = False
    _MA_ERR = str(e)


# ==============================================================================
# MODULE TIỆN ÍCH: ĐỌC & VALIDATE CSV
# ==============================================================================
def validate_csv(file_path):
    """Kiểm tra file CSV hợp lệ cho bài toán 3DM."""
    if not os.path.isfile(file_path):
        return False, f"File không tồn tại: {file_path}"
    try:
        with open(file_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f, delimiter=',')
            headers = reader.fieldnames
            if not headers:
                return False, "File CSV rỗng hoặc không có header."
            clean_headers = {h.strip() for h in headers}
            if not {'x', 'y', 'z'}.issubset(clean_headers):
                return False, f"Thiếu cột bắt buộc. Cần: x, y, z. Có: {clean_headers}"
            first_row = next(reader, None)
            if first_row is None:
                return False, "File CSV không có dòng dữ liệu nào."
        return True, "OK"
    except Exception as e:
        return False, f"Lỗi đọc CSV: {e}"


def load_csv_for_triple_algorithms(file_path):
    """
    Đọc file CSV, trả về (n, triples, set_X, set_Y, set_Z).
    Dùng chung cho các thuật toán nhận (n, triples).
    KHÔNG chứa logic thuật toán.
    """
    triples = []
    set_X, set_Y, set_Z = set(), set(), set()
    with open(file_path, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            val_x = f"X_{row['x'].strip()}"
            val_y = f"Y_{row['y'].strip()}"
            val_z = f"Z_{row['z'].strip()}"
            triples.append((val_x, val_y, val_z))
            set_X.add(val_x)
            set_Y.add(val_y)
            set_Z.add(val_z)
    n = len(set_X)
    return n, triples, set_X, set_Y, set_Z


# ==============================================================================
# WRAPPER LAYER — CHỈ GỌI HÀM CÓ SẴN, KHÔNG VIẾT LOGIC MỚI
# ==============================================================================

def run_greedy_wrapper(file_path):
    """Wrapper: nạp dữ liệu rồi gọi greedy_3dm() từ greedy.py"""
    if not _GREEDY_OK:
        return {"algorithm": "Greedy", "status": "error", "matching": None,
                "fitness": 0, "n": 0, "runtime": 0,
                "message": f"Import lỗi: {_GREEDY_ERR}"}

    n, triples, _, _, _ = load_csv_for_triple_algorithms(file_path)
    if n == 0:
        return {"algorithm": "Greedy", "status": "error", "matching": None,
                "fitness": 0, "n": 0, "runtime": 0,
                "message": "Dữ liệu rỗng (n=0)."}

    buf = io.StringIO()
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        result = greedy_3dm(n, triples)                  # ← GỌI HÀM CÓ SẴN
    elapsed = time.perf_counter() - t0

    fitness = len(result) if result else 0
    return {
        "algorithm": "Greedy",
        "status": "success",
        "matching": result if result else [],
        "fitness": fitness,
        "n": n,
        "runtime": elapsed,
        "message": f"{fitness}/{n} bộ hoàn chỉnh."
    }


def run_backtracking_wrapper(file_path):
    """Wrapper: nạp dữ liệu rồi gọi backtracking_3dm() từ backtracking_3dm.py"""
    if not _BT_OK:
        return {"algorithm": "Backtracking", "status": "error", "matching": None,
                "fitness": 0, "n": 0, "runtime": 0,
                "message": f"Import lỗi: {_BT_ERR}"}

    n, triples, _, _, _ = load_csv_for_triple_algorithms(file_path)
    if n == 0:
        return {"algorithm": "Backtracking", "status": "error", "matching": None,
                "fitness": 0, "n": 0, "runtime": 0,
                "message": "Dữ liệu rỗng (n=0)."}

    buf = io.StringIO()
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        result = backtracking_3dm(n, triples)            # ← GỌI HÀM CÓ SẴN (trả dict)
    elapsed = time.perf_counter() - t0

    # backtracking_3dm giờ trả dict
    result["algorithm"] = "Backtracking"
    result["runtime"] = elapsed
    return result


def run_ilp_wrapper(file_path):
    """Wrapper: gọi solve_3DM_from_csv() từ ILP_3dm.py — dùng return dict"""
    if not _ILP_OK:
        return {"algorithm": "ILP", "status": "error", "matching": None,
                "fitness": 0, "n": 0, "runtime": 0,
                "message": f"Import lỗi: {_ILP_ERR}"}

    buf = io.StringIO()
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        result = solve_3DM_from_csv(file_path)           # ← GỌI HÀM CÓ SẴN (trả dict)
    elapsed = time.perf_counter() - t0

    if result is None:
        result = {"algorithm": "ILP", "status": "error", "matching": None,
                  "fitness": 0, "n": 0, "message": "Không có kết quả."}

    result["runtime"] = elapsed
    return result


def run_memetic_wrapper(file_path):
    """Wrapper: gọi run_ga() từ memetic_algorithm.py — dùng return dict"""
    if not _MA_OK:
        return {"algorithm": "Memetic", "status": "error", "matching": None,
                "fitness": 0, "n": 0, "runtime": 0,
                "message": f"Import lỗi: {_MA_ERR}"}

    buf = io.StringIO()
    t0 = time.perf_counter()
    try:
        with contextlib.redirect_stdout(buf):
            result = run_ga(file_path)                   # ← GỌI HÀM CÓ SẴN (trả dict)
    except Exception as e:
        import traceback
        # In log Memetic + traceback ra console gốc (bypass redirect)
        print(f"[MEMETIC CRASH LOG]\n{buf.getvalue()}", file=sys.__stdout__)
        print(f"[MEMETIC TRACEBACK]\n{traceback.format_exc()}", file=sys.__stdout__)
        raise  # Re-raise để _exec_single bắt và hiện lên GUI
    elapsed = time.perf_counter() - t0

    if result is None:
        result = {"algorithm": "Memetic", "status": "error", "matching": None,
                  "fitness": 0, "n": 0, "message": "Không có kết quả."}

    result["runtime"] = elapsed
    return result


# ==============================================================================
# ĐỊNH DẠNG KẾT QUẢ THỐNG NHẤT
# ==============================================================================
def format_result(result_dict):
    """Format dict kết quả thành chuỗi hiển thị cho GUI."""
    name = result_dict.get("algorithm", "N/A")
    status = result_dict.get("status", "N/A")
    fitness = result_dict.get("fitness", 0)
    n = result_dict.get("n", 0)
    runtime = result_dict.get("runtime", 0)
    message = result_dict.get("message", "")
    matching = result_dict.get("matching", None)

    lines = [
        f"{'='*60}",
        f"  THUẬT TOÁN: {name}",
        f"{'='*60}",
        f"  Trạng thái: {status}",
        f"  Fitness   : {fitness}/{n}",
        f"  Thời gian : {runtime:.4f} giây",
        f"  Ghi chú   : {message}",
        f"{'─'*60}",
    ]

    if matching:
        lines.append("  Danh sách ghép cặp:")
        for i, triple in enumerate(matching):
            if isinstance(triple, tuple) and len(triple) == 3:
                cx = str(triple[0]).replace("X_", "")
                cy = str(triple[1]).replace("Y_", "")
                cz = str(triple[2]).replace("Z_", "")
                lines.append(f"  {i+1:02d}. [X]:{cx:6} | [Y]:{cy:6} | [Z]:{cz:6}")
            else:
                lines.append(f"  {i+1:02d}. {triple}")
    elif status in ("skipped", "timeout", "error"):
        lines.append(f"  ⚠ {message}")
    else:
        lines.append("  (Không tìm được matching)")

    lines.append(f"{'='*60}\n")
    return "\n".join(lines)


# ==============================================================================
# GUI — TKINTER
# ==============================================================================

class App3DM(tk.Tk):
    ALGO_ALL   = "Tất cả (so sánh)"
    ALGO_ILP   = "ILP"
    ALGO_BT    = "Backtracking"
    ALGO_MA    = "Memetic Algorithm"
    ALGO_GREEDY = "Greedy"

    COLORS = {
        "bg":        "#1E1E2E",
        "surface":   "#2A2A3E",
        "accent":    "#7C3AED",
        "accent2":   "#06B6D4",
        "success":   "#10B981",
        "warning":   "#F59E0B",
        "danger":    "#EF4444",
        "text":      "#E2E8F0",
        "subtext":   "#94A3B8",
        "border":    "#3B3B52",
    }

    def __init__(self):
        super().__init__()
        self.title("3DM Algorithm Comparator")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(bg=self.COLORS["bg"])

        self.csv_path = tk.StringVar(value="(Chưa chọn file)")
        self.algo_var = tk.StringVar(value=self.ALGO_ALL)
        self.timing_data = {}   # {algo_name: elapsed}

        # BUG-02 fix: cờ kiểm soát chạy
        self.is_running = False
        # BUG-08 fix: queue để đồng bộ UI update từ thread
        self.ui_queue = queue.Queue()

        self._build_ui()
        self._poll_ui_queue()

    # ─────────────────────────── BUG-08: Thread-safe UI ──────────────────────

    def _poll_ui_queue(self):
        """Lấy task từ queue và thực thi trên main thread (100ms interval)."""
        while not self.ui_queue.empty():
            try:
                task = self.ui_queue.get_nowait()
                task()
            except queue.Empty:
                break
        self.after(100, self._poll_ui_queue)

    def _safe_append_output(self, text):
        """Thread-safe: đẩy append task vào queue."""
        self.ui_queue.put(lambda t=text: self._append_output_direct(t))

    def _safe_set_status(self, text):
        """Thread-safe: đẩy status update vào queue."""
        self.ui_queue.put(lambda t=text: self.status_var.set(t))

    def _safe_set_running(self, running):
        """Thread-safe: đẩy running state update vào queue."""
        self.ui_queue.put(lambda r=running: self._set_running_state(r))

    # ─────────────────────────── UI Builder ───────────────────────────────────

    def _build_ui(self):
        # ── Header ──────────────────────────────────────────────────────────
        header = tk.Frame(self, bg=self.COLORS["accent"], pady=12)
        header.pack(fill="x")
        tk.Label(
            header,
            text="  🔷 3DM Algorithm Comparator",
            font=("Segoe UI", 18, "bold"),
            bg=self.COLORS["accent"],
            fg="white"
        ).pack(side="left", padx=20)

        # ── Main body ───────────────────────────────────────────────────────
        body = tk.Frame(self, bg=self.COLORS["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=15)

        # LEFT panel
        left = tk.Frame(body, bg=self.COLORS["surface"], bd=0, relief="flat",
                        width=280)
        left.pack(side="left", fill="y", padx=(0, 15))
        left.pack_propagate(False)
        self._build_left_panel(left)

        # RIGHT panel
        right = tk.Frame(body, bg=self.COLORS["bg"])
        right.pack(side="left", fill="both", expand=True)
        self._build_right_panel(right)

        # ── Status bar ──────────────────────────────────────────────────────
        self.status_var = tk.StringVar(value="Sẵn sàng.")
        tk.Label(
            self,
            textvariable=self.status_var,
            bg=self.COLORS["surface"],
            fg=self.COLORS["subtext"],
            font=("Segoe UI", 9),
            anchor="w", padx=10
        ).pack(fill="x", side="bottom")

    def _build_left_panel(self, parent):
        pad = {"padx": 16, "pady": 8}

        tk.Label(parent, text="⚙ Cấu hình",
                 font=("Segoe UI", 13, "bold"),
                 bg=self.COLORS["surface"],
                 fg=self.COLORS["text"]).pack(anchor="w", **pad)

        # File chooser
        tk.Label(parent, text="📂 File CSV:",
                 font=("Segoe UI", 10),
                 bg=self.COLORS["surface"],
                 fg=self.COLORS["subtext"]).pack(anchor="w", padx=16)

        tk.Label(parent, textvariable=self.csv_path,
                 font=("Segoe UI", 8),
                 bg=self.COLORS["surface"],
                 fg=self.COLORS["accent2"],
                 wraplength=240, justify="left").pack(anchor="w", padx=16)

        self._btn(parent, "📁 Chọn File CSV", self._choose_file,
                  self.COLORS["accent"]).pack(fill="x", padx=16, pady=(4, 14))

        # Divider
        tk.Frame(parent, bg=self.COLORS["border"], height=1).pack(fill="x",
                                                                    padx=16)

        # Algo selector
        tk.Label(parent, text="🧠 Thuật toán:",
                 font=("Segoe UI", 10),
                 bg=self.COLORS["surface"],
                 fg=self.COLORS["subtext"]).pack(anchor="w", padx=16, pady=(12, 4))

        algo_options = [self.ALGO_ALL, self.ALGO_ILP, self.ALGO_BT,
                        self.ALGO_MA, self.ALGO_GREEDY]
        combo = ttk.Combobox(parent, textvariable=self.algo_var,
                             values=algo_options, state="readonly",
                             font=("Segoe UI", 10))
        combo.pack(fill="x", padx=16)

        # Run button — lưu reference để disable/enable (BUG-02)
        self.run_btn = self._btn(parent, "▶  Chạy Thuật Toán",
                                 self._run_algorithm, self.COLORS["success"])
        self.run_btn.pack(fill="x", padx=16, pady=14)

        # Chart button
        self._btn(parent, "📊 Vẽ Biểu Đồ So Sánh", self._draw_chart,
                  self.COLORS["accent2"]).pack(fill="x", padx=16)

        # Clear
        self._btn(parent, "🗑 Xoá Kết Quả", self._clear_output,
                  self.COLORS["border"]).pack(fill="x", padx=16, pady=8)

    def _build_right_panel(self, parent):
        tk.Label(parent, text="📋 Kết Quả",
                 font=("Segoe UI", 13, "bold"),
                 bg=self.COLORS["bg"],
                 fg=self.COLORS["text"]).pack(anchor="w", pady=(0, 6))

        self.output_box = scrolledtext.ScrolledText(
            parent,
            font=("Consolas", 10),
            bg="#12121F",
            fg=self.COLORS["text"],
            insertbackground="white",
            relief="flat",
            bd=0,
            wrap="word",
            state="disabled"
        )
        self.output_box.pack(fill="both", expand=True)

    def _btn(self, parent, text, cmd, color):
        return tk.Button(
            parent,
            text=text,
            command=cmd,
            bg=color,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            activebackground=self.COLORS["accent"],
            activeforeground="white",
            pady=7
        )

    # ───────────────────────────  Running state ────────────────────────

    def _set_running_state(self, running):
        """Enable/disable run button dựa trên trạng thái."""
        self.is_running = running
        if running:
            self.run_btn.config(state="disabled", text="⏳ Đang chạy...",
                                bg=self.COLORS["border"])
        else:
            self.run_btn.config(state="normal", text="▶  Chạy Thuật Toán",
                                bg=self.COLORS["success"])

    # ─────────────────────────── Actions ──────────────────────────────────────

    def _choose_file(self):
        path = filedialog.askopenfilename(
            title="Chọn file CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if path:
            self.csv_path.set(path)
            self.status_var.set(f"Đã chọn: {os.path.basename(path)}")

    def _run_algorithm(self):
        # BUG-02: Chặn nếu đang chạy
        if self.is_running:
            return

        path = self.csv_path.get()
        if not os.path.isfile(path):
            messagebox.showerror("Lỗi", "Vui lòng chọn file CSV hợp lệ.")
            return

        # BUG-07: Validate CSV trước khi chạy
        valid, msg = validate_csv(path)
        if not valid:
            messagebox.showerror("Lỗi CSV", msg)
            return

        algo = self.algo_var.get()
        self._set_running_state(True)
        self.status_var.set(f"Đang chạy: {algo} ...")
        self._append_output_direct(f"\n⏳ Đang thực thi: {algo}\n")

        # Chạy trong thread riêng tránh đóng băng GUI
        threading.Thread(target=self._execute, args=(path, algo),
                         daemon=True).start()

    def _execute(self, path, algo):
        self.timing_data.clear()
        try:
            if algo == self.ALGO_ALL:
                self._exec_single(self.ALGO_GREEDY, run_greedy_wrapper, path)
                self._exec_single(self.ALGO_BT, run_backtracking_wrapper, path)
                self._exec_single(self.ALGO_ILP, run_ilp_wrapper, path)
                self._exec_single(self.ALGO_MA, run_memetic_wrapper, path)
            elif algo == self.ALGO_GREEDY:
                self._exec_single(self.ALGO_GREEDY, run_greedy_wrapper, path)
            elif algo == self.ALGO_BT:
                self._exec_single(self.ALGO_BT, run_backtracking_wrapper, path)
            elif algo == self.ALGO_ILP:
                self._exec_single(self.ALGO_ILP, run_ilp_wrapper, path)
            elif algo == self.ALGO_MA:
                self._exec_single(self.ALGO_MA, run_memetic_wrapper, path)
        except Exception as exc:
            self._safe_append_output(f"\n❌ Lỗi: {exc}\n")

        # BUG-02: Mở lại button
        self._safe_set_status("✅ Hoàn thành.")
        self._safe_set_running(False)

    def _exec_single(self, name, wrapper_fn, path):
        """Chạy 1 thuật toán qua wrapper, dùng return dict thay vì parse string."""
        try:
            result_dict = wrapper_fn(path)
            self.timing_data[name] = result_dict.get("runtime", 0)
            text = format_result(result_dict)
            self._safe_append_output(text)      # BUG-08: thread-safe
        except Exception as exc:
            import traceback
            tb = traceback.format_exc()
            self._safe_append_output(f"\n❌ [{name}] Lỗi: {exc}\n\n📋 Traceback:\n{tb}\n")

    def _draw_chart(self):
        if not self.timing_data:
            messagebox.showinfo("Chú ý",
                                "Chưa có dữ liệu. Hãy chạy thuật toán trước.")
            return

        # Thứ tự hiển thị cố định
        algo_order = [self.ALGO_GREEDY, self.ALGO_BT, self.ALGO_ILP, self.ALGO_MA]
        labels = [a for a in algo_order if a in self.timing_data]
        if not labels:
            labels = list(self.timing_data.keys())

        timings = [self.timing_data[k] for k in labels]

        # Màu: tím, đỏ, cyan, xanh lá
        color_map = {
            self.ALGO_GREEDY: "#7C3AED",
            self.ALGO_BT:     "#EF4444",
            self.ALGO_ILP:    "#06B6D4",
            self.ALGO_MA:     "#10B981",
        }
        colors = [color_map.get(l, "#888888") for l in labels]

        # Cửa sổ biểu đồ
        win = tk.Toplevel(self)
        win.title("📊 So Sánh Thời Gian Chạy")
        win.geometry("700x450")
        win.configure(bg=self.COLORS["bg"])

        fig, ax = plt.subplots(figsize=(7, 4))
        fig.patch.set_facecolor("#1E1E2E")
        ax.set_facecolor("#12121F")

        bars = ax.bar(labels, timings,
                      color=colors, width=0.5, edgecolor="none")

        max_time = max(timings) if timings else 1
        for bar, val in zip(bars, timings):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + max_time * 0.01,
                    f"{val:.4f}s",
                    ha="center", va="bottom",
                    color="white", fontsize=10, fontweight="bold")

        ax.set_title("So Sánh Thời Gian Chạy (giây)",
                     color="white", fontsize=13, fontweight="bold", pad=15)
        ax.set_xlabel("Thuật toán", color="#94A3B8", fontsize=10)
        ax.set_ylabel("Thời gian (s)", color="#94A3B8", fontsize=10)
        ax.tick_params(colors="white")
        ax.spines["bottom"].set_color("#3B3B52")
        ax.spines["left"].set_color("#3B3B52")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    def _clear_output(self):
        self.output_box.configure(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.configure(state="disabled")
        self.timing_data.clear()
        self.status_var.set("Đã xoá kết quả.")

    def _append_output_direct(self, text):
        """Chỉ gọi từ main thread."""
        self.output_box.configure(state="normal")
        self.output_box.insert("end", text)
        self.output_box.see("end")
        self.output_box.configure(state="disabled")


# ==============================================================================
# ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    app = App3DM()
    app.mainloop()
