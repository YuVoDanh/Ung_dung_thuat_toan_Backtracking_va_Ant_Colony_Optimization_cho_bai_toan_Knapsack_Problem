import time

def stop_reason(deadline, cancel):
    if cancel is not None and cancel.is_set():
        return "cancelled"
    if deadline is not None and time.perf_counter() >= deadline:
        return "timeout"
    return None
