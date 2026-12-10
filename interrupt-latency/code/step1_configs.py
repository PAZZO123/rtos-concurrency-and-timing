"""
Run the three configurations (baseline, long top half, long bottom half) for RUN_SECONDS each,
log every occurrence to CSV, and print min / mean / max / p95 latency per source.

Run:  python step1_configs.py [seconds]
Output: output/occurrences_<n>.csv, output/configs.txt, output/configs.json
"""
import csv
import json
import os
import sys

import config as cfg
from sim import Simulator, summarise

secs = float(sys.argv[1]) if len(sys.argv) > 1 else cfg.RUN_SECONDS
os.makedirs("../output", exist_ok=True)
lines, results = [], {}
out = lambda s="": (print(s, flush=True), lines.append(s))

for n, (label, sources) in enumerate(cfg.CONFIGS.items(), 1):
    out(f"=== Configuration {n}: {label}, {secs:.0f} s ===")
    for s in sources:
        out(f"  {s['name']} priority {s['prio']}: period {s['period']} ms, top half {s['top']} ms, bottom half {s['bottom']} ms")
    sim = Simulator(sources, secs, cfg.SLICE)
    log = sim.run()
    summ = summarise(log, sources)
    results[label] = {"sources": sources, "summary": summ}
    out(f"  {'source':<7}{'n':>5} | {'response latency (ms)':^32} | {'interrupt latency (ms)':^23} | preempted")
    out(f"  {'':<7}{'':>5} | {'min':>6} {'mean':>7} {'p95':>7} {'max':>7}  | {'mean':>7} {'p95':>6} {'max':>6}  |")
    for s in sources:
        r, i = summ[s["name"]]["response"], summ[s["name"]]["interrupt"]
        out(f"  {s['name']:<7}{r['n']:>5} | {r['min']:>6.2f} {r['mean']:>7.2f} {r['p95']:>7.2f} {r['max']:>7.2f}  | "
            f"{i['mean']:>7.3f} {i['p95']:>6.3f} {i['max']:>6.3f}  | {summ[s['name']]['preempted_pct']:5.1f}%")
    with open(f"../output/occurrences_{n}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "seq", "t_assert_ms", "interrupt_latency_ms", "top_half_ms", "response_latency_ms", "preemptions", "os_pause"])
        for r in sorted(log, key=lambda r: r["t_assert"]):
            w.writerow([r["source"], r["seq"], f"{r['t_assert'] * 1000:.3f}", f"{r['interrupt_latency'] * 1000:.4f}",
                        f"{r['top_half'] * 1000:.4f}", f"{r['response_latency'] * 1000:.4f}", r["preemptions"], int(r["os_disturbed"])])
    dist = sum(summ[s["name"]]["os_disturbed"] for s in sources)
    out(f"  statistics exclude {dist} of {len(log)} occurrences that overlapped a host-OS pause "
        f"({len(sim.pauses)} pauses detected); raw values are in the CSV")
    out(f"  per-occurrence log: output/occurrences_{n}.csv ({len(log)} rows)\n")

json.dump(results, open("../output/configs.json", "w"), indent=1)
open("../output/configs.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("Saved ../output/configs.txt and configs.json")
