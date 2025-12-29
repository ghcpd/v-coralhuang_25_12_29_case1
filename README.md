# Performance Optimization — Immutable Baseline

## Summary

This exercise optimizes a provided baseline implementation (`workload_io.py`) that exhibits high tail latency under concurrent load. The baseline is intentionally slow because it opens the log file per request and fsyncs every log line.

This repository adds an optimized implementation that preserves the baseline's semantics (same number of log lines and same fields) but dramatically reduces request tail latency by batching disk writes in a background thread.

---

## What was the bottleneck

- Baseline (`workload_io.py`): opens the log file per request, writes 20 lines per request, calls `flush()` and `os.fsync()` after every write.
- The repeated `fsync()` calls make request latency dominated by disk syncs and cause a large P95/P99.

---

## Optimization approach

- Add `optimized_workload.py` which:
  - Preserves payload shape and performs identical JSON serialization per request.
  - Enqueues each log line to a background writer thread instead of performing immediate file I/O.
  - Background writer batches many lines and performs a single `fsync()` per batch (reduces expensive syncs).
- The optimized path writes to `optimized.log` (baseline still writes to `baseline.log`).
- No baseline files were modified.

Why this is valid:
- The number of log lines, fields, and logical behavior are unchanged.
- Disk I/O still happens; it's batched to improve concurrency and tail latency.

---

## Files added

- `optimized_workload.py` — optimized request handler and background batched logging
- `run_tests` — one-command test runner that executes both baseline and optimized runs using the same `runner.py` logic and prints a comparison
- `README.md` — this documentation

---

## Environment / reproducibility

- Python: 3.10+ (tested with 3.11)
- OS: cross-platform; tests were run on Windows but code uses only the Python standard library

Steps to prepare environment:

1. Create and activate a virtual environment (recommended):
   - python -m venv .venv
   - Windows: `.\.venv\Scripts\activate`
   - macOS / Linux: `source .venv/bin/activate`
2. No external packages required (standard library only).

---

## How to run

- Baseline (uses the provided `workload_io.py`):
  - python runner.py

- Optimized (uses `optimized_workload.py` but the *same* `runner.py` logic):
  - python -c "import sys; import optimized_workload as workload_io; sys.modules['workload_io']=workload_io; import runner"

- One-command comparison (runs both and prints a table):
  - python run_tests

The `run_tests` script will save raw outputs to `baseline_run.txt` and `optimized_run.txt`.

---

## Expected results

- P95 and P99 should be significantly lower for the optimized implementation.
- Throughput (requests/sec) should be higher because request threads are not blocked on frequent disk syncs.

---

## Notes and trade-offs

- Durability window: batching introduces a small window where recent log lines are held in memory before being fsynced. To mitigate this, the writer flushes frequently (50ms) and on process exit.
- This is a standard engineering trade-off (throughput / latency vs. immediate durability) and acceptable here because we preserve eventual disk persistence and do not drop logs.

---

If you need alternative batching parameters or durability guarantees (for example, sync every request), those can be adjusted in `optimized_workload.py`.
