"""
Mini Project 3.1 - Step 9: timing_overhead.py
Measures 'dispatch latency': the time from just before starting a thread whose
only job is to set a threading.Event, until event.wait() returns in the main
thread. It is an analogy for context-switch / interrupt-response latency
(Sections 3.2 and 3.5). The MAXIMUM is reported as the worst-case observed
dispatch latency, because real-time design reasons about the worst case.

Usage:  python timing_overhead.py [--iterations 200]
"""
import argparse
import statistics
import threading
import time


def main():
    ap = argparse.ArgumentParser(description="Thread dispatch latency")
    ap.add_argument("--iterations", type=int, default=200)
    args = ap.parse_args()

    samples = []
    for _ in range(args.iterations):
        ev = threading.Event()
        t0 = time.perf_counter()
        threading.Thread(target=ev.set).start()
        ev.wait()
        samples.append((time.perf_counter() - t0) * 1e6)  # microseconds

    s = sorted(samples)
    p95 = s[int(0.95 * (len(s) - 1))]
    print(f"timing_overhead  iterations={args.iterations}")
    print(f"  min  = {s[0]:8.1f} us")
    print(f"  mean = {statistics.mean(s):8.1f} us")
    print(f"  p95  = {p95:8.1f} us")
    print(f"  max  = {s[-1]:8.1f} us   <- worst-case observed dispatch latency")
    print(f"  max/mean ratio = {s[-1] / statistics.mean(s):.1f}x")


if __name__ == "__main__":
    main()
