"""Run `runner.py` while replacing the baseline `workload_io` module with the optimized one.

This imports `optimized_workload` and injects it into `sys.modules` as `workload_io`
so that `runner` will use the optimized implementation without modifying the baseline file.

This script mirrors the baseline's behavior exactly (warmup + measurement phases).
"""
from __future__ import annotations

import sys
import importlib

import optimized_workload as optimized

# inject before importing runner so `import workload_io as workload` binds to optimized
sys.modules["workload_io"] = optimized

import runner

if __name__ == "__main__":
    print("== Warm-up (optimized, excluded) ==")
    runner.run_phase(runner.WARMUP, "warmup")
    print("\n== Measurement (optimized) ==")
    runner.run_phase(runner.MEASURE, "measure")

    # ensure all logs are persisted before exiting
    optimized.drain()
    print("(optimized) logs flushed to disk")
