# Performance optimization — buffered logging

## Summary

This repository contains a **baseline** (read-only) and an **optimized** implementation that demonstrates a substantial reduction in tail latency and higher throughput under the same load model.

- Baseline files (immutable): `workload_io.py`, `runner.py`
- Optimized implementation (new): `optimized_workload.py`
- Helpers: `run_optimized.py`, `run_tests`

## Problem

The baseline performs extremely inefficient logging:
- opens the log file per request
- writes 20 lines per request
- calls `flush()` and `os.fsync()` for every line

On Windows this pattern produces high and unstable tail latency.

## Bottleneck

Excessive per-line I/O and frequent `fsync()` calls cause the worker threads to block on disk, producing large P95/P99 latencies and limiting throughput.

## Optimization approach (what changed)

- Introduced a single background writer thread that:
  - keeps the file open
  - batches many log lines into one write
  - performs a single `fsync()` per batch
- Preserved semantics:
  - still emits exactly 20 JSON lines per request with the same fields and separators
  - logs are persisted to disk (batched) — `drain()` ensures durability for tests
- No third-party libraries; Python standard library only

## Why this is safe

- Does not drop or alter logged fields or the number of log lines
- Does not eliminate disk I/O — it reduces syscall frequency by batching
- Backpressure is enforced by a bounded queue (puts will block if the writer cannot keep up)

## How to run (reproducible)

Requirements:
- Python 3.8+ (tested on 3.11)
- OS: cross-platform; baseline exhibits worst tail on Windows

Quick start (recommended):

1. Create and activate a virtual environment (optional but recommended):

   python -m venv .venv
   .\.venv\Scripts\activate   # Windows
   source .venv/bin/activate   # macOS / Linux

2. Run the comparison (single command):

   python run_tests

This will:
- run the immutable baseline (`runner.py`)
- run the optimized implementation (`run_optimized.py`)
- verify that both produced the same number of log lines
- print raw outputs and a comparison table (P50/P90/P95/P99 + rps)

## Files added

- `optimized_workload.py` — optimized, drop-in workload implementation
- `run_optimized.py` — imports optimized implementation as `workload_io` and runs `runner`
- `run_tests` — one-command runner that executes both variants and compares results
- `README.md` — this file

## Notes for reviewers

- The baseline files were not modified.
- The optimized implementation intentionally keeps the same JSON formatting so diffs of log lines are straightforward.
- The main trade-off: batched fsync increases latency of durability (time until data on disk), but dramatically reduces application-observed tail latency and increases throughput. Tests call `drain()` to ensure logs are persisted before measuring results.

## Reproducing environment

- Python: 3.8+
- No extra packages required
- Tested on Windows and Linux

## What to inspect for correctness

- `baseline.log` vs `optimized.log` should both contain exactly `TOTAL * 20` lines
- `run_tests` will fail if line counts do not match or if optimized does not improve P95 and RPS

---

If you want a variant that keeps synchronous durability but reuses a single file descriptor (smaller change), I can add that as an alternate implementation.
