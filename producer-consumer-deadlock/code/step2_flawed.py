"""
Step 2: run the FLAWED version (producers buffer -> stats, consumers stats -> buffer).

No watchdog yet: each run simply gets a time limit. A healthy run moves all 3,000 items
in well under a second; if the counters stop growing and the threads are still alive at
the limit, the run is stuck. Step 3 adds the watchdog that detects this by itself and
explains who is waiting for what.

Run:  python step2_flawed.py
"""
import config as cfg
import flawed
from common import run

print("Lock order in the flawed version:")
for role, order in flawed.ORDER.items():
    print(f"  {role:<9} {order}")
print(f"\n{cfg.PRODUCERS} producers, {cfg.CONSUMERS} consumers, capacity {cfg.BUFFER_CAPACITY}, "
      f"{cfg.TOTAL_ITEMS} items; time limit 5 s per run\n")

stuck = 0
for k in range(5):
    r = run(flawed, cfg.BUFFER_CAPACITY, cfg.PRODUCERS, cfg.CONSUMERS, cfg.TOTAL_ITEMS, cfg.SEED + k, time_limit=5.0)
    s = r["stats"]
    alive = sum(t.is_alive() for t in r["threads"])
    if r["finished"]:
        print(f"run {k + 1}: finished in {r['elapsed']:.2f} s  (produced {s['produced']}, consumed {s['consumed']})")
    else:
        import time
        time.sleep(0.5)                                   # look again: is anything still moving?
        later = r["state"].stats["produced"]
        stuck += 1
        print(f"run {k + 1}: STUCK after {r['elapsed']:.1f} s  produced {s['produced']} of {cfg.TOTAL_ITEMS}, "
              f"consumed {s['consumed']}, {alive} of 6 threads alive; "
              f"{'no' if later == s['produced'] else str(later - s['produced'])} new items 0.5 s later")
print(f"\n{stuck} of 5 runs never finished: the flawed lock order can freeze the system.")
