"""Optimized workload: buffered background writer that preserves semantics of the baseline

- Same public API as baseline: `handle_request(i)`
- Writes the same number of log lines and identical JSON shape.
- Uses a background thread + batching to reduce per-request latency and fsync frequency.
- Provides `drain()` and `shutdown()` helpers for deterministic tests.

This file is intentionally a new file (baseline is `workload_io.py` and is NOT modified).
"""
from __future__ import annotations

import atexit
import json
import os
import queue
import threading
import time
import random
from typing import Any, Dict

LOG_PATH = "optimized.log"
_BATCH_SIZE = 200       # number of lines to write per physical write
_BATCH_TIMEOUT = 0.05   # max seconds to wait for a batch
_QUEUE_MAX = 100_000

_q: "queue.Queue[str]" = queue.Queue(maxsize=_QUEUE_MAX)
_stop = threading.Event()
_writer_thread: threading.Thread | None = None


def build_payload(i: int) -> Dict[str, Any]:
    # keep payload shape identical to baseline
    return {
        "id": i,
        "ts": time.time(),
        "values": [random.randint(0, 1000) for _ in range(50)],
        "msg": "hello" * 20,
    }


def _writer_loop(path: str) -> None:
    """Background writer: batch lines and fsync once per batch."""
    # keep file open for lifetime of process
    with open(path, "a", encoding="utf-8") as f:
        buf: list[str] = []
        while not (_stop.is_set() and _q.empty()):
            try:
                # block up to timeout to collect a batch
                line = _q.get(timeout=_BATCH_TIMEOUT)
                buf.append(line)
                # drain additional items without blocking
                while len(buf) < _BATCH_SIZE:
                    try:
                        line = _q.get_nowait()
                        buf.append(line)
                    except queue.Empty:
                        break
            except queue.Empty:
                # timeout — flush whatever we have
                pass

            if not buf:
                continue

            # write batch as a single write + single fsync
            f.write("".join(l + "\n" for l in buf))
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                # on some platforms fsync may fail for non-files (ignore here)
                pass
            buf.clear()


def _ensure_writer() -> None:
    global _writer_thread
    if _writer_thread is None:
        _writer_thread = threading.Thread(target=_writer_loop, args=(LOG_PATH,))
        _writer_thread.daemon = False
        _writer_thread.start()


def handle_request(i: int) -> bytes:
    """Enqueue log lines quickly; background thread performs batched I/O.

    Semantics preserved:
    - emits 20 lines per request
    - each line uses identical JSON fields and separators
    - lines are eventually persisted to disk (see drain())
    """
    _ensure_writer()
    payload = build_payload(i)

    # create lines identical in format to baseline
    for j in range(20):
        line = json.dumps({"rid": i, "line": j, "payload": payload}, separators=(",", ":"))
        # put will block only if queue is full — backpressure preserves work
        _q.put(line)

    return b"OK"


def drain(timeout: float | None = None) -> None:
    """Block until the queue is drained and all data flushed to disk.

    Used by test harness to ensure logs are written before process exit.
    """
    start = time.time()
    # wait for queue to become empty
    while not _q.empty():
        time.sleep(0.001)
        if timeout is not None and (time.time() - start) > timeout:
            raise TimeoutError("timeout waiting for optimized queue to drain")

    # give writer one final chance to flush
    # signal the writer to exit once queue is empty, then wait for thread
    _stop.set()
    if _writer_thread is not None:
        _writer_thread.join(timeout=timeout)


def shutdown(timeout: float | None = 1.0) -> None:
    """Alias for drain(); kept for semantic clarity."""
    drain(timeout=timeout)


# best-effort cleanup if the test harness or user forgets to call drain()
atexit.register(lambda: (_stop.set() or (_writer_thread.join(0.1) if _writer_thread else None)))
