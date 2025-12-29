"""
Runner for optimized workload implementation.
Uses identical load model as baseline runner.py for fair comparison.
"""

import time
import math
import threading
from concurrent.futures import ThreadPoolExecutor

import workload_io_optimized as workload

CONCURRENCY = 50
TOTAL = 5000
WARMUP = 500
MEASURE = TOTAL - WARMUP


def quantile(sorted_arr, q):
    if not sorted_arr:
        return 0.0
    pos = math.ceil(q * len(sorted_arr)) - 1
    pos = max(0, min(pos, len(sorted_arr) - 1))
    return sorted_arr[pos]


def run_phase(n: int, name: str):
    latencies = []
    errors = 0

    lock = threading.Lock()
    counter = 0

    def worker():
        nonlocal counter, errors
        while True:
            with lock:
                if counter >= n:
                    return
                idx = counter
                counter += 1

            t0 = time.perf_counter()
            try:
                workload.handle_request(idx)
            except Exception:
                with lock:
                    errors += 1
            dt = (time.perf_counter() - t0) * 1000.0
            with lock:
                latencies.append(dt)

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        for _ in range(CONCURRENCY):
            pool.submit(worker)
    wall = time.perf_counter() - start

    latencies.sort()
    p50 = quantile(latencies, 0.50)
    p90 = quantile(latencies, 0.90)
    p95 = quantile(latencies, 0.95)
    p99 = quantile(latencies, 0.99)
    rps = n / wall if wall > 0 else 0.0

    print(
        f"RESULT phase={name} n={n} conc={CONCURRENCY} "
        f"p50={p50:.1f} p90={p90:.1f} p95={p95:.1f} p99={p99:.1f} "
        f"rps={rps:.1f} errors={errors}"
    )


if __name__ == "__main__":
    # Initialize logging system
    workload.init_logging()
    
    try:
        print("== Warm-up (excluded) ==")
        run_phase(WARMUP, "warmup")
        print("\n== Measurement ==")
        run_phase(MEASURE, "measure")
    finally:
        # Ensure all logs are flushed before exit
        workload.shutdown_logging()
