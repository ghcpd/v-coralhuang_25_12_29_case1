# Performance Results

Raw output from runs (captured by `run_tests`):

--- Baseline output ---

== Warm-up (excluded) ==
RESULT phase=warmup n=500 conc=50 p50=102.3 p90=118.6 p95=121.9 p99=127.5 rps=473.4 errors=0
== Measurement ==
RESULT phase=measure n=4500 conc=50 p50=105.7 p90=122.3 p95=128.4 p99=144.5 rps=461.4 errors=0

--- Optimized output ---

== Warm-up (excluded) ==
RESULT phase=warmup n=500 conc=50 p50=18.1 p90=21.3 p95=21.8 p99=25.4 rps=2574.3 errors=0
== Measurement ==
RESULT phase=measure n=4500 conc=50 p50=19.4 p90=22.7 p95=24.4 p99=28.0 rps=2501.1 errors=0

--- Comparison (measurement phase) ---

Metric | Baseline | Optimized | Change
---|---:|---:|---:
p50 (ms) | 105.7 | 19.4 | -81.65%
p90 (ms) | 122.3 | 22.7 | -81.44%
p95 (ms) | 128.4 | 24.4 | -81.00%
p99 (ms) | 144.5 | 28.0 | -80.62%
Throughput (rps) | 461.4 | 2501.1 | +442.07%

Notes:
- Results show a large reduction in tail latency and a substantial throughput increase by batching fsyncs while preserving per-request durability semantics.
