"""
Mini Project 3.1 - Steps 5-6: queue_sim.py
A bounded queue.Queue acts as an RTOS message queue (Section 3.4): put() blocks
the producer when the queue is full, get() blocks the consumer when it is empty.
Each item carries its send timestamp so the consumer can compute latency
(send -> receipt), echoing the response-latency discussion of Section 3.5.

Usage:  python queue_sim.py [--maxsize 5] [--items 20] [--producer-period 0.002]
                            [--consumer-delay 0.0]
"""
import argparse
import queue
import statistics
import threading
import time


def producer_task(q, n_items, period, stats):
    for seq in range(n_items):
        if q.full():
            stats["blocked_puts"] += 1          # this put() is about to block
        t_block = time.perf_counter()
        q.put((seq, time.perf_counter()))       # blocks automatically while full
        stats["blocked_time"] += time.perf_counter() - t_block
        time.sleep(period)                      # producer's own release period
    q.put(None)                                 # sentinel: no more data


def consumer_task(q, delay, latencies):
    while True:
        item = q.get()
        if item is None:
            break
        seq, sent = item
        latencies.append((time.perf_counter() - sent) * 1000.0)  # ms
        if delay:
            time.sleep(delay)                   # simulated processing time


def run(maxsize, items, period, delay):
    q = queue.Queue(maxsize=maxsize)
    latencies, stats = [], {"blocked_puts": 0, "blocked_time": 0.0}
    p = threading.Thread(target=producer_task, args=(q, items, period, stats))
    c = threading.Thread(target=consumer_task, args=(q, delay, latencies))
    c.start(); p.start(); p.join(); c.join()
    return latencies, stats


def main():
    ap = argparse.ArgumentParser(description="Bounded message-queue latency")
    ap.add_argument("--maxsize", type=int, default=5)
    ap.add_argument("--items", type=int, default=20)
    ap.add_argument("--producer-period", type=float, default=0.002)
    ap.add_argument("--consumer-delay", type=float, default=0.0)
    args = ap.parse_args()

    lat, st = run(args.maxsize, args.items, args.producer_period, args.consumer_delay)
    print(f"queue_sim  maxsize={args.maxsize} items={args.items} producer_period={args.producer_period*1000:.1f} ms "
          f"consumer_delay={args.consumer_delay*1000:.1f} ms")
    print(f"  latency min/avg/max = {min(lat):.3f} / {statistics.mean(lat):.3f} / {max(lat):.3f} ms")
    print(f"  producer blocked    = {st['blocked_puts']} of {args.items} puts, {st['blocked_time']*1000:.1f} ms total")


if __name__ == "__main__":
    main()
