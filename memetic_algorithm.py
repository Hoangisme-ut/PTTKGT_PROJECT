import csv
import random
import copy
import time
import argparse
import os

# =============================================================================
# CẤU HÌNH THAM SỐ GIẢI THUẬT MEMETIC (ĐÃ TINH CHỈNH THỰC NGHIỆM)
# =============================================================================
PARAMS = {
    'N_POP': 300,         # Kích thước quần thể (tăng cường đa dạng)
    'G_MAX': 800,         # Số thế hệ tiến hóa tối đa
    'P_C': 0.85,          # Xác suất lai ghép (Crossover probability)
    'P_M_INIT': 0.15,     # Xác suất đột biến ban đầu
    'P_M_MAX': 0.50,      # Xác suất đột biến tối đa (adaptive)
    'N_ELITE': 6,         # Số cá thể tinh hoa giữ lại (Elitism)
    'K_STOP': 150,        # Dừng nếu không cải thiện sau K thế hệ
    'K_TOURNAMENT': 5,    # Kích thước nhóm đấu chọn lọc (Tournament size)
    'N_GREEDY_SEED': 50,  # Số cá thể khởi tạo bằng heuristic tham lam
    'LS_MAX_ITER': 30,    # Số vòng lặp tối đa cho targeted local search
}

# =============================================================================
# MODULE 1: TIỀN XỬ LÝ DỮ LIỆU
# =============================================================================
def load_data_from_csv(file_path):
    """Đọc dữ liệu CSV, xử lý BOM header và xây dựng tập T (Bảng băm)"""
    triples = set()
    set_X, set_Y, set_Z = set(), set(), set()
    
    try:
        # Dùng utf-8-sig để loại bỏ ký tự rác BOM từ Excel
        with open(file_path, mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)

            # BUG-07: Validate header
            headers = reader.fieldnames
            if not headers:
                print("[!] Lỗi: File CSV rỗng hoặc không có header.")
                return None
            clean_headers = {h.strip() for h in headers}
            if not {'x', 'y', 'z'}.issubset(clean_headers):
                print(f"[!] Lỗi: Thiếu cột bắt buộc. Cần: x, y, z. Có: {clean_headers}")
                return None

            for row in reader:
                # Gắn prefix để phân lập 3 tập hợp
                val_x = f"X_{row['x'].strip()}"
                val_y = f"Y_{row['y'].strip()}"
                val_z = f"Z_{row['z'].strip()}"
                
                triples.add((val_x, val_y, val_z))
                set_X.add(val_x)
                set_Y.add(val_y)
                set_Z.add(val_z)

        if len(set_X) == 0:
            print("[!] Lỗi: Dữ liệu CSV không chứa phần tử hợp lệ (n=0).")
            return None

        return sorted(list(set_X)), sorted(list(set_Y)), sorted(list(set_Z)), triples
    except FileNotFoundError:
        print(f"[!] Lỗi: Không tìm thấy file '{file_path}'")
        return None
    except KeyError as e:
        print(f"[!] Lỗi: CSV thiếu cột {e}. Kiểm tra header phải có: x, y, z")
        return None
    except Exception as e:
        print(f"[!] Lỗi khi đọc dữ liệu: {e}")
        return None


def build_y_index(T, list_Y):
    """Xây dựng chỉ mục tra cứu: cho mỗi Y, liệt kê các cặp (X, Z) hợp lệ"""
    y_index = {y: [] for y in list_Y}
    for x, y, z in T:
        if y in y_index:
            y_index[y].append((x, z))
    return y_index

# =============================================================================
# MODULE 2: CÁC TOÁN TỬ TIẾN HÓA LÕI
# =============================================================================
def calculate_fitness(px, pz, list_Y, T):
    """
    (B) CẢI TIẾN FITNESS: 
    Tính điểm Fitness với hình phạt (penalty) mạnh cho các bộ ba không hợp lệ.
    fitness = valid_count - alpha * invalid_count
    """
    n = len(list_Y)
    valid_count = sum(1 for i in range(n) if (px[i], list_Y[i], pz[i]) in T)
    invalid_count = n - valid_count
    alpha = 2  # Trọng số phạt (có thể tinh chỉnh, 2 đủ mạnh để ép về nghiệm hợp lệ)
    return valid_count - alpha * invalid_count

