import csv
import argparse
import os


def greedy_3dm(n, triples):
    """
    Thuật toán Tham lam giải bài toán Ghép cặp 3 chiều (3DM)
    Với X, Y, Z là 3 tập rời nhau hoàn toàn.
    """
    matching = []
    # Đánh dấu các phần tử đã sử dụng cho từng tập rời nhau
    used_x = set()
    used_y = set()
    used_z = set()

    print(f"\n--- Thực hiện Ghép cặp trên 3 tập rời nhau (n={n}) ---")

    for x, y, z in triples:
        # Kiểm tra độc lập trên từng tập hợp tương ứng
        if x not in used_x and y not in used_y and z not in used_z:
            matching.append((x, y, z))
            used_x.add(x)
            used_y.add(y)
            used_z.add(z)
            
    return matching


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


def main():
    parser = argparse.ArgumentParser(description="Greedy 3DM Solver")
    parser.add_argument('--file', type=str, default=None,
                        help='Đường dẫn file CSV chứa dữ liệu 3DM')
    args = parser.parse_args()

    if args.file:
        file_path = args.file
    else:
        # Fallback: file mẫu trong thư mục cha của Source_doan
        base_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(base_dir)
        file_path = os.path.join(parent_dir, 'final_3dm_medium.csv')

    # Validate CSV
    valid, msg = validate_csv(file_path)
    if not valid:
        print(f" [!] Lỗi: {msg}")
        return

    triples = []
    
    # Để đảm bảo rời nhau, ta dùng 3 set riêng biệt để đếm n
    set_X = set()
    set_Y = set()
    set_Z = set()
    
    try:
        with open(file_path, mode='r', encoding='utf-8-sig') as file:
            # Xử lý phân tách bằng dấu phẩy
            reader = csv.DictReader(file, delimiter=',')
            
            for row in reader:
                # Gắn nhãn prefix để đảm bảo các phần tử thuộc 3 tập rời nhau hoàn toàn
                # Kể cả nếu trong CSV cột x và y đều có giá trị "1", 
                # chúng sẽ được hiểu là "X_1" và "Y_1" (khác nhau)
                val_x = f"X_{row['x'].strip()}"
                val_y = f"Y_{row['y'].strip()}"
                val_z = f"Z_{row['z'].strip()}"
                
                triples.append((val_x, val_y, val_z))
                set_X.add(val_x)
                set_Y.add(val_y)
                set_Z.add(val_z)
        
        # Trong 3DM chuẩn, n = |X| = |Y| = |Z|
        n = len(set_X)

        if n == 0:
            print(" [!] Lỗi: Dữ liệu CSV không chứa phần tử hợp lệ (n=0).")
            return
        
        print("="*55)
        print(f" ĐÃ XÁC LẬP 3 TẬP RỜI NHAU TỪ DATASET")
        print(f" - Kích thước tập X: {len(set_X)}")
        print(f" - Kích thước tập Y: {len(set_Y)}")
        print(f" - Kích thước tập Z: {len(set_Z)}")
        print(f" - Tổng số bộ ba (triples) khả thi: {len(triples)}")
        print("="*100)

        # Chạy thuật toán
        result = greedy_3dm(n, triples)

        # In kết quả
        print("\nDANH SÁCH GHÉP CẶP CHI TIẾT:")
        print("-" * 100)
        for idx, (x, y, z) in enumerate(result):
            # Khi in ra, ta bỏ prefix để nhìn cho đẹp (nếu cần)
            clean_x = x.replace("X_", "")
            clean_y = y.replace("Y_", "")
            clean_z = z.replace("Z_", "")
            print(f"  {idx+1:02d}. [Tập X]: {clean_x:6} | [Tập Y]: {clean_y:6} | [Tập Z]: {clean_z:6}")
        
        print("-" * 100)
        print(f" KẾT QUẢ: {len(result)}/{n} bộ hoàn chỉnh.")
        print("="*100)

    except FileNotFoundError:
        print(f" [!] Lỗi: Không tìm thấy file '{file_path}'")
    except KeyError as e:
        print(f" [!] Lỗi: CSV thiếu cột {e}. Kiểm tra header phải có: x, y, z")
    except Exception as e:
        print(f" [!] Lỗi: {e}")

if __name__ == "__main__":
    main()