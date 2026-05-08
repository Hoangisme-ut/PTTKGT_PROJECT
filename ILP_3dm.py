import csv
import argparse
import os

_ORTOOLS_AVAILABLE = True
_ORTOOLS_ERROR = None
try:
    from ortools.linear_solver import pywraplp
except ImportError as e:
    _ORTOOLS_AVAILABLE = False
    _ORTOOLS_ERROR = str(e)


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


def solve_3DM_from_csv(filename):
    """
    Giải bài toán 3DM bằng ILP (OR-Tools SCIP).

    Returns:
        dict: {
            "algorithm": "ILP",
            "status": "success" | "failed" | "error",
            "matching": list | None,
            "fitness": int,
            "n": int,
            "message": str
        }
    """
   
    if not _ORTOOLS_AVAILABLE:
        msg = f"Thư viện ortools chưa được cài đặt: {_ORTOOLS_ERROR}"
        print(f"[LỖI] {msg}")
        return {
            "algorithm": "ILP",
            "status": "error",
            "matching": None,
            "fitness": 0,
            "n": 0,
            "message": msg
        }
    valid, msg = validate_csv(filename)
    if not valid:
        print(f"[LỖI] {msg}")
        return {
            "algorithm": "ILP",
            "status": "error",
            "matching": None,
            "fitness": 0,
            "n": 0,
            "message": msg
        }

    triples = []
    set_X, set_Y, set_Z = set(), set(), set()

    with open(filename, mode='r', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file, delimiter=',')

        for row in reader:
            val_x = f"X_{row['x'].strip()}"
            val_y = f"Y_{row['y'].strip()}"
            val_z = f"Z_{row['z'].strip()}"

            triples.append((val_x, val_y, val_z))

            set_X.add(val_x)
            set_Y.add(val_y)
            set_Z.add(val_z)

    #  n 
    n = min(len(set_X), len(set_Y), len(set_Z))

    if n == 0:
        msg = "Dữ liệu CSV không chứa phần tử hợp lệ (n=0)."
        print(f"[LỖI] {msg}")
        return {
            "algorithm": "ILP",
            "status": "error",
            "matching": None,
            "fitness": 0,
            "n": 0,
            "message": msg
        }

    print("="*60)
    print(f"|X| = {len(set_X)}, |Y| = {len(set_Y)}, |Z| = {len(set_Z)}")
    print(f"Triples = {len(triples)}")
    print(f"n = {n}")
    print("="*60)

    # ILP solver
    solver = pywraplp.Solver.CreateSolver("SCIP")
    if not solver:
        msg = "Không tạo được solver SCIP."
        print(msg)
        return {
            "algorithm": "ILP",
            "status": "error",
            "matching": None,
            "fitness": 0,
            "n": n,
            "message": msg
        }

    # Biến
    p_vars = {}
    for k, triple in enumerate(triples):
        p_vars[triple] = solver.BoolVar(f'p_{k}')

    # Ràng buộc (dùng set luôn cho gọn)
    for x in set_X:
        solver.Add(sum(v for t, v in p_vars.items() if t[0] == x) <= 1)

    for y in set_Y:
        solver.Add(sum(v for t, v in p_vars.items() if t[1] == y) <= 1)

    for z in set_Z:
        solver.Add(sum(v for t, v in p_vars.items() if t[2] == z) <= 1)

    # Mục tiêu
    solver.Maximize(solver.Sum(p_vars.values()))

    # Giải
    status = solver.Solve()

    # BUG-06 fix: Xây dựng kết quả có cấu trúc thay vì chỉ print
    selected = [t for t, var in p_vars.items() if var.solution_value() > 0.5]
    fitness = len(selected)

    if status == pywraplp.Solver.OPTIMAL:
        print("\nDANH SÁCH GHÉP CẶP CHI TIẾT:")
        print(f"\nMax matching size: {fitness}")
        print("Selected triples:")

        for t in selected:
            print(f"{t}")

        print("-" * 100)
        print(f" KẾT QUẢ: {fitness}/{n} bộ hoàn chỉnh.")

        return {
            "algorithm": "ILP",
            "status": "success",
            "matching": selected,
            "fitness": fitness,
            "n": n,
            "message": f"Tìm thấy {fitness}/{n} bộ hoàn chỉnh."
        }
    else:
        msg = "Không tìm được nghiệm tối ưu."
        print(msg)
        print("-" * 100)
        print(f" KẾT QUẢ: 0/{n} bộ hoàn chỉnh.")

        return {
            "algorithm": "ILP",
            "status": "failed",
            "matching": None,
            "fitness": 0,
            "n": n,
            "message": msg
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ILP 3DM Solver (OR-Tools SCIP)")
    parser.add_argument('--file', type=str, default=None,
                        help='Đường dẫn file CSV chứa dữ liệu 3DM')
    args = parser.parse_args()

    if args.file:
        file_path = args.file
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(base_dir)
        file_path = os.path.join(parent_dir, 'final_3dm_small.csv')

    result = solve_3DM_from_csv(file_path)
    print(f"\n[STATUS] {result['status']}: {result['message']}")