def init_population(list_X, list_Z, n_pop):
    """Khởi tạo quần thể hoán vị ngẫu nhiên"""
    population = []
    for _ in range(n_pop):
        px, pz = list_X.copy(), list_Z.copy()
        random.shuffle(px)
        random.shuffle(pz)
        population.append({'px': px, 'pz': pz, 'fitness': 0})
    return population


def greedy_seeding(list_X, list_Y, list_Z, T, y_index, count):
    """
    Khởi tạo cá thể thông minh bằng heuristic tham lam ngẫu nhiên.
    Với mỗi vị trí Y (theo thứ tự ngẫu nhiên), chọn cặp (X, Z) hợp lệ
    chưa sử dụng. Các vị trí còn lại được điền bằng phần tử thừa.
    """
    seeded = []
    n = len(list_Y)
    set_X_all = set(list_X)
    set_Z_all = set(list_Z)

    for _ in range(count):
        px = [None] * n
        pz = [None] * n
        used_x = set()
        used_z = set()

        # Duyệt các vị trí Y theo thứ tự ngẫu nhiên
        positions = list(range(n))
        random.shuffle(positions)

        for i in positions:
            y = list_Y[i]
            candidates = [(x, z) for x, z in y_index.get(y, [])
                          if x not in used_x and z not in used_z
                          and x in set_X_all and z in set_Z_all]
            if candidates:
                x, z = random.choice(candidates)
                px[i] = x
                pz[i] = z
                used_x.add(x)
                used_z.add(z)

        # Điền các vị trí còn lại bằng phần tử chưa dùng (shuffle ngẫu nhiên)
        remaining_x = [x for x in list_X if x not in used_x]
        remaining_z = [z for z in list_Z if z not in used_z]
        random.shuffle(remaining_x)
        random.shuffle(remaining_z)

        rx_idx, rz_idx = 0, 0
        for i in range(n):
            if px[i] is None:
                px[i] = remaining_x[rx_idx]
                rx_idx += 1
            if pz[i] is None:
                pz[i] = remaining_z[rz_idx]
                rz_idx += 1

        seeded.append({'px': px, 'pz': pz, 'fitness': 0})

    return seeded


def tournament_selection(population, k):
    """Chọn lọc cá thể cha mẹ bằng Tournament Selection"""
    selection = random.sample(population, k)
    return max(selection, key=lambda ind: ind['fitness'])

def order_crossover(p1, p2):
    """Lai ghép OX chuẩn (O(N) Complexity) giữ nguyên tính toàn vẹn hoán vị"""
    size = len(p1)

    # Cần ít nhất 2 phần tử để chọn 2 điểm cắt khác nhau
    if size < 2:
        return list(p1)

    # Đảm bảo a < b để đoạn gen được chép luôn không rỗng
    a, b = sorted(random.sample(range(size), 2))
    if a == b:
        b = min(b + 1, size)

    child = [None] * size

    # 1. Chép đoạn gen giữa 2 điểm cắt từ cha (p1)
    child[a:b] = p1[a:b]
    present = set(child[a:b])  # Dùng Set để tra cứu O(1)

    # 2. Xếp lại mẹ (p2) bắt đầu từ điểm cắt b vòng lại
    p2_reordered = p2[b:] + p2[:b]

    # Dùng modulo để wrap-around đúng cách, tránh IndexError
    curr_idx = b % size
    for val in p2_reordered:
        if val not in present:
            while child[curr_idx] is not None:
                curr_idx = (curr_idx + 1) % size
            child[curr_idx] = val
            present.add(val)
            curr_idx = (curr_idx + 1) % size

    return child

