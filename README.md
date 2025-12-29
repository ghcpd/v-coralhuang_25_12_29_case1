# Performance Optimization — Buffered Batched Logging

✅ **Problem:** The baseline implementation (`workload_io.py`) writes 20 lines per request and calls `f.flush()` and `os.fsync()` on each line while opening the log file per request. Under 50-concurrency this produces very high tail latency and low throughput.

💡 **Bottleneck identified:** Frequent file opens and an fsync per line create expensive synchronous I/O pressure and cause high P95/P99 latencies.

🔧 **Optimization approach:** Add an optimized workload implementation (`optimized_workload.py`) that preserves all log lines and content but batches writes and fsyncs in a background thread:
- Requests enqueue their log lines and wait on an event.
- A single background writer thread accumulates multiple requests and performs one write + flush + single fsync per batch.
- This reduces the number of fsyncs and file opens while preserving semantics (requests block until their lines have been persisted).

---

## Files added

- `optimized_workload.py` — optimized implementation (background writer, batching fsyncs)
- `runner_opt.py` — copy of `runner.py` that uses `optimized_workload` for an apples-to-apples comparison
- `run_tests` — script that runs baseline and optimized runs, prints raw outputs and a comparison table
- `README.md` — this document

---

## Environment / Repro

- Python: 3.8+ recommended (standard library only)
- OS: Tested on Windows; should work cross-platform

Setup:
1. Create and activate a virtual environment if desired:
   python -m venv .venv
   .\.venv\Scripts\activate   (Windows)
   source .venv/bin/activate   (macOS / Linux)

2. No additional packages required.

---

## How to run

- Run the baseline (original):
  python runner.py

- Run the optimized version:
  python runner_opt.py

- Run both and compare (one command):
  python run_tests

`run_tests` will exit non-zero if either run fails and will print raw outputs followed by a comparison table showing P50/P90/P95/P99 and rps.

---

## Notes on correctness

- The optimized implementation preserves the number of log lines, the logged fields, and ensures that handle_request blocks until the lines for that request have been flushed and fsynced to disk.
- The optimization does not remove disk I/O — it reduces the frequency of expensive fsync operations by batching them across concurrent requests.

---

## Performance evidence

After running `python run_tests`, examine the printed raw outputs and the comparison summary showing metrics for baseline and optimized runs (P50/P90/P95/P99 and requests/sec).


