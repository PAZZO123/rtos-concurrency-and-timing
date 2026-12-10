"""
Mini Project 3.1 - Step 4: race_fixed.py
Same workload as race_demo.py, but the read-modify-write critical section is
protected by threading.Lock, which behaves like an RTOS mutex (Section 3.4).

Usage:  python race_fixed.py [--threads 5] [--iterations 1000]
"""
import argparse
import threading
import time

shared_counter = 0
counter_lock = threading.Lock()  # mutex-like lock guarding shared_counter


def increment_safe(iterations):
    global shared_counter
    for _ in range(iterations):
        with counter_lock:               # only one task at a time in the critical section
            value = shared_counter
            time.sleep(0.0001)           # same delay as race_demo, now harmless
            shared_counter = value + 1


def main():
    ap = argparse.ArgumentParser(description="Race condition fixed with a lock")
    ap.add_argument("--threads", type=int, default=5)
    ap.add_argument("--iterations", type=int, default=1000)
    args = ap.parse_args()

    global shared_counter
    shared_counter = 0
    expected = args.threads * args.iterations

    tasks = [threading.Thread(target=increment_safe, args=(args.iterations,)) for _ in range(args.threads)]
    start = time.perf_counter()
    for t in tasks:
        t.start()
    for t in tasks:
        t.join()
    elapsed = time.perf_counter() - start

    print(f"race_fixed  threads={args.threads} iterations={args.iterations}")
    print(f"  final shared_counter = {shared_counter}")
    print(f"  expected             = {expected}")
    print(f"  correct              = {shared_counter == expected}")
    print(f"  elapsed              = {elapsed:.2f} s")


if __name__ == "__main__":
    main()
