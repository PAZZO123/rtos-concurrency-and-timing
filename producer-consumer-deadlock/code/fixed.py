"""
Step 4: the CORRECTED producer and consumer tasks.

The only change from flawed.py: the consumer now takes the locks in the SAME order as
the producer. One global rule for every task in the system:

    always  buffer_lock  ->  stats_lock

A task holding stats_lock never waits for buffer_lock any more, so a cycle
"A waits for a lock held by B, B waits for a lock held by A" cannot form. This removes
Coffman's CIRCULAR WAIT condition; the other three conditions (mutual exclusion,
hold-and-wait, no preemption) are still present, but deadlock needs all four.
"""
import config as cfg
from common import now
from flawed import work


def producer(st, name, count, rng):
    # unchanged lock order from flawed.py: buffer_lock -> stats_lock
    # step 5 instrumentation, per item:
    #   space wait  = time blocked because the buffer was FULL (not_full.wait)
    #   block time  = time from asking for buffer_lock until the item is in the buffer
    #                 (= waiting for the lock itself + space wait)
    for i in range(count):
        work(cfg.PRODUCE_TIME, rng)
        t0 = now()
        with st.buffer_lock:                          # 1st lock: buffer
            s0 = now()
            while len(st.buffer) >= st.capacity:
                st.not_full.wait()
            space = now() - s0
            st.buffer.append((name, i))
            st.not_empty.notify()
            with st.stats_lock:                       # 2nd lock: statistics
                block = now() - t0
                st.stats["produced"] += 1
                st.stats["producer_wait"] += block
                st.stats["space_waits"].append(space)
                st.stats["producer_blocks"].append(block)


def consumer(st, name, rng):
    # step 5 instrumentation, per item:
    #   item wait   = time blocked because the buffer was EMPTY (not_empty.wait)
    #   block time  = time from asking for buffer_lock until the item is taken
    while True:
        work(cfg.CONSUME_TIME, rng)
        t0 = now()
        with st.buffer_lock:                          # 1st lock: buffer      <-- FIXED: same order as producer
            s0 = now()
            while not st.buffer and not st.done:      # waiting now holds NO other lock
                st.not_empty.wait(0.05)
            if not st.buffer:
                return
            wait_item = now() - s0
            st.buffer.pop(0)
            st.not_full.notify()
            with st.stats_lock:                       # 2nd lock: statistics
                block = now() - t0
                st.stats["consumed"] += 1
                st.stats["consumer_wait"] += block
                st.stats["item_waits"].append(wait_item)
                st.stats["consumer_blocks"].append(block)
                if st.stats["consumed"] >= st.total:
                    st.done = True
                    st.not_empty.notify_all()


ORDER = {"producer": "buffer_lock -> stats_lock", "consumer": "buffer_lock -> stats_lock"}
