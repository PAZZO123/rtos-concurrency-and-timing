"""
Mini Project 3.1 - Step 1-3: race_demo.py
Reproduces the lost-update race condition of Unit 3, Section 3.8.

Each thread stands for one RTOS task. All tasks increment one shared counter
using a NON-atomic read -> (sleep) -> write sequence and NO lock, so two tasks
can read the same old value and one increment is lost.

Usage:  python race_demo.py [--threads 5] [--iterations 1000]
"""
import argparse
import threading
import time

shared_counter = 0  # shared state, deliberately unprotected


def increment_unsafe(iterations):
    """Read the counter, wait a moment (widens the interleaving window), write back +1."""
    global shared_counter
    for _ in range(iterations):
        value = shared_counter       # 1. read
        time.sleep(0.0001)           # 2. another task may run here and read the same value
        shared_counter = value + 1   # 3. write back (may overwrite someone else's update)


def main():
    ap = argparse.ArgumentParser(description="Race-condition demo (no lock)")
    ap.add_argument("--threads", type=int, default=5)
    ap.add_argument("--iterations", type=int, default=1000)
    args = ap.parse_args()

    global shared_counter
    shared_counter = 0
    expected = args.threads * args.iterations

    tasks = [threading.Thread(target=increment_unsafe, args=(args.iterations,), name=f"Task{i}")
             for i in range(args.threads)]
    start = time.perf_counter()
    for t in tasks:
        t.start()
    for t in tasks:
        t.join()
    elapsed = time.perf_counter() - start

    lost = expected - shared_counter
    print(f"race_demo  threads={args.threads} iterations={args.iterations}")
    print(f"  final shared_counter = {shared_counter}")
    print(f"  expected             = {expected}")
    print(f"  lost updates         = {lost} ({100 * lost / expected:.1f}%)")
    print(f"  elapsed              = {elapsed:.2f} s")


if __name__ == "__main__":
    main()
