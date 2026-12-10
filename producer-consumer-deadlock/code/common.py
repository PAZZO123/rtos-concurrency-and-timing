"""
Shared parts of the producer-consumer simulator (standard library only).

Step 1 builds the two shared resources the brief asks for:
  * the BOUNDED BUFFER: a plain list with a maximum length, guarded by buffer_lock
    (an explicit threading.Lock, not queue.Queue, so we control the acquisition order)
  * the STATISTICS: a dictionary of counters, guarded by stats_lock

Both locks are TrackedLocks: an ordinary threading.Lock that also records which thread
holds it and which threads are waiting for it. The watchdog (step 3) reads that record to
print a lock-wait snapshot when progress stops.
"""
import threading
import time


class TrackedLock:
    """threading.Lock plus bookkeeping: who holds it, who is waiting for it.

    Behaves exactly like a Lock (acquire/release, usable in `with`), so it can also be the
    lock inside a threading.Condition."""
    registry = {}                       # thread name -> name of the lock it is waiting for

    def __init__(self, name):
        self.name = name
        self._lock = threading.Lock()
        self.owner = None               # thread name currently holding the lock

    def acquire(self, blocking=True, timeout=-1):
        me = threading.current_thread().name
        TrackedLock.registry[me] = self.name          # "I am waiting for this lock"
        got = self._lock.acquire(blocking, timeout)
        TrackedLock.registry.pop(me, None)
        if got:
            self.owner = me
        return got

    def release(self):
        self.owner = None
        self._lock.release()

    __enter__ = acquire

    def __exit__(self, *exc):
        self.release()

    # threading.Condition uses these two when it waits on a non-RLock lock
    def _is_owned(self):
        return self.owner == threading.current_thread().name

    def locked(self):
        return self._lock.locked()


class SharedState:
    """The bounded buffer and the statistics, each with its own lock."""

    def __init__(self, capacity, total=0):
        self.capacity = capacity
        self.total = total                            # items to move in this run
        self.done = False                             # set when every item has been consumed
        self.buffer = []                              # bounded buffer: at most `capacity` items
        self.buffer_lock = TrackedLock("buffer_lock")
        self.not_full = threading.Condition(self.buffer_lock)   # producers wait here for space
        self.not_empty = threading.Condition(self.buffer_lock)  # consumers wait here for items
        # counters + (step 5) one entry per item: how long it waited for space / for an item
        self.stats = {"produced": 0, "consumed": 0, "producer_wait": 0.0, "consumer_wait": 0.0,
                      "space_waits": [], "item_waits": [], "producer_blocks": [], "consumer_blocks": []}
        self.stats_lock = TrackedLock("stats_lock")

    def snapshot(self):
        """Who holds each lock and who waits for what (for the watchdog's report)."""
        held = {lk.name: lk.owner for lk in (self.buffer_lock, self.stats_lock)}
        waiting = dict(TrackedLock.registry)
        return held, waiting


def now():
    return time.perf_counter()


def make_watchdog(period, stall, out=print):
    """Step 3: a watchdog THREAD that reports a deadlock by itself, without a manual kill.

    Every `period` seconds it reads the produced-item count. If the count has not changed
    for `stall` seconds while work remains, it prints:
      * the watchdog message (time, items produced)
      * the lock-wait snapshot: which thread holds each lock, which threads wait for which lock
      * the wait-for cycle found in that snapshot (thread -> lock -> owner -> ...)
      * the source line each stuck thread is blocked on
    and sets `stop` so the main program can end.
    The count is read without taking stats_lock on purpose: a deadlocked task may be
    holding it, and a monitor must never block on the thing it is watching."""
    import sys
    import traceback

    def start(st, threads, stop):
        def loop():
            t0 = now()
            last, since = -1, now()
            while not stop.is_set() and any(t.is_alive() for t in threads):
                time.sleep(period)
                count = st.stats["produced"]                 # lock-free read (monitoring only)
                if count != last:
                    last, since = count, now()
                    continue
                if now() - since < stall or st.done:
                    continue
                held, waiting = st.snapshot()
                out(f"[watchdog {now() - t0:6.2f} s] NO PROGRESS for {stall:.1f} s: produced count stuck at {count} "
                    f"of {st.total} -> DEADLOCK")
                out("  lock-wait snapshot:")
                for lk, owner in held.items():
                    out(f"    {lk:<12} held by {owner or '(free)'}")
                for th in sorted(waiting):
                    out(f"    {th:<12} is waiting for {waiting[th]}")
                # follow thread -> lock it waits for -> owner of that lock -> ...
                for th in sorted(waiting):
                    path, cur = [th], th
                    while cur in waiting and len(path) < 10:
                        owner = held.get(waiting[cur])
                        if owner is None:
                            break
                        path += [waiting[cur], owner]
                        if owner == th:
                            out("  wait-for cycle: " + " -> ".join(
                                p if i % 2 == 0 else f"[{p}]" for i, p in enumerate(path)))
                            break
                        cur = owner
                    else:
                        continue
                    if path[-1] == th:
                        break
                frames = sys._current_frames()
                out("  where each task is blocked:")
                for t in threads:
                    f = frames.get(t.ident)
                    if f is None:
                        continue
                    stack = [fr for fr in traceback.extract_stack(f) if fr.filename.endswith(("flawed.py", "fixed.py"))]
                    if stack:
                        fr = stack[-1]
                        out(f"    {t.name:<12} line {fr.lineno:>3} of {fr.filename.split(chr(92))[-1]}: {fr.line}")
                stop.set()
                return
        threading.Thread(target=loop, name="Watchdog", daemon=True).start()
    return start


def run(version, capacity, producers, consumers, total, seed, time_limit=None, watchdog=None):
    """Start the producer and consumer threads of `version` (a module with producer() and
    consumer()) and wait until they finish, the time limit passes, or the watchdog fires.

    Threads are daemons, so a deadlocked run cannot keep the program alive.
    Returns a dict with: finished, elapsed, stats, state (the SharedState)."""
    import random
    TrackedLock.registry.clear()
    st = SharedState(capacity, total)
    per = [total // producers + (1 if k < total % producers else 0) for k in range(producers)]
    threads = [threading.Thread(target=version.producer, args=(st, f"Producer-{k + 1}", per[k], random.Random(seed + k)),
                                name=f"Producer-{k + 1}", daemon=True) for k in range(producers)]
    threads += [threading.Thread(target=version.consumer, args=(st, f"Consumer-{k + 1}", random.Random(seed + 100 + k)),
                                 name=f"Consumer-{k + 1}", daemon=True) for k in range(consumers)]
    t0 = now()
    for t in threads:
        t.start()
    stop = threading.Event()
    if watchdog:
        watchdog(st, threads, stop)               # step 3: runs in its own thread, sets `stop` on deadlock
    while any(t.is_alive() for t in threads) and not stop.is_set():
        if time_limit is not None and now() - t0 > time_limit:
            break
        time.sleep(0.02)
    finished = not any(t.is_alive() for t in threads)
    return {"finished": finished, "elapsed": now() - t0, "stats": dict(st.stats), "state": st, "threads": threads}
