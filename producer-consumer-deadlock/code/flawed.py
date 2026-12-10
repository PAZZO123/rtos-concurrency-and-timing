"""
Step 2: the FLAWED producer and consumer tasks.

Both roles need the same two locks, but they take them in OPPOSITE orders:

    producer:  buffer_lock  ->  stats_lock
    consumer:  stats_lock   ->  buffer_lock      <-- the bug

So a producer can hold buffer_lock and wait for stats_lock while a consumer holds
stats_lock and waits for buffer_lock. Each holds exactly what the other needs: a cycle,
and neither can ever continue (deadlock).
"""
import random

import config as cfg
from common import now


def work(span, rng):
    """Time spent producing or consuming outside the locks."""
    import time
    time.sleep(rng.uniform(*span))


def producer(st, name, count, rng):
    for i in range(count):
        work(cfg.PRODUCE_TIME, rng)
        t0 = now()
        with st.buffer_lock:                          # 1st lock: buffer
            while len(st.buffer) >= st.capacity:      # no space: wait (releases buffer_lock while waiting)
                st.not_full.wait()
            st.buffer.append((name, i))
            st.not_empty.notify()                     # wake one waiting consumer
            with st.stats_lock:                       # 2nd lock: statistics (still holding buffer_lock)
                st.stats["produced"] += 1
                st.stats["producer_wait"] += now() - t0


def consumer(st, name, rng):
    while True:
        work(cfg.CONSUME_TIME, rng)
        t0 = now()
        with st.stats_lock:                           # 1st lock: statistics   <-- opposite order
            with st.buffer_lock:                      # 2nd lock: buffer
                while not st.buffer and not st.done:  # nothing to take: wait (keeps stats_lock!)
                    st.not_empty.wait(0.05)
                if not st.buffer:                     # all items consumed: finish
                    return
                st.buffer.pop(0)
                st.not_full.notify()                  # wake one waiting producer
                st.stats["consumed"] += 1
                st.stats["consumer_wait"] += now() - t0
                if st.stats["consumed"] >= st.total:
                    st.done = True
                    st.not_empty.notify_all()


ORDER = {"producer": "buffer_lock -> stats_lock", "consumer": "stats_lock -> buffer_lock"}
