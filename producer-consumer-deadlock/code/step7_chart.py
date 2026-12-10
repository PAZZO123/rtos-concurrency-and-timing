"""
Step 7: chart and table of throughput and blocking time against buffer capacity
(from step 6), and the point of diminishing returns.

Diminishing-returns rule used here: the smallest capacity that already removes at least
80% of all the blocking that the largest buffer removes (blocking = producer + consumer
mean blocking per item). Beyond it, extra slots buy little.

Run:  python step7_chart.py        (needs output/step6_sweep.json from step 6)
Output: output/figures/throughput_vs_capacity.png, output/step7_summary.txt/.json
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = json.load(open("../output/step6_sweep.json"))
cap = [r["capacity"] for r in rows]
tp = [r["throughput"] for r in rows]
lo = [r["throughput"] - r["throughput_min"] for r in rows]
hi = [r["throughput_max"] - r["throughput"] for r in rows]
pb = [r["producer_block_ms"] for r in rows]
cb = [r["consumer_block_ms"] for r in rows]
tot = [a + b for a, b in zip(pb, cb)]
full = [r["producers_waited_pct"] for r in rows]
empty = [r["consumers_waited_pct"] for r in rows]

gain = tot[0] - tot[-1]
knee = next(r["capacity"] for r, t in zip(rows, tot) if tot[0] - t >= 0.8 * gain)

lines = []
out = lambda s="": (print(s), lines.append(s))
out(f"{'capacity':>8} {'throughput /s':>14} {'blocking (prod+cons) ms':>24} {'share of max reduction':>23} {'waited (full / empty)':>22}")
for c, t, b, f, e in zip(cap, tp, tot, full, empty):
    share = 100 * (tot[0] - b) / gain if gain else 0
    out(f"{c:>8} {t:>14,.0f} {b:>24.3f} {share:>22.0f}% {f:>11.1f}% / {e:.1f}%")
out(f"\nPoint of diminishing returns: capacity {knee} (first capacity with >= 80% of the total blocking reduction).")
out(f"Throughput, capacity 1 -> {cap[-1]}: {tp[0]:,.0f} -> {tp[-1]:,.0f} items/s ({100 * (tp[-1] / tp[0] - 1):+.1f}%); "
    f"blocking {tot[0]:.3f} -> {tot[-1]:.3f} ms ({tot[0] / tot[-1]:.1f}x less).")

NAVY, ORANGE, CYAN, RED, GREEN = "#0B1F3D", "#F28C18", "#17A2C4", "#D64541", "#2E9E6A"
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.2))
a1.errorbar(cap, tp, yerr=[lo, hi], color=NAVY, marker="o", lw=2.5, capsize=5, label="mean of 5 runs (bars: min-max)")
a1.set_xscale("log"); a1.set_xticks(cap); a1.set_xticklabels(cap)
a1.set_ylim(0, max(r["throughput_max"] for r in rows) * 1.15)
a1.set_xlabel("buffer capacity (slots, log scale)"); a1.set_ylabel("throughput (items per second)")
a1.set_title(f"Throughput: {100 * (tp[-1] / tp[0] - 1):+.0f}% from 1 to {cap[-1]} slots", loc="left", fontweight="bold", color=NAVY)
a1.legend(frameon=False, loc="lower right"); a1.grid(alpha=0.3)
a2.plot(cap, pb, color=ORANGE, marker="o", lw=2.5, label="producer blocking per item")
a2.plot(cap, cb, color=CYAN, marker="s", lw=2.5, label="consumer blocking per item")
a2.axvline(knee, color=RED, ls="--", lw=1.5)
a2.text(knee * 1.08, max(cb) * 0.92, f"diminishing returns\nfrom {knee} slots", color=RED, fontweight="bold")
a2.set_xscale("log"); a2.set_xticks(cap); a2.set_xticklabels(cap)
a2.set_xlabel("buffer capacity (slots, log scale)"); a2.set_ylabel("mean blocking time per item (ms)")
a2.set_ylim(0, max(cb) * 1.1)
a2.set_title(f"Blocking falls {tot[0] / tot[-1]:.0f}x, most of it by {knee} slots", loc="left", fontweight="bold", color=NAVY)
a2.legend(frameon=False); a2.grid(alpha=0.3)
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.suptitle("Step 7: corrected producer-consumer system, 3 + 3 tasks, 3,000 items per run",
             fontsize=13, fontweight="bold", color=NAVY)
fig.tight_layout(rect=(0, 0, 1, 0.94))
os.makedirs("../output/figures", exist_ok=True)
fig.savefig("../output/figures/throughput_vs_capacity.png", dpi=130)
with open("../output/step7_summary.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
json.dump({"knee": knee, "tp_gain_pct": 100 * (tp[-1] / tp[0] - 1), "block_ratio": tot[0] / tot[-1]},
          open("../output/step7_summary.json", "w"), indent=1)
print("\nSaved ../output/figures/throughput_vs_capacity.png and ../output/step7_summary.txt/.json")
