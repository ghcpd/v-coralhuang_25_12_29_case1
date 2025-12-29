#!/usr/bin/env python3
"""
run_tests.py - Execute baseline and optimized implementations for comparison
"""

import subprocess
import sys

def run_command(cmd, label):
    print(f"\n=== {label} ===")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        if result.returncode != 0:
            print(f"ERROR: {label} failed with return code {result.returncode}")
            return False
    except subprocess.TimeoutExpired:
        print(f"ERROR: {label} timed out")
        return False
    except Exception as e:
        print(f"ERROR: {label} failed: {e}")
        return False
    return True

def main():
    print("Running performance comparison tests...")

    # Run baseline
    if not run_command("python runner.py", "BASELINE"):
        sys.exit(1)

    # Run optimized
    if not run_command("python optimized_runner.py", "OPTIMIZED"):
        sys.exit(1)

    print("\n=== COMPARISON ===")
    print("Compare the RESULT lines above for p95, p99, and rps.")

if __name__ == "__main__":
    main()