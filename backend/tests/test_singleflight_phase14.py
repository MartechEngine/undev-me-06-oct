from __future__ import annotations

import threading
import time

from app.core.config import settings
from app.services.singleflight import single_flight_auto


def test_single_flight_auto_serializes_concurrent_sections_with_fallback():
    # Force fallback path by pointing to an invalid Redis port and ensuring DEV mode
    prev_url, prev_dev = settings.REDIS_URL, settings.DEV_MODE
    settings.REDIS_URL = "redis://localhost:63999/0"
    settings.DEV_MODE = True
    try:
        key = "test-key-serial"
        entry_times = []

        def worker(i: int):
            with single_flight_auto(key, ttl_sec=2):
                t_in = time.monotonic()
                entry_times.append((i, t_in))
                # Hold the lock long enough to detect ordering
                time.sleep(0.15)

        t1 = threading.Thread(target=worker, args=(1,))
        t2 = threading.Thread(target=worker, args=(2,))
        # Start nearly simultaneously
        t1.start()
        time.sleep(0.01)
        t2.start()
        t1.join()
        t2.join()

        # We should see exactly two entries recorded
        assert len(entry_times) == 2
        # Ensure serialized access: the second entry time should be at least the sleep duration after the first
        entry_times.sort(key=lambda x: x[1])
        first, second = entry_times[0][1], entry_times[1][1]
        assert second - first >= 0.12  # allow some scheduling jitter
    finally:
        settings.REDIS_URL, settings.DEV_MODE = prev_url, prev_dev
