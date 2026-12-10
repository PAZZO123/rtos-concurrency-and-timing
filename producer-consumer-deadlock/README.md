# Mini Project 3.2: Bounded-Buffer Producer-Consumer Simulator with Deadlock Reproduction and Lock-Ordering Fix

CE80763 Real-Time Systems, Unit 3 · Group 2. Python 3, standard library only (matplotlib for the chart).

**Run everything:** `python code/run_all.py` (about 1.5 minutes). All console output, tables and the chart go to `output/`.

| Step | Script | What it does |
|---|---|---|
| 1 | `step1_shared_state.py` (+ `config.py`, `common.py`) | Bounded buffer (list + `buffer_lock`) and statistics (dict + `stats_lock`); tracked locks |
| 2 | `step2_flawed.py` (+ `flawed.py`) | Flawed lock order (producer buffer → stats, consumer stats → buffer): the system freezes |
| 3 | `step3_watchdog.py` | Watchdog detects the deadlock and prints the lock-wait snapshot, wait-for cycle and blocked source lines |
| 4 | `step4_fixed.py` (+ `fixed.py`) | One global lock order (buffer → stats): 23 runs, watchdog never fires |
| 5 | `step5_measure.py` | Per-item wait for space / for an item, blocking time, throughput (+ CSV) |
| 6 | `step6_capacity_sweep.py` | Capacities 1, 2, 5, 10, 25, 50; 5 runs each |
| 7 | `step7_chart.py` | Chart, table and the point of diminishing returns |
| 8 | `MP 3.2 Report - Producer-Consumer Deadlock (Group 2).docx` | 800–1200 word report (built by `_build/mp32_report.js` from `output/`) |

Deliverables in this folder: commented source for both versions (`code/flawed.py`, `code/fixed.py`), console evidence of the deadlock (`output/step3_deadlock_evidence.txt`), results table and chart (`output/step6_sweep.csv`, `output/figures/throughput_vs_capacity.png`), and the report.

Thread timing differs on every run, so exact counts and times change slightly when re-run; the deadlock (every flawed run), the fix (every fixed run) and the trends do not.
