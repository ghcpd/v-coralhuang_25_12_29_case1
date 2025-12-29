#!/usr/bin/env python3
"""
Unified test runner: executes baseline and optimized implementations side-by-side.
Parses results, compares performance, and provides clear output.
"""

import subprocess
import sys
import os
import re
import json
from pathlib import Path


def parse_results(output: str) -> dict:
    """Extract RESULT lines from runner output."""
    results = {}
    for line in output.split('\n'):
        if 'RESULT' in line:
            # Parse: RESULT phase=measure n=4500 conc=50 p50=X p90=Y p95=Z p99=W rps=R errors=E
            match = re.search(r'phase=(\w+)\s+.*?p50=([\d.]+)\s+p90=([\d.]+)\s+p95=([\d.]+)\s+p99=([\d.]+)\s+rps=([\d.]+)\s+errors=(\d+)', line)
            if match:
                phase = match.group(1)
                results[phase] = {
                    'p50': float(match.group(2)),
                    'p90': float(match.group(3)),
                    'p95': float(match.group(4)),
                    'p99': float(match.group(5)),
                    'rps': float(match.group(6)),
                    'errors': int(match.group(7)),
                }
    return results


def cleanup_log_file(filename: str):
    """Remove log file if it exists."""
    if os.path.exists(filename):
        os.remove(filename)


def run_baseline():
    """Execute baseline implementation."""
    print("=" * 70)
    print("RUNNING BASELINE")
    print("=" * 70)
    
    cleanup_log_file("baseline.log")
    
    cmd = [sys.executable, "runner.py"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print("BASELINE FAILED")
        print("STDERR:", result.stderr)
        sys.exit(1)
    
    print(result.stdout)
    baseline_results = parse_results(result.stdout)
    
    if 'measure' not in baseline_results:
        print("ERROR: Could not parse baseline results")
        sys.exit(1)
    
    return baseline_results


def run_optimized():
    """Execute optimized implementation."""
    print("\n" + "=" * 70)
    print("RUNNING OPTIMIZED")
    print("=" * 70)
    
    cleanup_log_file("optimized.log")
    
    cmd = [sys.executable, "runner_optimized.py"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print("OPTIMIZED RUN FAILED")
        print("STDERR:", result.stderr)
        sys.exit(1)
    
    print(result.stdout)
    optimized_results = parse_results(result.stdout)
    
    if 'measure' not in optimized_results:
        print("ERROR: Could not parse optimized results")
        sys.exit(1)
    
    return optimized_results


def compare_results(baseline: dict, optimized: dict):
    """Print comparison table."""
    print("\n" + "=" * 70)
    print("PERFORMANCE COMPARISON")
    print("=" * 70)
    
    baseline_m = baseline['measure']
    optimized_m = optimized['measure']
    
    metrics = [
        ('P50 Latency (ms)', 'p50'),
        ('P90 Latency (ms)', 'p90'),
        ('P95 Latency (ms)', 'p95'),
        ('P99 Latency (ms)', 'p99'),
        ('Throughput (req/s)', 'rps'),
    ]
    
    print(f"\n{'Metric':<25} {'Baseline':>15} {'Optimized':>15} {'Improvement':>15}")
    print("-" * 72)
    
    for metric_name, metric_key in metrics:
        baseline_val = baseline_m[metric_key]
        optimized_val = optimized_m[metric_key]
        
        # For latency: lower is better; for throughput: higher is better
        if metric_key == 'rps':
            improvement_pct = ((optimized_val - baseline_val) / baseline_val * 100) if baseline_val > 0 else 0
            improvement_str = f"+{improvement_pct:.1f}%" if improvement_pct > 0 else f"{improvement_pct:.1f}%"
        else:
            improvement_pct = ((baseline_val - optimized_val) / baseline_val * 100) if baseline_val > 0 else 0
            improvement_str = f"+{improvement_pct:.1f}%" if improvement_pct > 0 else f"{improvement_pct:.1f}%"
        
        print(f"{metric_name:<25} {baseline_val:>15.1f} {optimized_val:>15.1f} {improvement_str:>15}")
    
    print("-" * 72)
    
    # Compute overall improvements
    p95_improvement = ((baseline_m['p95'] - optimized_m['p95']) / baseline_m['p95'] * 100) if baseline_m['p95'] > 0 else 0
    rps_improvement = ((optimized_m['rps'] - baseline_m['rps']) / baseline_m['rps'] * 100) if baseline_m['rps'] > 0 else 0
    
    print(f"\nSummary:")
    print(f"  P95 Latency: {p95_improvement:.1f}% reduction")
    print(f"  Throughput: {rps_improvement:.1f}% improvement")
    
    if baseline_m['errors'] > 0:
        print(f"  Baseline errors: {baseline_m['errors']}")
    if optimized_m['errors'] > 0:
        print(f"  Optimized errors: {optimized_m['errors']}")


def main():
    os.chdir(Path(__file__).parent)
    
    baseline = run_baseline()
    optimized = run_optimized()
    compare_results(baseline, optimized)
    
    print("\n" + "=" * 70)
    print("TEST RUN COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    main()
