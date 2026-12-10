"""
Mini Project 3.1 - run_all.py
Runs every procedure step and lab task, saves the raw console output of each run
to ../output/*.txt, collects the key numbers in ../output/results.json and draws
the charts in ../output/figures/. (Charts use matplotlib; the five simulation
scripts themselves use only the Python standard library.)

Usage:  python run_all.py
"""
import json
import os
import platform
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output")
FIG = os.path.join(OUT, "figures")
os.makedirs(FIG, exist_ok=True)
results = {"python": platform.python_version(), "platform": platform.platform(), "cpu": platform.processor()}


def run(name, script, *args):
    """Run one script, save its output to output/<name>.txt and return the text."""
    cmd = [sys.executable, os.path.join(HERE, script), *map(str, args)]
    txt = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8") as f:
        f.write("$ python " + " ".join([script, *map(str, args)]) + "\n" + txt)
    print(txt)
    return txt


def num(pattern, txt, cast=float):
    return cast(re.search(pattern, txt).group(1))


# --- Steps 1-4: race condition, before and after the fix (3 runs each) -------------
for key, script, threads in [("race_demo", "race_demo.py", 5), ("race_fixed", "race_fixed.py", 5), ("race_demo_10", "race_demo.py", 10)]:
    runs = []
    for r in range(1, 4):
        t = run(f"{key}_run{r}", script, "--threads", threads)
        runs.append({"final": num(r"final shared_counter = (\d+)", t, int), "expected": num(r"expected\s+= (\d+)", t, int)})
    results[key] = runs

# --- Steps 5-6: queue latency, normal and slowed consumer -------------------------
def queue_case(name, maxsize, delay):
    t = run(name, "queue_sim.py", "--maxsize", maxsize, "--consumer-delay", delay)
    m = re.search(r"latency min/avg/max = ([\d.]+) / ([\d.]+) / ([\d.]+)", t)
    b = re.search(r"producer blocked\s+= (\d+) of \d+ puts, ([\d.]+) ms", t)
    return {"maxsize": maxsize, "consumer_delay_ms": delay * 1000, "min": float(m.group(1)), "avg": float(m.group(2)),
            "max": float(m.group(3)), "blocked_puts": int(b.group(1)), "blocked_ms": float(b.group(2))}

results["queue_baseline"] = queue_case("queue_baseline", 5, 0.0)
results["queue_slowed"] = queue_case("queue_slowed", 5, 0.005)
# Lab task 4: sweep maxsize with the slowed consumer
results["queue_sweep"] = [queue_case(f"queue_sweep_max{m}", m, 0.005) for m in (1, 2, 5, 10, 20)]

# --- Steps 7-8 + lab task 2: counting semaphore pool -----------------------------
sem = []
for count in (1, 3, 6):
    t = run(f"semaphore_count{count}", "semaphore_pool.py", "--count", count)
    sem.append({"count": count, "peak": num(r"max holders at once = (\d+)", t, int),
                "no_wait": num(r"tasks with no wait\s+= (\d+)", t, int), "waited": num(r"tasks that waited = (\d+)", t, int),
                "mean_wait": num(r"mean wait = ([\d.]+)", t), "total_ms": num(r"total run = (\d+)", t)})
results["semaphore"] = sem

# --- Step 9: dispatch latency --------------------------------------------------------
t = run("timing_overhead", "timing_overhead.py")
results["timing"] = {k: num(rf"{k}\s+=\s+([\d.]+)", t) for k in ("min", "mean", "p95", "max")}

# --- Lab task 3: livelock ---------------------------------------------------------------
for mode in ("lockstep", "random"):
    t = run(f"livelock_{mode}", "livelock_demo.py", "--mode", mode)
    r = re.findall(r"(T\d): retries =\s+(\d+)\s+completed critical sections = (\d+)", t)
    results[f"livelock_{mode}"] = {n: {"retries": int(a), "done": int(b)} for n, a, b in r}

with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

# --- Charts ---------------------------------------------------------------------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "Calibri", "font.size": 11})
NAVY, CYAN, ORANGE = "#0B1F3D", "#17A2C4", "#F28C18"

def style(ax, title, xl, yl):
    ax.set_title(title, color=NAVY, fontweight="bold"); ax.set_xlabel(xl); ax.set_ylabel(yl)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#E2E8F0")

fig, ax = plt.subplots(figsize=(6.5, 3.4))
labels = ["race_demo\n(5 threads)", "race_demo\n(10 threads)", "race_fixed\n(5 threads)"]
vals = [sum(r["final"] for r in results[k]) / 3 for k in ("race_demo", "race_demo_10", "race_fixed")]
exp = [5000, 10000, 5000]
x = range(3)
ax.bar([i - 0.2 for i in x], exp, 0.4, color="#C9D4E2", label="expected")
ax.bar([i + 0.2 for i in x], vals, 0.4, color=[ORANGE, ORANGE, CYAN], label="observed (mean of 3)")
for i, v in enumerate(vals):
    ax.text(i + 0.2, v + 150, f"{v:.0f}", ha="center", color=NAVY, fontweight="bold")
ax.set_xticks(list(x)); ax.set_xticklabels(labels); ax.legend(frameon=False)
style(ax, "Lost updates: final counter vs expected", "", "shared_counter")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "race_counts.png"), dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 3.4))
ms = [q["maxsize"] for q in results["queue_sweep"]]
ax.plot(ms, [q["avg"] for q in results["queue_sweep"]], marker="o", color=ORANGE, lw=2, label="average latency")
ax.plot(ms, [q["max"] for q in results["queue_sweep"]], marker="s", color=NAVY, lw=2, label="maximum latency")
for q in results["queue_sweep"]:
    ax.annotate(f"{q['avg']:.1f}", (q["maxsize"], q["avg"]), textcoords="offset points", xytext=(10, -14), ha="left", color=ORANGE)
ax.set_xticks(ms); ax.legend(frameon=False)
style(ax, "Queue capacity vs latency (consumer 5 ms/item)", "queue maxsize", "latency (ms)")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "queue_sweep.png"), dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 3.4))
cs = [s["count"] for s in sem]
ax.bar([str(c) for c in cs], [s["mean_wait"] for s in sem], color=[NAVY, CYAN, ORANGE], width=0.55)
for i, s in enumerate(sem):
    ax.text(i, s["mean_wait"] + 4, f"{s['mean_wait']:.0f} ms\n{s['waited']} of 8 waited", ha="center", color=NAVY, fontsize=10)
ax.set_ylim(0, max(s["mean_wait"] for s in sem) * 1.3)
style(ax, "Counting semaphore: pool size vs mean wait (8 tasks)", "semaphore count (resource blocks)", "mean wait (ms)")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "semaphore_wait.png"), dpi=200); plt.close(fig)

print("\nSaved outputs, results.json and figures to", os.path.abspath(OUT))
