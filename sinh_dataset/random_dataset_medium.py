import random
import csv

def generate_dataset(seed, filename, n=50, min_t=3000, max_t=6000):
    random.seed(seed)

    X = [f"x{i}" for i in range(1, n+1)]
    Y = [f"y{i}" for i in range(1, n+1)]
    Z = [f"z{i}" for i in range(1, n+1)]

    # --- Step 1: tạo perfect matching (ẩn) ---
    Y_perm = Y[:]
    Z_perm = Z[:]
    random.shuffle(Y_perm)
    random.shuffle(Z_perm)

    triples = set()
    for i in range(n):
        triples.add((X[i], Y_perm[i], Z_perm[i]))

    # --- Step 2: thêm random triples ---
    target_size = random.randint(min_t, max_t)

    # tối ưu: tránh quá thưa → bias nhẹ để tăng phủ
    while len(triples) < target_size:
        if random.random() < 0.7:
            # ưu tiên chọn x đều hơn
            x = X[len(triples) % n]
        else:
            x = random.choice(X)

        y = random.choice(Y)
        z = random.choice(Z)

        triples.add((x, y, z))

    # --- Step 3: sort theo (x,y,z) ---
    triples = sorted(triples)

    # --- Step 4: ghi file CSV ---
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["triple_id", "x", "y", "z"])
        for i, (x, y, z) in enumerate(triples, start=1):
            writer.writerow([f"T{i}", x, y, z])

    return triples


# --- Sinh 5 dataset ---
seeds = [111, 222, 333, 444, 555]
datasets = []

for i in range(5):
    data = generate_dataset(seeds[i], f"medium_{i+1}.csv")
    datasets.append(data)

# --- In sample output (5 dòng đầu mỗi dataset) ---
for i, data in enumerate(datasets):
    print(f"\nDataset medium_{i+1}.csv:")
    for row in data[:5]:
        print(row)