import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import re

# =========================
# CẤU HÌNH
# =========================
plt.rcParams.update({
    "font.family": "serif",     
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 14,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "figure.dpi": 150
})

# =========================
# 1. NHẬP DATA Ở ĐÂY
# =========================
data = [
    ["Dataset 1", 5, "0.04ms", "0.07ms", "0.01ms", "0.03ms"],
    ["Dataset 2", 5, "5.07ms", "0.15ms", "0.01ms", "0.08ms"],
    ["Dataset 3", 5, "3141.40ms", "1.46ms", "0.01ms", "0.20ms"],
    ["Dataset 4", 5, "Skipped", "13.79ms", "0.01ms", "0.50ms"],
    ["Dataset 5", 5, "Skipped", "7544.16ms", "0.02ms", "1.20ms"],
]

columns = ["Dataset", "n", "Backtracking", "Mô hình ILP", "Tham lam", "Di truyền"]
df = pd.DataFrame(data, columns=columns)

# =========================
# 2. XỬ LÝ DỮ LIỆU THỜI GIAN
# =========================
def parse_time(value):
    if pd.isna(value):
        return np.nan
    value = str(value).strip()
    if value == "" or value.lower() == "skipped":
        return np.nan
    match = re.search(r"[\d.]+", value)
    if match:
        return float(match.group())
    return np.nan

algorithm_cols = ["Backtracking", "Mô hình ILP", "Tham lam", "Di truyền"]
for col in algorithm_cols:
    df[col] = df[col].apply(parse_time)

# =========================
# 3. TẠO TRỤC X
# =========================
# Tạo nhãn trục X đẹp hơn
df["x_label"] = df["Dataset"] + "\n(n=" + df["n"].astype(str) + ")"
x = np.arange(len(df))

# =========================
# 4. CẤU HÌNH HIỂN THỊ CHUYÊN NGHIỆP
# =========================
# Bảng màu Tableau 10 - rất chuẩn cho báo cáo
colors = ["#E15759", "#4E79A7", "#59A14F", "#F28E2B"] 
markers = ["o", "s", "^", "D"]
labels = {
    "Backtracking": "Backtracking (Quay lui)",
    "Mô hình ILP": "ILP (Quy hoạch tuyến tính nguyên)",
    "Tham lam": "Greedy (Tham lam)",
    "Di truyền": "Genetic Algorithm (Di truyền)"
}

# =========================
# 5. VẼ BIỂU ĐỒ
# =========================
fig, ax = plt.subplots(figsize=(10, 6.5))

for i, col in enumerate(algorithm_cols):
    if df[col].dropna().empty:
        continue
    
    # Vẽ đường chính
    line = ax.plot(
        x, 
        df[col], 
        label=labels[col],
        color=colors[i],
        marker=markers[i],
        markersize=8,
        linewidth=2,
        markerfacecolor='white', # Marker rỗng nhìn sang hơn
        markeredgewidth=2,
        markeredgecolor=colors[i]
    )

# Thiết lập thang đo Logarit vì độ chênh lệch dữ liệu lớn
ax.set_yscale("log")

# Tinh chỉnh trục và nhãn
ax.set_xticks(x)
ax.set_xticklabels(df["x_label"])
ax.set_xlabel("Bộ dữ liệu thử nghiệm (Kích thước n)", fontweight='bold')
ax.set_ylabel("Thời gian thực thi (ms) - Thang Log10", fontweight='bold')
ax.set_title("SO SÁNH HIỆU NĂNG CÁC THUẬT TOÁN GIẢI BÀI TOÁN 3DM", 
             fontsize=14, fontweight='bold', pad=20)

# Chú thích (Legend) chuyên nghiệp
ax.legend(loc='upper left', frameon=True, shadow=False, fancybox=True, edgecolor='black')

# Thêm lưới cho cả trục chính và phụ (minor grid) của thang log
ax.grid(True, which="major", linestyle="-", linewidth=0.8, alpha=0.4)
ax.grid(True, which="minor", linestyle=":", linewidth=0.5, alpha=0.2)

# Loại bỏ khung phía trên và bên phải (Despining) cho thoáng
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# Thêm ghi chú về các giá trị "Skipped" (nếu có)
if df[algorithm_cols].isnull().values.any():
    ax.text(0.98, 0.02, "* Các điểm đứt quãng biểu thị thuật toán bị dừng do quá thời gian (Skipped)", 
            transform=ax.transAxes, ha='right', fontsize=9, style='italic', color='gray')

plt.tight_layout()

# =========================
# 6. LƯU FILE CHẤT LƯỢNG CAO
# =========================
plt.savefig("bieu_do_thoi_gian_chay_v2.png", dpi=300, bbox_inches="tight")
plt.show()
