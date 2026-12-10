"""
Step 1: the bounded buffer (list + buffer_lock) and the statistics (dict + stats_lock).

No concurrency yet: the main thread fills and empties a small buffer so we can see the
rules every task will follow in the next steps:
  * putting an item needs buffer_lock and a free slot
  * taking an item needs buffer_lock and at least one item
  * every put/take also updates the counters, which needs stats_lock
and that each TrackedLock knows who holds it.

Run:  python step1_shared_state.py
"""
import config as cfg
from common import SharedState

st = SharedState(capacity=3)
print(f"Bounded buffer, capacity {st.capacity}; counters: {st.stats}\n")

for item in range(1, 5):
    with st.buffer_lock:                      # 1) lock the buffer
        if len(st.buffer) >= st.capacity:
            print(f"put item {item}: buffer FULL {st.buffer} -> a producer would have to wait for space")
            continue
        st.buffer.append(item)
        held, _ = st.snapshot()
        with st.stats_lock:                   # 2) then lock the statistics
            st.stats["produced"] += 1
            print(f"put item {item}: buffer {st.buffer}   locks held: {held['buffer_lock']} has buffer_lock, "
                  f"{st.stats_lock.owner} has stats_lock")

print()
for _ in range(4):
    with st.buffer_lock:
        if not st.buffer:
            print("take: buffer EMPTY [] -> a consumer would have to wait for an item")
            continue
        item = st.buffer.pop(0)
        with st.stats_lock:
            st.stats["consumed"] += 1
        print(f"take item {item}: buffer {st.buffer}")

held, waiting = st.snapshot()
print(f"\nCounters: {st.stats}")
print(f"Lock owners now: {held}  (None = free); threads waiting: {waiting or 'none'}")
print(f"\nDefaults for the next steps (config.py): {cfg.PRODUCERS} producers, {cfg.CONSUMERS} consumers, "
      f"capacity {cfg.BUFFER_CAPACITY}, {cfg.TOTAL_ITEMS} items, watchdog stall {cfg.WATCHDOG_STALL} s")
