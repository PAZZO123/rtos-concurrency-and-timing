"""
Sweep the HIGHEST-priority source's period (S1 fires more and more often) and watch the
LOWEST-priority source (S3): its worst-case and 95th-percentile response latency, and its
interrupt latency. Done for the baseline and for the long-top-half configuration.

Run:  python step2_period_sweep.py [seconds_per_run]
Output: output/sweep.txt, output/sweep.json, output/figures/period_sweep.png
"""
import copy
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as cfg
from sim import Simulator, summarise

plot_only = "--plot-only" in sys.argv          # redraw the chart from output/sweep.json without re-running
args = [a for a in sys.argv[1:] if not a.startswith("--")]
secs = float(args[0]) if args else cfg.SWEEP_SECONDS
lines, res = [], {}
out = lambda s="": (print(s, flush=True), lines.append(s))
if plot_only:
    res = json.load(open("../output/sweep.json"))
for label, base in ([] if plot_only else [("baseline", cfg.BASELINE), ("long top half", cfg.LONG_TOP)]):
    out(f"=== {label}: S1 period swept, {secs:.0f} s per run ===")
    out(f"{'S1 period':>10} {'S1 load':>8} {'total load':>11} | {'S3 response (ms)':^24} | {'S3 interrupt latency (ms)':^26} | excluded")
    out(f"{'':>10} {'':>8} {'':>11} | {'mean':>7} {'p95':>7} {'max':>7} | {'mean':>7} {'p95':>7} {'max':>8} |")
    res[label] = []
    for per in cfg.SWEEP_PERIODS:
        src = copy.deepcopy(base)
        src[0]["period"] = per
        load1 = (src[0]["top"] + src[0]["bottom"]) / per
        load = sum((s["top"] + s["bottom"]) / s["period"] for s in src)
        sim = Simulator(src, secs, cfg.SLICE)
        log = sim.run()
        sm = summarise(log, src)["S3"]
        r, i = sm["response"], sm["interrupt"]
        res[label].append({"period": per, "s1_load": load1, "load": load, "resp": r, "irq": i, "excluded": sm["os_disturbed"]})
        out(f"{per:>8.0f} ms {100 * load1:>7.0f}% {100 * load:>10.0f}% | {r['mean']:>7.2f} {r['p95']:>7.2f} {r['max']:>7.2f} | "
            f"{i['mean']:>7.3f} {i['p95']:>7.3f} {i['max']:>8.3f} | {sm['os_disturbed']}")
    out()

NAVY, ORANGE, RED = "#0B1F3D", "#F28C18", "#D64541"
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5))
for label, col, mk in [("baseline", NAVY, "o"), ("long top half", RED, "s")]:
    d = res[label]
    x = [r["period"] for r in d]
    a1.plot(x, [r["resp"]["max"] for r in d], color=col, marker=mk, lw=2.5, label=f"{label}: worst case")
    a1.plot(x, [r["resp"]["p95"] for r in d], color=col, marker=mk, lw=1.2, ls="--", label=f"{label}: 95th percentile")
    a2.plot(x, [r["irq"]["max"] for r in d], color=col, marker=mk, lw=2.5, label=f"{label}: worst case")
    a2.plot(x, [r["irq"]["mean"] for r in d], color=col, marker=mk, lw=1.2, ls="--", label=f"{label}: mean")
a1.set_yscale("log")
over = [r for r in res["long top half"] if r["load"] > 1]
for r in over:
    a1.annotate(f"total load {100 * r['load']:.0f}% > 100%:\nqueue grows without bound", (r["period"], r["resp"]["max"]),
                xytext=(-170, -10), textcoords="offset points", color=RED, fontsize=9, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED))
for a, t, yl in [(a1, "S3 (lowest priority): response latency", "response latency (ms, log scale)"),
                 (a2, "S3 (lowest priority): interrupt latency", "interrupt latency (ms)")]:
    a.invert_xaxis(); a.set_xticks(cfg.SWEEP_PERIODS)
    a.set_xlabel("S1 (highest priority) period, ms  ->  S1 fires more often")
    a.set_ylabel(yl); a.set_title(t, loc="left", fontweight="bold", color=NAVY)
    a.grid(alpha=0.3); a.legend(frameon=False, fontsize=9)
    a.spines[["top", "right"]].set_visible(False)
fig.suptitle("Period sweep: more high-priority interrupt work delays everything beneath it", fontsize=13, fontweight="bold", color=NAVY)
fig.tight_layout(rect=(0, 0, 1, 0.94))
os.makedirs("../output/figures", exist_ok=True)
fig.savefig("../output/figures/period_sweep.png", dpi=130)
if not plot_only:
    json.dump(res, open("../output/sweep.json", "w"), indent=1)
    open("../output/sweep.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("Saved ../output/sweep.txt, sweep.json and figures/period_sweep.png")
