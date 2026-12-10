"""
Timeline of a representative window: which context the CPU runs, slice by slice, for the
baseline and for the long-top-half configuration. Shows top halves preempting a bottom half
and the bottom half resuming (re-queued remainder).

Picks, in each run, the first S3 occurrence that was preempted at least once and did not
overlap a host-OS pause, and draws 1 ms before its assertion to 2 ms after it finished.

Run:  python step3_timeline.py
Output: output/figures/timeline.png, output/timeline.txt
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as cfg
from sim import Simulator

COL = {"S1": "#D64541", "S2": "#F28C18", "S3": "#17A2C4"}
ROWS = ["S1 top", "S2 top", "S3 top", "S1 bottom", "S2 bottom", "S3 bottom"]
lines = []
out = lambda s="": (print(s), lines.append(s))
fig, axes = plt.subplots(2, 1, figsize=(13, 7.5))
for ax, (label, src) in zip(axes, [("baseline (short top halves)", cfg.BASELINE), ("S1 long top half (3 ms)", cfg.LONG_TOP)]):
    sim = Simulator(src, 6.0, cfg.SLICE, keep_segments=True)
    log = sim.run()
    log_sorted = sorted(log, key=lambda r: r["t_assert"])
    # prefer a clean, preempted S3 occurrence; fall back step by step so a noisy run never crashes
    pick = None
    for cond in (lambda r: r["source"] == "S3" and r["preemptions"] >= 1 and not r["os_disturbed"],
                 lambda r: r["source"] == "S2" and r["preemptions"] >= 1 and not r["os_disturbed"],
                 lambda r: r["source"] != "S1" and r["preemptions"] >= 1,
                 lambda r: r["source"] == "S3"):
        pick = next((r for r in log_sorted if r["t_assert"] > 0.2 and cond(r)), None)
        if pick:
            break
    lo, hi = pick["t_assert"] - 0.001, pick["finish"] + 0.002
    who = pick["source"]
    out(f"{label}: {who} occurrence {pick['seq']} asserted at {1000 * pick['t_assert']:.2f} ms, interrupt latency "
        f"{1000 * pick['interrupt_latency']:.2f} ms, response {1000 * pick['response_latency']:.2f} ms, preempted {pick['preemptions']}x")
    for kind, name, a, b in sim.segments:
        if b < lo or a > hi:
            continue
        y = ROWS.index(f"{name} {kind}")
        ax.broken_barh([(1000 * (a - lo), 1000 * (b - a))], (y - 0.35, 0.7), facecolors=COL[name], alpha=1 if kind == "top" else 0.75)
    for r in log:
        if lo <= r["t_assert"] <= hi:
            ax.plot(1000 * (r["t_assert"] - lo), ROWS.index(f"{r['source']} top") + 0.45, marker="v", color=COL[r["source"]], ms=8)
    ax.axvline(1000 * (pick["finish"] - lo), color="#0B1F3D", ls="--", lw=1.2)
    ax.text(1000 * (pick["finish"] - lo) + 0.1, 5.45, f"{who} done", color="#0B1F3D", fontweight="bold", va="center")
    ax.set_yticks(range(len(ROWS))); ax.set_yticklabels(ROWS); ax.set_ylim(-0.6, 5.8); ax.invert_yaxis()
    ax.set_xlim(0, 1000 * (hi - lo)); ax.set_xlabel("time in window (ms)   ▼ = interrupt asserted")
    ax.set_title(f"{label}: {who} response {1000 * pick['response_latency']:.1f} ms, preempted {pick['preemptions']}x; "
                 f"{who} interrupt latency {1000 * pick['interrupt_latency']:.2f} ms", loc="left", fontweight="bold", color="#0B1F3D")
    ax.grid(axis="x", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("Timeline: top halves (rows 1–3) always preempt bottom halves (rows 4–6); bottom halves run by priority",
             fontsize=12, fontweight="bold", color="#0B1F3D")
fig.tight_layout(rect=(0, 0, 1, 0.95))
os.makedirs("../output/figures", exist_ok=True)
fig.savefig("../output/figures/timeline.png", dpi=130)
open("../output/timeline.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("Saved ../output/figures/timeline.png")
