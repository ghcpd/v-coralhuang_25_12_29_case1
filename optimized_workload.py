from __future__ import annotations

import os
import time
import json
import random
import threading
import queue
import atexit
from typing import Dict, Any

LOG_PATH = "optimized.log"

log_queue = queue.Queue()

def log_worker():
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        batch = []
        batch_size = 0
        while True:
            try:
                item = log_queue.get(timeout=0.1)  # wait a bit
                if item is None:  # poison pill
                    break
                batch.append(item)
                batch_size += 1
                # try to get more without blocking
                while not log_queue.empty() and batch_size < 1000:  # limit batch size
                    batch.append(log_queue.get())
                    batch_size += 1
                # write batch
                for line in batch:
                    f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())  # fsync the batch
                batch.clear()
                batch_size = 0
            except queue.Empty:
                if batch:
                    for line in batch:
                        f.write(line + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                    batch.clear()
                    batch_size = 0
        # final flush
        if batch:
            for line in batch:
                f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())

thread = threading.Thread(target=log_worker)
thread.start()

def flush_logs():
    log_queue.put(None)  # poison pill
    thread.join(timeout=10)  # wait up to 10s

atexit.register(flush_logs)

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
    Optimized: asynchronous logging with batched fsync
    - Queue log lines
    - Background thread batches writes and fsyncs
    - Reduces per-request I/O blocking
    """
    payload = build_payload(i)

    for j in range(20):  # 20 log lines per request
        line = json.dumps({"rid": i, "line": j, "payload": payload}, separators=(",", ":"))
        log_queue.put(line)
    return b"OK"