def mutate_swap(p, pm):
    """Đột biến hoán đổi vị trí gen ngẫu nhiên (nhiều điểm)"""
    if random.random() < pm:
        k = random.randint(1, 3) # Hoán đổi 1 đến 3 cặp để tăng đột biến
        for _ in range(k):
            idx1, idx2 = random.sample(range(len(p)), 2)
            p[idx1], p[idx2] = p[idx2], p[idx1]
    return p


def repair_individual(ind, list_Y, T, y_index):
    """
    (A) THÊM REPAIR FUNCTION:
    - Sửa chữa cá thể sau khi lai ghép và đột biến.
    - Cố gắng chọn triple hợp lệ (x,y,z) thuộc T cho các vị trí đang bị lỗi.
    - Giữ nguyên tính hoán vị của px và pz.
    """
    n = len(list_Y)
    px = ind['px']
    pz = ind['pz']
    
    # Tìm các vị trí lỗi
    invalid_indices = [i for i in range(n) if (px[i], list_Y[i], pz[i]) not in T]
    if not invalid_indices:
        return ind
        
    avail_x = set(px[i] for i in invalid_indices)
    avail_z = set(pz[i] for i in invalid_indices)
    
    # Xóa tạm các gen tại vị trí lỗi
    for i in invalid_indices:
        px[i] = None
        pz[i] = None
        
    # Thử thay bằng triple hợp lệ nếu có
    for i in invalid_indices:
        y = list_Y[i]
        valid_candidates = [(x, z) for x, z in y_index.get(y, []) if x in avail_x and z in avail_z]
        if valid_candidates:
            x, z = random.choice(valid_candidates)
            px[i] = x
            pz[i] = z
            avail_x.remove(x)
            avail_z.remove(z)
            
    # Điền ngẫu nhiên phần còn lại để giữ tính hoán vị (không trùng lặp)
    rem_x = list(avail_x)
    rem_z = list(avail_z)
    random.shuffle(rem_x)
    random.shuffle(rem_z)
    
    idx_x, idx_z = 0, 0
    for i in invalid_indices:
        if px[i] is None:
            px[i] = rem_x[idx_x]
            idx_x += 1
        if pz[i] is None:
            pz[i] = rem_z[idx_z]
            idx_z += 1
            
    return ind


def local_search_swap(ind, list_Y, T, max_iter=30):
    """
    Local Search nhắm mục tiêu (Targeted First-Improvement).
    Thay vì random mù quáng, chỉ tập trung hoán đổi các vị trí ĐANG BỊ LỖI.
    Điều này giúp thuật toán dễ dàng thoát khỏi mức fitness 49/50.
    """
    n = len(list_Y)
    if n < 2:
        return ind
        
    px = ind['px']
    pz = ind['pz']

    improved = True
    iterations = 0
    
    while improved and iterations < max_iter:
        improved = False
        iterations += 1
        
        # Xác định các vị trí đang lỗi
        invalid_indices = [i for i in range(n) if (px[i], list_Y[i], pz[i]) not in T]
        if not invalid_indices:
            break
            
        random.shuffle(invalid_indices)
        valid_indices = [i for i in range(n) if i not in invalid_indices]
        
        for i in invalid_indices:
            swapped = False
            
            # (C) TỐI ƯU LOCAL SEARCH: Chỉ swap tại các vị trí đang sai (ưu tiên trước)
            candidates_invalid = list(invalid_indices)
            candidates_invalid.remove(i)
            random.shuffle(candidates_invalid)
            
            candidates_valid = list(valid_indices)
            random.shuffle(candidates_valid)
            
            # Ưu tiên biến nghiệm gần đúng -> nghiệm đúng
            candidates = candidates_invalid + candidates_valid
            
            for j in candidates:
                old_j_valid = 1 if j in valid_indices else 0
                old_total = old_j_valid # i always invalid, so old_i_valid = 0
                
                # --- Thử swap px ---
                new_i_valid = 1 if (px[j], list_Y[i], pz[i]) in T else 0
                new_j_valid = 1 if (px[i], list_Y[j], pz[j]) in T else 0
                if new_i_valid + new_j_valid > old_total:
                    px[i], px[j] = px[j], px[i]
                    improved = True
                    swapped = True
                    break
                    
                # --- Thử swap pz ---
                new_i_valid_z = 1 if (px[i], list_Y[i], pz[j]) in T else 0
                new_j_valid_z = 1 if (px[j], list_Y[j], pz[i]) in T else 0
                if new_i_valid_z + new_j_valid_z > old_total:
                    pz[i], pz[j] = pz[j], pz[i]
                    improved = True
                    swapped = True
                    break
                    
            if swapped:
                break # Cập nhật lại invalid_indices

    # Cập nhật fitness
    ind['fitness'] = calculate_fitness(px, pz, list_Y, T)
    return ind

