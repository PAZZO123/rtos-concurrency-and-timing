"""
Step 4: run the CORRECTED version (every task: buffer_lock -> stats_lock) under the same
load, with the same watchdog, and confirm it never triggers.

  * the same 3 seeds that deadlocked in step 3
  * then 20 more runs with new seeds

Run:  python step4_fixed.py
"""
import os

import config as cfg
import fixed
from common import make_watchdog, run

lines = []


def out(s=""):
    print(s)
    lines.append(s)


out("Lock order in the corrected version:")
for role, order in fixed.ORDER.items():
    out(f"  {role:<9} {order}")
out(f"\n{cfg.PRODUCERS} producers, {cfg.CONSUMERS} consumers, capacity {cfg.BUFFER_CAPACITY}, {cfg.TOTAL_ITEMS} items, "
    f"watchdog alarm after {cfg.WATCHDOG_STALL} s of no progress\n")

ok, alarms, times = 0, 0, []
seeds = [cfg.SEED + 10 + k for k in range(3)] + [cfg.SEED + 1000 + k for k in range(20)]
for n, seed in enumerate(seeds, 1):
    fired = []
    wd = make_watchdog(cfg.WATCHDOG_PERIOD, cfg.WATCHDOG_STALL, lambda s: fired.append(s))
    r = run(fixed, cfg.BUFFER_CAPACITY, cfg.PRODUCERS, cfg.CONSUMERS, cfg.TOTAL_ITEMS, seed, time_limit=30.0, watchdog=wd)
    s = r["stats"]
    good = r["finished"] and s["produced"] == s["consumed"] == cfg.TOTAL_ITEMS and not fired
    ok += good
    alarms += bool(fired)
    times.append(r["elapsed"])
    if n <= 3 or not good:
        tag = "same seed as step 3 run " + str(n) if n <= 3 else f"seed {seed}"
        out(f"run {n:>2} ({tag}): {'finished' if r['finished'] else 'NOT finished'} in {r['elapsed']:.2f} s, "
            f"produced {s['produced']}, consumed {s['consumed']}, watchdog {'FIRED' if fired else 'silent'}")
        for f in fired:
            out("    " + f)
out(f"runs 4-23: {sum(1 for t in times[3:])} more runs with new seeds")
out(f"\n{ok} of {len(seeds)} runs moved all {cfg.TOTAL_ITEMS} items; watchdog fired {alarms} times; "
    f"run time {min(times):.2f}-{max(times):.2f} s")
os.makedirs("../output", exist_ok=True)
with open("../output/step4_fixed.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
import json
json.dump({"runs": len(seeds), "ok": ok, "alarms": alarms, "t_min": min(times), "t_max": max(times)},
          open("../output/step4_summary.json", "w"), indent=1)
print("\nSaved ../output/step4_fixed.txt and step4_summary.json")
