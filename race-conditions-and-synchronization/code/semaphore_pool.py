"""
Mini Project 3.1 - Steps 7-8: semaphore_pool.py
threading.Semaphore(N) models a counting semaphore guarding N fixed-size
resource blocks (Sections 3.4 and 3.6). Eight tasks each acquire a block, hold
it for a short random time, then release it. We record each task's wait time
and the maximum number of blocks ever held at once (must never exceed N).

Usage:  python semaphore_pool.py [--count 3] [--tasks 8] [--seed 1]
"""
import argparse
import random
import threading
import time


def task(i, sem, hold, waits, in_use, peak, guard, t0):
    t_req = time.perf_counter()
    sem.acquire()                                  # blocks while all N blocks are taken
    waited = time.perf_counter() - t_req
    with guard:                                    # bookkeeping only
        in_use[0] += 1
        peak[0] = max(peak[0], in_use[0])
    time.sleep(hold)                               # use the resource block
    with guard:
        in_use[0] -= 1
    sem.release()
    waits[i] = waited * 1000.0


def main():
    ap = argparse.ArgumentParser(description="Counting-semaphore resource pool")
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--tasks", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    holds = [rng.uniform(0.05, 0.15) for _ in range(args.tasks)]  # 50-150 ms each
    sem = threading.Semaphore(args.count)
    waits, in_use, peak, guard = [0.0] * args.tasks, [0], [0], threading.Lock()
    t0 = time.perf_counter()
    ts = [threading.Thread(target=task, args=(i, sem, holds[i], waits, in_use, peak, guard, t0)) for i in range(args.tasks)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    total = time.perf_counter() - t0

    immediate = sum(1 for w in waits if w < 5.0)   # < 5 ms counts as "no wait"
    print(f"semaphore_pool  count={args.count} tasks={args.tasks} seed={args.seed}")
    for i, w in enumerate(waits):
        print(f"  task {i}: hold {holds[i]*1000:6.1f} ms  waited {w:7.1f} ms")
    print(f"  max holders at once = {peak[0]} (limit {args.count})")
    print(f"  tasks with no wait  = {immediate}, tasks that waited = {args.tasks - immediate}")
    print(f"  mean wait = {sum(waits)/len(waits):.1f} ms, total run = {total*1000:.0f} ms")


if __name__ == "__main__":
    main()