# =============================================================================
# MODULE 3: VÒNG LẶP CHÍNH (MEMETIC ALGORITHM)
# =============================================================================
def run_ga(file_path):
    """
    Chạy giải thuật Memetic Algorithm cho bài toán 3DM.
    Kết hợp: Greedy Seeding + OX Crossover + Adaptive Mutation + Local Search.

    Returns:
        dict: {
            "algorithm": "MA",
            "status": "success" | "failed" | "error",
            "matching": list | None,
            "fitness": int,
            "n": int,
            "runtime": float,
            "message": str
        }
    """
    print("=" * 60)
    print(" BẮT ĐẦU CHẠY GIẢI THUẬT MEMETIC (MA)")
    print("=" * 60)
    
    start_time = time.time()
    
    # 1. Nạp dữ liệu
    data = load_data_from_csv(file_path)
    if not data:
        return {
            "algorithm": "MA",
            "status": "error",
            "matching": None,
            "fitness": 0,
            "n": 0,
            "runtime": 0,
            "message": "Không thể nạp dữ liệu từ CSV."
        }

    list_X, list_Y, list_Z, T = data
    n = len(list_Y)
    
    print(f"[DATA] Đã nạp thành công: |X|={len(list_X)}, |Y|={n}, |Z|={len(list_Z)}")
    print(f"[DATA] Số bộ ba hợp lệ trong không gian: |T|={len(T)}")
    print(f"[PARAMS] Quần thể: {PARAMS['N_POP']}, G_max: {PARAMS['G_MAX']}\n")

    # 2. Xây dựng chỉ mục Y để phục vụ Greedy Seeding
    y_index = build_y_index(T, list_Y)

    # 3. Khởi tạo quần thể: hỗn hợp Greedy + Random
    n_greedy = min(PARAMS['N_GREEDY_SEED'], PARAMS['N_POP'] // 2)
    n_random = PARAMS['N_POP'] - n_greedy

    greedy_pop = greedy_seeding(list_X, list_Y, list_Z, T, y_index, n_greedy)
    random_pop = init_population(list_X, list_Z, n_random)
    pop = greedy_pop + random_pop

    print(f"[INIT] Greedy seeded: {n_greedy}, Random: {n_random}")

    # 4. Đánh giá fitness ban đầu + Local Search cho top cá thể
    for ind in pop:
        ind['fitness'] = calculate_fitness(ind['px'], ind['pz'], list_Y, T)
    pop.sort(key=lambda x: x['fitness'], reverse=True)

    # Local search cho top 30 cá thể ban đầu
    ls_count = min(30, len(pop))
    for ind in pop[:ls_count]:
        local_search_swap(ind, list_Y, T, PARAMS['LS_MAX_ITER'])
    pop.sort(key=lambda x: x['fitness'], reverse=True)

    valid_init = sum(1 for i in range(n) if (pop[0]['px'][i], list_Y[i], pop[0]['pz'][i]) in T)
    print(f"[INIT] Sau Local Search: Valid = {valid_init}/{n} | Fitness = {pop[0]['fitness']}")

    # Kiểm tra nếu đã tìm thấy perfect matching ngay từ đầu
    if pop[0]['fitness'] == n:
        exec_time = time.time() - start_time
        best_ind = pop[0]
        matching_list = []
        for i in range(n):
            triple = (best_ind['px'][i], list_Y[i], best_ind['pz'][i])
            if triple in T:
                matching_list.append(triple)
        _print_result(best_ind, list_Y, T, n, exec_time)
        return {
            "algorithm": "MA",
            "status": "success",
            "matching": matching_list,
            "fitness": n,
            "n": n,
            "runtime": exec_time,
            "message": f"Hợp lệ: {n}/{n}. Tìm thấy ngay từ khởi tạo. Thời gian: {exec_time:.4f}s."
        }

    best_ind = copy.deepcopy(pop[0])
    no_improve_count = 0
    current_pm = PARAMS['P_M_INIT']
    
    # 5. Tiến hóa
    for g in range(PARAMS['G_MAX']):
        # Đánh giá Fitness (chỉ đánh giá cá thể chưa có fitness)
        for ind in pop:
            if ind['fitness'] == 0:
                ind['fitness'] = calculate_fitness(ind['px'], ind['pz'], list_Y, T)
            
        # Sắp xếp giảm dần
        pop.sort(key=lambda x: x['fitness'], reverse=True)
        current_best = pop[0]
        
        # Cập nhật Best-so-far
        if current_best['fitness'] > best_ind['fitness']:
            best_ind = copy.deepcopy(current_best)
            no_improve_count = 0
            current_pm = PARAMS['P_M_INIT']  # Reset mutation rate
        else:
            no_improve_count += 1
            # Adaptive mutation: tăng dần khi bị kẹt
            ratio = min(1.0, no_improve_count / PARAMS['K_STOP'])
            current_pm = (PARAMS['P_M_INIT']
                         + ratio * (PARAMS['P_M_MAX'] - PARAMS['P_M_INIT']))
            
        # In log giám sát mỗi 20 thế hệ
        if g % 20 == 0 or current_best['fitness'] == n:
            valid_count = sum(1 for i in range(n) if (best_ind['px'][i], list_Y[i], best_ind['pz'][i]) in T)
            print(f"[Thế hệ {g:03d}] Valid: {valid_count}/{n} | Fitness: {best_ind['fitness']}"
                  f" (P_M: {current_pm:.3f})")
            
        # Kiểm tra điều kiện dừng
        if best_ind['fitness'] == n:
            print(f"\n[INFO] ĐÃ TÌM THẤY PERFECT MATCHING tại thế hệ {g}")
            break
        if no_improve_count >= PARAMS['K_STOP']:
            print(f"\n[INFO] Quần thể hội tụ, không cải thiện sau"
                  f" {PARAMS['K_STOP']} thế hệ")
            break
            
        # Sinh sản quần thể mới
        new_pop = []
        
        # Elitism: Chuyển tinh hoa sang thế hệ sau an toàn
        new_pop.extend(copy.deepcopy(pop[:PARAMS['N_ELITE']]))
        
        # Lấp đầy quần thể bằng Crossover & Mutation
        while len(new_pop) < PARAMS['N_POP']:
            p1 = tournament_selection(pop, PARAMS['K_TOURNAMENT'])
            p2 = tournament_selection(pop, PARAMS['K_TOURNAMENT'])
            
            child1_px, child2_px = list(p1['px']), list(p2['px'])
            child1_pz, child2_pz = list(p1['pz']), list(p2['pz'])
            
            # Crossover
            if random.random() < PARAMS['P_C']:
                child1_px = order_crossover(p1['px'], p2['px'])
                child2_px = order_crossover(p2['px'], p1['px'])
                child1_pz = order_crossover(p1['pz'], p2['pz'])
                child2_pz = order_crossover(p2['pz'], p1['pz'])
            
            # Mutation (adaptive rate)
            child1_px = mutate_swap(child1_px, current_pm)
            child2_px = mutate_swap(child2_px, current_pm)
            child1_pz = mutate_swap(child1_pz, current_pm)
            child2_pz = mutate_swap(child2_pz, current_pm)
            
            c1 = {'px': child1_px, 'pz': child1_pz, 'fitness': 0}
            c2 = {'px': child2_px, 'pz': child2_pz, 'fitness': 0}

            # (A) THÊM REPAIR FUNCTION: Sửa chữa trước khi tính fitness
            c1 = repair_individual(c1, list_Y, T, y_index)
            c2 = repair_individual(c2, list_Y, T, y_index)

            # Local Search cho con cái (tăng chất lượng từng cá thể)
            c1['fitness'] = calculate_fitness(c1['px'], c1['pz'], list_Y, T)
            local_search_swap(c1, list_Y, T, PARAMS['LS_MAX_ITER'])

            new_pop.append(c1)
            if len(new_pop) < PARAMS['N_POP']:
                c2['fitness'] = calculate_fitness(c2['px'], c2['pz'], list_Y, T)
                local_search_swap(c2, list_Y, T, PARAMS['LS_MAX_ITER'])
                new_pop.append(c2)
                
        pop = new_pop

    exec_time = time.time() - start_time

    # Phòng trường hợp best_ind vẫn là None (quần thể rỗng / G_MAX=0)
    if best_ind is None:
        print("[!] Cảnh báo: Không có cá thể tốt nhất nào được ghi nhận.")
        return {
            "algorithm": "MA",
            "status": "failed",
            "matching": [],
            "fitness": 0,
            "n": n,
            "runtime": exec_time,
            "message": "Không tìm được kết quả sau tiến hóa."
        }

    # Xây dựng kết quả có cấu trúc
    matching_list = []
    for i in range(n):
        triple = (best_ind['px'][i], list_Y[i], best_ind['pz'][i])
        if triple in T:
            matching_list.append(triple)

    # In kết quả cuối cùng
    _print_result(best_ind, list_Y, T, n, exec_time)

    # Return dict có cấu trúc
    valid_count = len(matching_list)
    return {
        "algorithm": "MA",
        "status": "success" if best_ind['fitness'] == n else "failed",
        "matching": matching_list,
        "fitness": best_ind['fitness'],
        "n": n,
        "runtime": exec_time,
        "message": f"Hợp lệ: {valid_count}/{n} (Fitness: {best_ind['fitness']}). Thời gian: {exec_time:.4f}s."
    }


def _print_result(best_ind, list_Y, T, n, exec_time):
    """In kết quả cuối cùng ra console."""
    print("\n" + "=" * 60)
    print(f" KẾT QUẢ PHÂN CÔNG TỐI ƯU NHẤT (Thời gian: {exec_time:.4f} giây)")
    print("-" * 60)
    valid_count = 0
    for i in range(n):
        if (best_ind['px'][i], list_Y[i], best_ind['pz'][i]) in T:
            status = "Hợp lệ"
            valid_count += 1
        else:
            status = "LỖI"
        clean_x = best_ind['px'][i].replace("X_", "")
        clean_y = list_Y[i].replace("Y_", "")
        clean_z = best_ind['pz'][i].replace("Z_", "")
        print(f"  {i+1:02d}. [X]: {clean_x:6} | [Y]: {clean_y:6} | [Z]: {clean_z:6} -> {status}")

    print("-" * 60)
    print(f" ĐỘ BAO PHỦ: {valid_count}/{n} bộ hoàn chỉnh (Fitness Score: {best_ind['fitness']}).")
    print("=" * 60)

# =============================================================================
# CHẠY CHƯƠNG TRÌNH
# =============================================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Memetic Algorithm 3DM Solver")
    parser.add_argument('--file', type=str, default=None,
                        help='Đường dẫn file CSV chứa dữ liệu 3DM')
    args = parser.parse_args()

    if args.file:
        file_path = args.file
    else:
        # Fallback: file mẫu trong thư mục 3dm_dataset
        base_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(base_dir)
        file_path = os.path.join(parent_dir, '3dm_dataset', 'final_3dm_small.csv')

    result = run_ga(file_path)
    print(f"\n[STATUS] {result['status']}: {result['message']}")