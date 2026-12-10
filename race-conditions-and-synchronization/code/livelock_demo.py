"""
Mini Project 3.1 - Lab Task 3: livelock_demo.py
Two tasks each need two locks but take them in OPPOSITE orders. Instead of
blocking (which would deadlock), each task takes its first lock, then TRIES the
second without blocking; on failure it politely releases the first, backs off
and retries. A Barrier keeps both tasks in lockstep, so they collide forever:
both stay busy (retry counter climbs) but neither ever completes (Section 3.8).

--mode lockstep  : fixed, synchronised back-off  -> livelock
--mode random    : randomised back-off, no barrier -> the symmetry breaks, both finish

Usage:  python livelock_demo.py [--mode lockstep|random] [--duration 2.0] [--seed 1]
"""
import argparse
import random
import threading
import time


def sync(barrier, mode):
    """In lockstep mode both tasks meet here, so every step happens at the same moment."""
    if mode != "lockstep":
        return True
    try:
        barrier.wait(timeout=0.5)
        return True
    except threading.BrokenBarrierError:
        return False


def worker(name, first, second, stop, barrier, mode, rng, stats):
    while not stop.is_set():
        if not sync(barrier, mode):               # start the attempt together
            return
        first.acquire()
        time.sleep(0.001)                         # hold the first lock briefly
        if not sync(barrier, mode):               # both now hold their FIRST lock
            first.release(); return
        got = second.acquire(blocking=False)      # try, but never block
        if not sync(barrier, mode):               # both have tried before anyone lets go
            if got: second.release()
            first.release(); return
        if got:
            stats[name]["done"] += 1              # got both: real work completed
            second.release(); first.release()
            if mode == "random":
                return                            # task finished its job
            continue
        first.release()                           # back off politely...
        stats[name]["retries"] += 1
        delay = 0.002 if mode == "lockstep" else rng.uniform(0.0, 0.01)
        time.sleep(delay)                         # ...and retry


def main():
    ap = argparse.ArgumentParser(description="Livelock demonstration")
    ap.add_argument("--mode", choices=["lockstep", "random"], default="lockstep")
    ap.add_argument("--duration", type=float, default=2.0)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    lock_a, lock_b = threading.Lock(), threading.Lock()
    stop, barrier = threading.Event(), threading.Barrier(2)
    stats = {"T1": {"retries": 0, "done": 0}, "T2": {"retries": 0, "done": 0}}
    rng1, rng2 = random.Random(args.seed), random.Random(args.seed + 99)
    t1 = threading.Thread(target=worker, args=("T1", lock_a, lock_b, stop, barrier, args.mode, rng1, stats))
    t2 = threading.Thread(target=worker, args=("T2", lock_b, lock_a, stop, barrier, args.mode, rng2, stats))
    t0 = time.perf_counter()
    t1.start(); t2.start()
    t1.join(timeout=args.duration); t2.join(timeout=max(0.0, args.duration - (time.perf_counter() - t0)))
    stop.set(); barrier.abort()
    t1.join(); t2.join()

    print(f"livelock_demo  mode={args.mode} duration={args.duration}s")
    for n in ("T1", "T2"):
        print(f"  {n}: retries = {stats[n]['retries']:5d}   completed critical sections = {stats[n]['done']}")
    total_done = stats["T1"]["done"] + stats["T2"]["done"]
    verdict = "LIVELOCK: both busy, no forward progress" if total_done == 0 else "progress made"
    print(f"  verdict: {verdict}")


if __name__ == "__main__":
    main()
