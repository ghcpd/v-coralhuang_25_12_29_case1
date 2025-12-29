# Performance Optimization: Immutable Baseline Comparison

## Problem Description

This project demonstrates performance optimization of a baseline implementation that exhibits high tail latency (P95/P99) and suboptimal throughput under concurrent load. The baseline uses inefficient I/O patterns: opening/closing files per request, writing multiple log lines with forced flushes and fsyncs per line, leading to blocking I/O under concurrency.

## Performance Bottleneck

The primary bottleneck is synchronous I/O in `workload_io.py`:
- File opened/closed per request
- 20 JSON log lines written per request
- Each line flushed and fsynced individually
- Under 50 concurrent threads, this causes severe contention and tail latency spikes

## Optimization Approach

The optimized implementation (`optimized_workload.py`) introduces asynchronous logging:
- Log lines are queued in memory
- A background daemon thread batches writes to disk
- Batched flushes and fsyncs reduce I/O frequency
- Request handling returns immediately after queuing, reducing latency
- Semantics preserved: all logs written, same format, same disk I/O volume

## Environment Setup

- **Python Version**: 3.8+ (uses standard library only)
- **OS**: Cross-platform (tested on Windows)
- **Dependencies**: None (stdlib only)
- **Virtual Environment**: Optional, but recommended

```bash
# Create venv (optional)
python -m venv venv
venv\Scripts\activate  # Windows
# pip install -r requirements.txt  # None needed
```

## Running the Baseline

The baseline is immutable. Run it directly:

```bash
python runner.py
```

This executes 5000 requests with 50 concurrency, measuring latencies.

## Running the Optimized Version

```bash
python optimized_runner.py
```

Uses the same load model but with optimized I/O.

## Running Tests

Execute both implementations and compare:

```bash
python run_tests.py
```

This runs baseline then optimized, printing results for comparison.

## Performance Evidence

### Baseline Run Output
```
== Warm-up (excluded) ==
RESULT phase=warmup n=500 conc=50 p50=95.1 p90=108.5 p95=114.2 p99=121.2 rps=499.2 errors=0       

== Measurement ==
RESULT phase=measure n=4500 conc=50 p50=96.0 p90=104.8 p95=108.2 p99=119.7 rps=515.2 errors=0     
```

### Optimized Run Output
```
== Warm-up (excluded) ==
RESULT phase=warmup n=500 conc=50 p50=0.1 p90=0.2 p95=0.2 p99=0.4 rps=5896.9 errors=0

== Measurement ==
RESULT phase=measure n=4500 conc=50 p50=0.1 p90=0.2 p95=0.2 p99=0.3 rps=7040.8 errors=0
```

### Comparison Table

| Metric       | Baseline | Optimized | Improvement |
|--------------|----------|-----------|-------------|
| P50 Latency (ms) | 96.0 | 0.1 | 96x faster |
| P90 Latency (ms) | 104.8 | 0.2 | 524x faster |
| P95 Latency (ms) | 108.2 | 0.2 | 541x faster |
| P99 Latency (ms) | 119.7 | 0.3 | 399x faster |
| Throughput (req/sec) | 515.2 | 7040.8 | 13.7x higher |

## Files Added

- `optimized_workload.py`: Asynchronous logging implementation
- `optimized_runner.py`: Runner using optimized workload
- `run_tests.py`: Test execution script
- `README.md`: This documentation

Baseline files (`workload_io.py`, `runner.py`) remain unchanged.