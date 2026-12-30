"""Đo sorted của Python trên 200.000 số: xáo trộn, đã xếp, 40 đoạn đã xếp nối nhau."""

import random
import statistics
import time

N = 200_000
BATCH = 5_000
REPEATS = 7


def measure(data, repeats=REPEATS):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = sorted(data)
        times.append(time.perf_counter() - start)
    assert result == sorted(data)
    return min(times), statistics.median(times)


def main():
    rng = random.Random(19)
    shuffled = [rng.randint(0, N) for _ in range(N)]
    already_sorted = sorted(shuffled)
    sorted_runs = []
    for start in range(0, N, BATCH):
        sorted_runs.extend(sorted(shuffled[start:start + BATCH]))

    cases = [
        ("Xáo trộn", shuffled),
        ("Đã xếp", already_sorted),
        ("40 đoạn đã xếp", sorted_runs),
    ]
    for label, data in cases:
        best, median = measure(data)
        print(f"{label:16s} | tốt nhất: {best:.4f}s | trung vị: {median:.4f}s")


if __name__ == "__main__":
    main()
