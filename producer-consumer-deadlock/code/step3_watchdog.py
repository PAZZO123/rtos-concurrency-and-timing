"""
Step 3: run the flawed version under load WITH the watchdog, and capture the evidence:
the watchdog message, the lock-wait snapshot, the wait-for cycle and the blocked lines.

Three runs; everything printed is also saved to output/step3_deadlock_evidence.txt.

Run:  python step3_watchdog.py
"""
import os

import config as cfg
import flawed
from common import make_watchdog, run

lines = []


def out(s=""):
    print(s)
    lines.append(s)


out(f"Flawed version: {cfg.PRODUCERS} producers, {cfg.CONSUMERS} consumers, capacity {cfg.BUFFER_CAPACITY}, "
    f"{cfg.TOTAL_ITEMS} items; watchdog checks every {cfg.WATCHDOG_PERIOD} s, alarm after {cfg.WATCHDOG_STALL} s of no progress\n")
caught = []
for k in range(3):
    out(f"=== Run {k + 1} ===")
    wd = make_watchdog(cfg.WATCHDOG_PERIOD, cfg.WATCHDOG_STALL, out)
    r = run(flawed, cfg.BUFFER_CAPACITY, cfg.PRODUCERS, cfg.CONSUMERS, cfg.TOTAL_ITEMS, cfg.SEED + 10 + k,
            time_limit=30.0, watchdog=wd)
    if r["finished"]:
        out(f"finished normally in {r['elapsed']:.2f} s (no deadlock this time)\n")
    else:
        caught.append(r["elapsed"])
        out(f"run ended by the watchdog after {r['elapsed']:.2f} s, {r['stats']['produced']} items produced\n")
out(f"Watchdog caught a deadlock in {len(caught)} of 3 runs, each within {max(caught):.1f} s." if caught else "No deadlock in 3 runs.")
os.makedirs("../output", exist_ok=True)
with open("../output/step3_deadlock_evidence.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
import json
json.dump({"runs": 3, "caught": len(caught), "detect_s": [round(c, 2) for c in caught]},
          open("../output/step3_summary.json", "w"), indent=1)
print("\nSaved ../output/step3_deadlock_evidence.txt and step3_summary.json")
