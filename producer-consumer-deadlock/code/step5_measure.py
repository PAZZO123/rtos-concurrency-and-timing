"""
Step 5: instrument the CORRECTED version and measure, per item:
  * producer wait for buffer SPACE   (buffer full)
  * consumer wait for an ITEM        (buffer empty)
  * total blocking time per item     (waiting for buffer_lock + the waits above)
and the overall THROUGHPUT (items per second).

5 runs at the default capacity; the per-item values of the first run are saved as CSV.

Run:  python step5_measure.py
"""
import csv
import os
import statistics as stats_

import config as cfg
import fixed
from common import make_watchdog, run

lines = []


def out(s=""):
    print(s)
    lines.append(s)


def summary(xs):
    ms = sorted(x * 1000 for x in xs)
    p95 = ms[int(0.95 * (len(ms) - 1))]
    return f"mean {stats_.mean(ms):6.3f}  median {stats_.median(ms):6.3f}  p95 {p95:6.3f}  max {ms[-1]:6.2f} ms"


def waited(xs, thr=1e-4):
    return 100 * sum(x > thr for x in xs) / len(xs)


out(f"Corrected version, capacity {cfg.BUFFER_CAPACITY}, {cfg.PRODUCERS}+{cfg.CONSUMERS} tasks, {cfg.TOTAL_ITEMS} items, "
    f"work per item {cfg.PRODUCE_TIME[1] * 1000:.1f} ms max\n")
runs = []
for k in range(5):
    r = run(fixed, cfg.BUFFER_CAPACITY, cfg.PRODUCERS, cfg.CONSUMERS, cfg.TOTAL_ITEMS, cfg.SEED + k, time_limit=30.0,
            watchdog=make_watchdog(cfg.WATCHDOG_PERIOD, cfg.WATCHDOG_STALL, out))
    s = r["stats"]
    assert r["finished"] and s["produced"] == s["consumed"] == cfg.TOTAL_ITEMS
    runs.append((r["elapsed"], s))
    out(f"run {k + 1}: {r['elapsed']:.3f} s -> throughput {cfg.TOTAL_ITEMS / r['elapsed']:,.0f} items/s")

el, s = runs[0]
out("\nPer item, run 1 (3,000 items each side):")
out(f"  producer wait for space   {summary(s['space_waits'])}   items that waited: {waited(s['space_waits']):4.1f}%")
out(f"  consumer wait for an item {summary(s['item_waits'])}   items that waited: {waited(s['item_waits']):4.1f}%")
out(f"  producer total blocking   {summary(s['producer_blocks'])}")
out(f"  consumer total blocking   {summary(s['consumer_blocks'])}")
tp = [cfg.TOTAL_ITEMS / e for e, _ in runs]
out(f"\nThroughput over 5 runs: mean {stats_.mean(tp):,.0f} items/s (range {min(tp):,.0f}-{max(tp):,.0f})")
out("('waited' = blocked longer than 0.1 ms)")

os.makedirs("../output", exist_ok=True)
with open("../output/step5_per_item.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "producer_space_wait_ms", "producer_block_ms", "consumer_item_wait_ms", "consumer_block_ms"])
    for i in range(cfg.TOTAL_ITEMS):
        w.writerow([i + 1, f"{s['space_waits'][i] * 1000:.4f}", f"{s['producer_blocks'][i] * 1000:.4f}",
                    f"{s['item_waits'][i] * 1000:.4f}", f"{s['consumer_blocks'][i] * 1000:.4f}"])
with open("../output/step5_measure.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
import json
import platform
json.dump({"throughput_mean": stats_.mean(tp), "throughput_min": min(tp), "throughput_max": max(tp),
           "space_wait_mean_ms": 1000 * stats_.mean(s["space_waits"]), "item_wait_mean_ms": 1000 * stats_.mean(s["item_waits"]),
           "space_waited_pct": waited(s["space_waits"]), "item_waited_pct": waited(s["item_waits"]),
           "python": platform.python_version(), "platform": platform.platform(terse=True), "cpu": platform.processor()},
          open("../output/step5_summary.json", "w"), indent=1)
print("\nSaved ../output/step5_measure.txt, ../output/step5_per_item.csv and step5_summary.json")
