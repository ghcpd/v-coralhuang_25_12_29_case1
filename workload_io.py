from __future__ import annotations

import os
import time
import json
import random
from typing import Dict, Any

LOG_PATH = "baseline.log"

def build_payload(i: int) -> Dict[str, Any]:
    # small payload; bottleneck should be I/O not JSON
    return {
        "id": i,
        "ts": time.time(),
        "values": [random.randint(0, 1000) for _ in range(50)],
        "msg": "hello" * 20,
    }

def handle_request(i: int) -> bytes:
    """
    Baseline: intentionally bad logging:
    - open file per request
    - write multiple lines
    - flush every line
    This creates stable tail latency on Windows.
    """
    payload = build_payload(i)

    # bad logging pattern
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        for j in range(20):  # 20 log lines per request
            line = json.dumps({"rid": i, "line": j, "payload": payload}, separators=(",", ":"))
            f.write(line + "\n")
            f.flush()  # forced sync-like behavior in practice
            os.fsync(f.fileno())  # makes it reliably slow (tail latency)
    return b"OK"
