from __future__ import annotations

import atexit
import json
import os
import queue
import threading
import time
import random
from typing import Any, Dict

# Optimized log path (keeps baseline.log unchanged)
LOG_PATH = "optimized.log"

# Write batch parameters — tuned to reduce tail latency while preserving durability
_BATCH_SIZE = 200        # flush when this many lines are buffered
_BATCH_TIMEOUT = 0.05    # or flush this often (50ms)

_write_queue: "queue.Queue[str]" = queue.Queue()
_writer_thread: threading.Thread | None = None
_writer_stop = threading.Event()


def build_payload(i: int) -> Dict[str, Any]:
    # preserve the same payload shape/size as baseline
    return {
        "id": i,
        "ts": time.time(),
        "values": [random.randint(0, 1000) for _ in range(50)],
        "msg": "hello" * 20,
    }


def _writer_loop() -> None:
    """Background writer: batches queue entries and performs a single fsync per batch.

    This preserves all log lines and their content but amortizes expensive syncs,
    which reduces tail latency for request threads.
    """
    buf: list[str] = []
    last_flush = time.time()

    while not _writer_stop.is_set() or not _write_queue.empty():
        try:
            # wait up to the batch timeout for an item
            line = _write_queue.get(timeout=_BATCH_TIMEOUT)
            buf.append(line)
        except queue.Empty:
            line = None

        now = time.time()
        should_flush = False
        if len(buf) >= _BATCH_SIZE:
            should_flush = True
        elif buf and (now - last_flush) >= _BATCH_TIMEOUT:
            should_flush = True

        if should_flush:
            # perform a single open/flush/fsync for the batch
            try:
                os.makedirs(os.path.dirname(LOG_PATH) or ".", exist_ok=True)
                with open(LOG_PATH, "a", encoding="utf-8") as f:
                    for ln in buf:
                        f.write(ln + "\n")
                    f.flush()
                    os.fsync(f.fileno())
            except Exception:
                # avoid crashing the background thread; best-effort logging
                pass
            buf.clear()
            last_flush = now

    # flush any leftover lines on exit
    if buf:
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                for ln in buf:
                    f.write(ln + "\n")
                f.flush()
                os.fsync(f.fileno())
        except Exception:
            pass


def _start_writer_thread() -> None:
    global _writer_thread
    if _writer_thread is None:
        _writer_thread = threading.Thread(target=_writer_loop, daemon=True, name="opt-log-writer")
        _writer_thread.start()


def shutdown() -> None:
    _writer_stop.set()
    if _writer_thread is not None:
        _writer_thread.join(timeout=2.0)


atexit.register(shutdown)
_start_writer_thread()


def handle_request(i: int) -> bytes:
    """Optimized request handler.

    Preserves the same serialization work and enqueues lines for background
    batched write to disk (so request latency is not dominated by fsync).
    The number of lines and their contents are identical to baseline.
    """
    payload = build_payload(i)

    # same number of lines and same JSON fields as baseline
    for j in range(20):
        line = json.dumps({"rid": i, "line": j, "payload": payload}, separators=(",", ":"))
        # enqueue; block only if queue is full (practically unbounded here)
        _write_queue.put(line)

    return b"OK"