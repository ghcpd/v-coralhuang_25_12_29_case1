from __future__ import annotations

import time
import json
import random
import threading
import queue
import os
import atexit
from typing import Dict, Any, List, Tuple

LOG_PATH = "optimized.log"


def build_payload(i: int) -> Dict[str, Any]:
    # match baseline payload shape
    return {
        "id": i,
        "ts": time.time(),
        "values": [random.randint(0, 1000) for _ in range(50)],
        "msg": "hello" * 20,
    }


# queue item: (list_of_lines, completion_event)
_write_queue: "queue.Queue[Tuple[List[str], threading.Event]]" = queue.Queue()
_shutdown = False


def _writer_thread():
    """
    Background writer that batches multiple requests into fewer writes and fsyncs.

    For each batch we write all lines and call f.flush(); os.fsync(f.fileno()) once, then
    notify the waiting requestors. This preserves the same disk writes (all lines),
    but reduces the number of expensive fsync calls and file opens.
    """
    global _shutdown
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        while not _shutdown:
            try:
                # wait for first item
                item = _write_queue.get(timeout=0.1)
            except Exception:
                continue

            batch: List[Tuple[List[str], threading.Event]] = [item]
            try:
                # drain quickly to form a batch
                while True:
                    item2 = _write_queue.get_nowait()
                    batch.append(item2)
            except queue.Empty:
                pass

            # write batch
            for lines, _event in batch:
                for line in lines:
                    f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())

            # notify all events
            for _lines, event in batch:
                event.set()

    # flush remaining items if any
    while not _write_queue.empty():
        try:
            lines, event = _write_queue.get_nowait()
        except queue.Empty:
            break
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            for line in lines:
                f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())
        event.set()


_writer = threading.Thread(target=_writer_thread, daemon=True)
_writer.start()


def shutdown():
    global _shutdown
    _shutdown = True
    _writer.join(timeout=2.0)


atexit.register(shutdown)


def handle_request(i: int) -> bytes:
    """
    Produces the same log lines as baseline but enqueues them to be written by a
    background thread. The call blocks until the lines have been flushed and
    fsynced to disk, preserving semantics that the log lines are persisted when
    the request returns.
    """
    payload = build_payload(i)

    lines: List[str] = []
    for j in range(20):
        line = json.dumps({"rid": i, "line": j, "payload": payload}, separators=(",", ":"))
        lines.append(line)

    ev = threading.Event()
    _write_queue.put((lines, ev))
    # wait until background writer flushes and fsyncs this batch
    ev.wait()
    return b"OK"
