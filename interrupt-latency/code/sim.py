"""
Priority-based interrupt latency simulator (Python standard library: threading, time, heapq).

One simulated CPU, driven by real wall-clock time (perf_counter) in milliseconds.

  interrupt sources   one thread per source. It sleeps for its period, then ASSERTS its
                      interrupt (timestamp t_assert) and waits for the CPU. Pending top halves
                      are served highest priority first, one at a time (an ISR cannot be
                      interrupted by another ISR here).
  top half (ISR)      runs as soon as the CPU stops its current bottom-half slice: it always
                      preempts bottom-half work. It busy-works for its duration, then puts a
                      bottom-half task (priority, t_assert, remaining work) into a heapq.
  CPU worker          one thread = the CPU for bottom halves. It always runs the highest-
                      priority ready bottom half, in slices of SLICE ms. Between slices it checks:
                        * a top half is waiting  -> stop, re-queue the remainder, let the ISR run
                        * a higher-priority bottom half is ready -> re-queue the remainder, switch
                      When a bottom half finishes, its response latency = finish - t_assert.

Measured per occurrence:
  interrupt latency = top-half start - t_assert   (assertion to first ISR "instruction")
  top-half duration = top-half end - top-half start
  response latency  = bottom-half finish - t_assert (assertion to completed handling)
  preemptions       = how many times its bottom half was stopped mid-execution
"""
import heapq
import statistics
import sys
import threading
import time

sys.setswitchinterval(5e-5)          # let Python switch threads every 50 us so a waking source is seen quickly
now = time.perf_counter


def spin(seconds):
    """Busy CPU work for `seconds` (the simulated processor is busy, not sleeping)."""
    end = now() + seconds
    while now() < end:
        pass


