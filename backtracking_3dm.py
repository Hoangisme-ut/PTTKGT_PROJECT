import csv
import argparse
import os
import time


def backtracking_3dm(n, triples, max_n=15, timeout_seconds=30):
    """
    Backtracking 3DM với cơ chế an toàn.

    Parameters:
        n: kích thước matching cần tìm
        triples: danh sách bộ ba
        max_n: giới hạn n tối đa (mặc định 15)
        timeout_seconds: thời gian tối đa cho phép (giây)

    Returns:
        dict: {
            "status": "success" | "failed" | "skipped" | "timeout",
            "matching": list | None,
            "fitness": int,
            "n": int,
            "message": str
        }
    """
    # Safety check: n quá lớn
    if n > max_n:
        msg = f"n={n} vượt quá giới hạn an toàn (max_n={max_n}). Bỏ qua Backtracking."
        print(f"\n[WARN] {msg}")
        return {
            "status": "skipped",
            "matching": None,
            "fitness": 0,
            "n": n,
            "message": msg
        }

    # Edge case: n = 0
    if n == 0:
        return {
            "status": "success",
            "matching": [],
            "fitness": 0,
            "n": 0,
            "message": "n=0, không cần ghép."
        }

    matching = []

    used_x = set()
    used_y = set()
    used_z = set()
    start_time = time.time()
    timed_out = False

    print(f"\n--- BACKTRACKING 3DM (n={n}, timeout={timeout_seconds}s) ---")

    def backtrack():
        nonlocal timed_out
        if len(matching) == n:
            return True

        # Kiểm tra timeout
        if time.time() - start_time > timeout_seconds:
            timed_out = True
            return False

        for x, y, z in triples:
            if x not in used_x and y not in used_y and z not in used_z:

                matching.append((x, y, z))
                used_x.add(x)
                used_y.add(y)
                used_z.add(z)

                if backtrack():
                    return True

                # quay lui
                matching.pop()
                used_x.remove(x)
                used_y.remove(y)
                used_z.remove(z)

        return False

    found = backtrack()

    if found:
        return {
            "status": "success",
            "matching": list(matching),
            "fitness": len(matching),
            "n": n,
            "message": f"Tìm thấy perfect matching ({len(matching)}/{n})"
        }
    elif timed_out:
        partial = list(matching) if matching else None
        return {
            "status": "timeout",
            "matching": partial,
            "fitness": len(partial) if partial else 0,
            "n": n,
            "message": f"Hết thời gian ({timeout_seconds}s). Tìm được {len(matching)}/{n} bộ."
        }
    else:
        return {
            "status": "failed",
            "matching": None,
            "fitness": 0,
            "n": n,
            "message": "Không tồn tại perfect matching."
        }


def validate_csv(file_path):
    """Kiểm tra file CSV hợp lệ cho bài toán 3DM."""
    if not os.path.isfile(file_path):
        return False, f"File không tồn tại: {file_path}"
    try:
        with open(file_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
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


def main():
    parser = argparse.ArgumentParser(description="Backtracking 3DM Solver")
    parser.add_argument('--file', type=str, default=None,
                        help='Đường dẫn file CSV chứa dữ liệu 3DM')
    parser.add_argument('--max-n', type=int, default=15,
                        help='Giới hạn n tối đa cho Backtracking (mặc định: 15)')
    parser.add_argument('--timeout', type=int, default=30,
                        help='Timeout tính bằng giây (mặc định: 30)')
    args = parser.parse_args()

    if args.file:
        file_path = args.file
    else:
        # Fallback: file mẫu trong thư mục cha
        base_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(base_dir)
        file_path = os.path.join(parent_dir, 'final_3dm_tiny.csv')

    # Validate CSV
    valid, msg = validate_csv(file_path)
    if not valid:
        print(f" Lỗi: {msg}")
        return

    triples = []
    set_X, set_Y, set_Z = set(), set(), set()

    try:
        with open(file_path, mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)

            for row in reader:
                x = f"X_{row['x'].strip()}"
                y = f"Y_{row['y'].strip()}"
                z = f"Z_{row['z'].strip()}"

                triples.append((x, y, z))
                set_X.add(x)
                set_Y.add(y)
                set_Z.add(z)

        n = len(set_X)

        if n == 0:
            print(" Lỗi: Dữ liệu CSV không chứa phần tử hợp lệ (n=0).")
            return

        print("="*60)
        print(" DATASET 3DM")
        print(f" |X| = {len(set_X)}, |Y| = {len(set_Y)}, |Z| = {len(set_Z)}")
        print(f" |T| = {len(triples)}")
        print("="*60)

        result = backtracking_3dm(n, triples, max_n=args.max_n,
                                  timeout_seconds=args.timeout)

        print("\nKẾT QUẢ:")
        print("-"*80)
        print(f" Trạng thái: {result['status']}")
        print(f" {result['message']}")

        if result['matching']:
            for i, (x, y, z) in enumerate(result['matching']):
                print(f"{i+1:02d}. {x} - {y} - {z}")
        print("-"*80)

    except FileNotFoundError:
        print(" Lỗi: Không tìm thấy file")
    except KeyError as e:
        print(f" Lỗi: CSV thiếu cột {e}. Kiểm tra header phải có: x, y, z")
    except Exception as e:
        print(" Lỗi:", e)


if __name__ == "__main__":
    main()