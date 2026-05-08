import random
import csv

def generate_dataset(seed, filename, n=100, min_t=10000, max_t=15000):
    rnd = random.Random(seed)

    X = [f"x{i}" for i in range(1, n+1)]
    Y = [f"y{i}" for i in range(1, n+1)]
    Z = [f"z{i}" for i in range(1, n+1)]

    # --- Step 1: tạo perfect matching (ẩn) ---
    Y_perm = Y[:]
    Z_perm = Z[:]
    rnd.shuffle(Y_perm)
    rnd.shuffle(Z_perm)

    triples = set()
    for i in range(n):
        triples.add((X[i], Y_perm[i], Z_perm[i]))

    # --- Step 2: sinh thêm triples ngẫu nhiên (tối ưu tốc độ) ---
    target_size = rnd.randint(min_t, max_t)

    # tối ưu: sinh theo batch để giảm vòng lặp
    while len(triples) < target_size:
        remaining = target_size - len(triples)
        batch_size = min(remaining * 2, 2000)  # sinh dư để giảm trùng

        new_batch = zip(
            rnd.choices(X, k=batch_size),
            rnd.choices(Y, k=batch_size),
            rnd.choices(Z, k=batch_size)
        )

        triples.update(new_batch)

    # --- Step 3: sort theo (x,y,z) ---
    triples = sorted(triples)

    # --- Step 4: ghi CSV ---
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["triple_id", "x", "y", "z"])
        for i, (x, y, z) in enumerate(triples, start=1):
            writer.writerow([f"T{i}", x, y, z])


# --- Sinh 5 dataset ---
seeds = [1001, 2002, 3003, 4004, 5005]

for i in range(5):
    generate_dataset(seeds[i], f"large_{i+1}.csv")