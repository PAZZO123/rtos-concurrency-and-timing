# RTOS Concurrency and Timing

A real-time operating system has two jobs when many tasks share one processor: keep their shared data
**correct**, and keep their responses **on time**. This repository explores both with three Python
simulations, each tackling one part of the problem:

| # | Folder | The problem it solves | Key ideas |
|---|---|---|---|
| 1 | [`race-conditions-and-synchronization/`](race-conditions-and-synchronization/) | **Tasks that share data without protection lose updates.** Which RTOS primitive fixes which problem? | race condition, mutex, message queue, counting semaphore, livelock, dispatch latency |
| 2 | [`producer-consumer-deadlock/`](producer-consumer-deadlock/) | **Two locks taken in opposite orders freeze the system.** Detect the deadlock, remove it, then size the buffer | bounded buffer, Coffman's four conditions, watchdog, wait-for cycle, global lock order, throughput vs capacity |
| 3 | [`interrupt-latency/`](interrupt-latency/) | **How fast is an interrupt really handled**, and what happens when one ISR does too much work? | top half / bottom half, interrupt vs response latency, priority preemption, period sweep, overload |

Together they cover the core of RTOS design: **protect shared data (1, 2), then bound how long every task and interrupt waits (2, 3).**

CE80763 Real-Time Systems · Group 2

## Team

| Name | Registration no. |
|---|---|
| MBABAZI Patrick Straton | 223019253 |
| HABAYIMANA Vincent | 223007703 |
| Silas HAKUZWIMANA | 223001019 |
| UMUHIRE Ange Sandrine | 223007061 |
| Magnifique NIRAGIRE | 223006785 |
| Aline NIYONIZERA | 223009117 |
| Ami Paradis ISHIMWE | 223014851 |
| Philippe MUGISHA | 223003227 |

## Progress

| Problem | Status |
|---|---|
| 1. Race conditions and synchronization | **complete**: steps 1–9, lab tasks 1–4, report |
| 2. Producer-consumer deadlock | **complete**: steps 1–7 (shared state, flawed version, watchdog evidence, lock-ordering fix, per-item measurement, capacity sweep, chart), report |
| 3. Interrupt latency | **complete**: simulator, three configurations × 20 s, period sweep, preemption timeline, report |

## Run it

```powershell
python -m pip install -r requirements.txt
```

Then **one command per project** runs all its steps in order (each folder has its own `code/run_all.py`):

```powershell
python race-conditions-and-synchronization/code/run_all.py   # about 30 s
python producer-consumer-deadlock/code/run_all.py            # 7 steps, about 1.5 min
python interrupt-latency/code/run_all.py                     # 3 steps, about 3 min (--quick for a short trial)
```

### Interactive web pages (for presenting)

Each project also has a web page, `web/index.html`, with a **live model** of the problem (step two tasks
through a lost update, watch the deadlock form between the two locks, watch interrupts preempt each other on
a CPU timeline) next to the **numbers measured by the Python code**. Serve all three with Streamlit:

```powershell
streamlit run web_app.py
```

| Page | Address |
|---|---|
| list of the three projects | http://localhost:8501/ |
| 1. Race conditions and synchronization | http://localhost:8501/race |
| 2. Producer-consumer deadlock | http://localhost:8501/deadlock |
| 3. Interrupt latency | http://localhost:8501/latency |

The pages also open directly from the file (double-click `web/index.html`); nothing needs installing for that.
Windows note: if installing Streamlit fails with a long-path error, create the virtual environment in a short
folder such as `C:\venvs\rts` and install there.

Every step is also its own script, so it can be run and explained on its own. Results go into each
folder's `output/`, and each folder has its own README and Word report.

## Requirements

Python 3.9+ and Matplotlib (for the charts only; the simulations use the standard library: `threading`,
`queue`, `heapq`, `time`, `statistics`). Timings were measured on Windows 11, which is not an RTOS, so
absolute numbers vary between machines; the trends are what matter.