class Simulator:
    def __init__(self, sources, seconds, slice_ms=0.2, keep_segments=False):
        self.sources = sources
        self.seconds = seconds
        self.slice = slice_ms / 1000
        self.cv = threading.Condition()   # guards every shared field below
        self.irq = []                     # heap of pending top halves: (prio, t_assert, seq, name)
        self.in_isr = False               # a top half is executing
        self.slice_running = False        # the CPU is in the middle of a bottom-half slice
        self.bh = []                      # heap of ready bottom halves: [prio, t_assert, seq, name, remaining_s, record]
        self.log = []                     # one record per completed occurrence
        self.segments = [] if keep_segments else None   # (kind, source, start, end) for the timeline
        self.sources_running = len(sources)
        self.pauses = []                  # (start, end) windows where the host OS paused the process

    def _check_pause(self, a, b, planned, tol=0.0005):
        """A busy-work stretch that took > tol longer than planned means the host OS paused the
        whole process (Windows is not an RTOS). Remember the window so affected occurrences can
        be left out of the clean statistics."""
        if b - a - planned > tol:
            self.pauses.append((a - self.t0, b - self.t0))

    def _stall_monitor(self, done, tick=0.001, limit=0.0025):
        """Not part of the simulated system: a tiny thread that sleeps 1 ms at a time. If it
        wakes more than 2.5 ms later than asked, the whole process was paused by the host OS."""
        prev = now()
        while not done.is_set():
            time.sleep(tick)
            t = now()
            if t - prev > limit:
                self.pauses.append((prev - self.t0, t - self.t0))
            prev = t

    # ---------------- interrupt source + top half ----------------
    def _source(self, s):
        period, top, bottom = s["period"] / 1000, s["top"] / 1000, s["bottom"] / 1000
        k = 0
        while True:
            k += 1
            due = self.t0 + k * period
            if due >= self.t_end:
                break
            delay = due - now()
            if delay > 0:
                time.sleep(delay)
            t_assert = now()                                  # interrupt line asserted
            if t_assert - due > 0.002:                        # woke > 2 ms late: the host OS held us up
                self.pauses.append((due - self.t0, t_assert - self.t0))
            entry = (s["prio"], t_assert, k, s["name"])
            with self.cv:
                heapq.heappush(self.irq, entry)
                self.cv.notify_all()
                # wait until: no other ISR running, CPU between slices, and we are the highest pending IRQ
                while self.in_isr or self.slice_running or self.irq[0] is not entry:
                    self.cv.wait()
                heapq.heappop(self.irq)
                self.in_isr = True
            t_start = now()
            spin(top)                                         # top-half work (interrupts of other sources wait)
            t_end = now()
            self._check_pause(t_start, t_end, top)
            rec = {"source": s["name"], "prio": s["prio"], "seq": k, "t_assert": t_assert - self.t0,
                   "interrupt_latency": t_start - t_assert, "top_half": t_end - t_start, "preemptions": 0}
            with self.cv:
                heapq.heappush(self.bh, [s["prio"], t_assert, k, s["name"], bottom, rec])   # defer the rest
                self.in_isr = False
                self.cv.notify_all()
            if self.segments is not None:
                self.segments.append(("top", s["name"], t_start - self.t0, t_end - self.t0))
        with self.cv:
            self.sources_running -= 1
            self.cv.notify_all()

    # ---------------- CPU worker: bottom halves by strict priority ----------------
    def _cpu(self):
        cur = None
        last = None                                           # (bottom half, end of its previous slice)
        while True:
            with self.cv:
                while True:
                    if self.irq or self.in_isr:               # top halves always go first
                        if cur is not None:                   # preempted mid-execution by an interrupt
                            cur[5]["preemptions"] += 1
                            heapq.heappush(self.bh, cur)
                            cur = None
                        self.cv.wait()
                        continue
                    if cur is None:
                        if self.bh:
                            cur = heapq.heappop(self.bh)
                            cur[5].setdefault("bh_start", now() - self.t0)
                        elif self.sources_running == 0:
                            return
                        else:
                            self.cv.wait(0.005)
                            continue
                    elif self.bh and self.bh[0][0] < cur[0]:  # a higher-priority bottom half is ready
                        cur[5]["preemptions"] += 1
                        heapq.heappush(self.bh, cur)
                        cur = heapq.heappop(self.bh)
                        cur[5].setdefault("bh_start", now() - self.t0)
                        continue
                    break
                self.slice_running = True
            run = min(self.slice, cur[4])
            a = now()
            if last is not None and last[0] is cur and a - last[1] > 0.0005:   # same bottom half, no ISR in between
                self.pauses.append((last[1] - self.t0, a - self.t0))
            spin(run)                                         # one slice of bottom-half work
            b = now()
            self._check_pause(a, b, run)
            if self.segments is not None:
                self.segments.append(("bottom", cur[3], a - self.t0, b - self.t0))
            with self.cv:
                self.slice_running = False
                cur[4] -= run
                last = (cur, b) if not (self.irq or self.in_isr) else None
                if cur[4] <= 1e-9:                            # finished: record the response latency
                    rec = cur[5]
                    rec["finish"] = b - self.t0
                    rec["response_latency"] = b - cur[1]
                    self.log.append(rec)
                    cur = None
                self.cv.notify_all()

    def run(self):
        # Reduce disturbance from the host OS (Windows is not an RTOS): high process priority,
        # 1 ms timer resolution, and no garbage-collection pauses during the run.
        import gc
        restore = None
        if sys.platform == "win32":
            import ctypes
            k32, wm = ctypes.windll.kernel32, ctypes.windll.winmm
            proc = k32.GetCurrentProcess()
            restore = k32.GetPriorityClass(proc)
            k32.SetPriorityClass(proc, 0x80)          # HIGH_PRIORITY_CLASS
            wm.timeBeginPeriod(1)
        gc.disable()
        try:
            self.t0 = now() + 0.05
            self.t_end = self.t0 + self.seconds
            threads = [threading.Thread(target=self._source, args=(s,), name=s["name"], daemon=True) for s in self.sources]
            threads.append(threading.Thread(target=self._cpu, name="CPU", daemon=True))
            done = threading.Event()
            mon = threading.Thread(target=self._stall_monitor, args=(done,), name="stall-monitor", daemon=True)
            mon.start()
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            done.set()
            mon.join()
        finally:
            gc.enable()
            if restore is not None:
                k32.SetPriorityClass(proc, restore)
                wm.timeEndPeriod(1)
        # mark occurrences whose life (assertion -> finish) overlaps a host-OS pause
        for r in self.log:
            r["os_disturbed"] = any(a < r["finish"] and b > r["t_assert"] for a, b in self.pauses)
        return self.log


def stats(values_s):
    """min, mean, max, 95th percentile in milliseconds."""
    v = sorted(x * 1000 for x in values_s)
    return {"n": len(v), "min": v[0], "mean": statistics.mean(v), "max": v[-1], "p95": v[int(0.95 * (len(v) - 1))]}


def summarise(log, sources):
    """Statistics per source over the CLEAN occurrences (those not overlapping a host-OS pause)."""
    out = {}
    for s in sources:
        allr = [r for r in log if r["source"] == s["name"]]
        recs = [r for r in allr if not r.get("os_disturbed")] or allr
        out[s["name"]] = {"response": stats([r["response_latency"] for r in recs]),
                          "interrupt": stats([r["interrupt_latency"] for r in recs]),
                          "top_half": stats([r["top_half"] for r in recs]),
                          "preempted_pct": 100 * sum(r["preemptions"] > 0 for r in recs) / len(recs),
                          "max_preemptions": max(r["preemptions"] for r in recs),
                          "os_disturbed": sum(r.get("os_disturbed", False) for r in allr),
                          "raw_max_response": 1000 * max(r["response_latency"] for r in allr)}
    return out
