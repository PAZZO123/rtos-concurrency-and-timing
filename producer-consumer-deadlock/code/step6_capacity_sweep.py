"""
Step 6: run the CORRECTED version at several buffer capacities, with the same task counts
and the same number of items, and record throughput and blocking time at each.

Capacities 1, 2, 5, 10, 25 (the brief's examples) plus 50; 5 runs per capacity with
different seeds, reported as the mean (and min-max of throughput). Results are saved to
output/step6_sweep.csv and output/step6_sweep.json for step 7.

Run:  python step6_capacity_sweep.py [runs_per_capacity]
"""
import csv
import json
import os
import statistics as S
import sys

import config as cfg
import fixed
from common import make_watchdog, run

CAPACITIES = [1, 2, 5, 10, 25, 50]
REPEATS = int(sys.argv[1]) if len(sys.argv) > 1 else 5
lines = []


def out(s=""):
    print(s)
    lines.append(s)


def ms(xs):
    return 1000 * S.mean(xs)


out(f"Corrected version, {cfg.PRODUCERS} producers + {cfg.CONSUMERS} consumers, {cfg.TOTAL_ITEMS} items per run, "
    f"{REPEATS} runs per capacity\n")
out(f"{'capacity':>8} {'throughput':>12} {'(min-max)':>13} {'prod block':>11} {'cons block':>11} "
    f"{'space wait':>11} {'item wait':>10} {'full %':>7} {'empty %':>8}")
rows = []
for cap in CAPACITIES:
    tp, pb, cb, sw, iw, fw, ew = [], [], [], [], [], [], []
    for k in range(REPEATS):
        r = run(fixed, cap, cfg.PRODUCERS, cfg.CONSUMERS, cfg.TOTAL_ITEMS, cfg.SEED + 500 + k, time_limit=60.0,
                watchdog=make_watchdog(cfg.WATCHDOG_PERIOD, cfg.WATCHDOG_STALL, out))
        s = r["stats"]
        assert r["finished"] and s["produced"] == s["consumed"] == cfg.TOTAL_ITEMS, f"capacity {cap} run {k} failed"
        tp.append(cfg.TOTAL_ITEMS / r["elapsed"])
        pb.append(ms(s["producer_blocks"])); cb.append(ms(s["consumer_blocks"]))
        sw.append(ms(s["space_waits"])); iw.append(ms(s["item_waits"]))
        fw.append(100 * sum(x > 1e-4 for x in s["space_waits"]) / cfg.TOTAL_ITEMS)
        ew.append(100 * sum(x > 1e-4 for x in s["item_waits"]) / cfg.TOTAL_ITEMS)
    row = {"capacity": cap, "throughput": S.mean(tp), "throughput_min": min(tp), "throughput_max": max(tp),
           "producer_block_ms": S.mean(pb), "consumer_block_ms": S.mean(cb), "space_wait_ms": S.mean(sw),
           "item_wait_ms": S.mean(iw), "producers_waited_pct": S.mean(fw), "consumers_waited_pct": S.mean(ew)}
    rows.append(row)
    out(f"{cap:>8} {row['throughput']:>8,.0f} /s {row['throughput_min']:>6,.0f}-{row['throughput_max']:<6,.0f} "
        f"{row['producer_block_ms']:>8.3f} ms {row['consumer_block_ms']:>8.3f} ms {row['space_wait_ms']:>8.3f} ms "
        f"{row['item_wait_ms']:>7.3f} ms {row['producers_waited_pct']:>6.1f} {row['consumers_waited_pct']:>7.1f}")

out("\nblock = time from asking for buffer_lock until the item is in/out (mean per item)")
out("space wait / item wait = time blocked because the buffer was full / empty; full % / empty % = items that had to wait (> 0.1 ms)")
base = rows[0]["throughput"]
for r in rows[1:]:
    out(f"capacity {r['capacity']:>2}: throughput {100 * (r['throughput'] / base - 1):+5.1f}% vs capacity 1")

os.makedirs("../output", exist_ok=True)
with open("../output/step6_sweep.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open("../output/step6_sweep.json", "w") as f:
    json.dump(rows, f, indent=1)
with open("../output/step6_sweep.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\nSaved ../output/step6_sweep.csv, .json and .txt")
