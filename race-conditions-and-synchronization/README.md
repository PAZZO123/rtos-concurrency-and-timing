# Race Conditions and Synchronization

Python threads stand in for RTOS tasks to show what goes wrong when tasks share data without
protection, and how the standard RTOS tools fix it: mutexes, message queues and counting semaphores.

| Script | What it shows |
|---|---|
| `code/race_demo.py` | Lost updates: tasks increment a shared counter with no lock |
| `code/race_fixed.py` | Same workload with `threading.Lock` as a mutex |
| `code/queue_sim.py` | Bounded message queue: latency and producer blocking, normal and slowed consumer |
| `code/semaphore_pool.py` | Counting semaphore guarding N resource blocks: wait times, peak usage |
| `code/livelock_demo.py` | Livelock with lockstep back-off, cured by random back-off |
| `code/timing_overhead.py` | Thread dispatch latency (min / mean / p95 / max) |
| `code/run_all.py` | Runs every step and lab task, saves output and charts |

## Run

```
cd code
python run_all.py
```

Outputs: raw console logs in `output/*.txt`, key numbers in `output/results.json`, charts in `output/figures/`.
The simulations use only the Python standard library; the charts use matplotlib.

## Main results

| Experiment | Result |
|---|---|
| Race, 5 tasks × 1,000 increments | counter ends at about 1,000 instead of 5,000 (≈ 80% of updates lost) |
| Same with a mutex | exactly 5,000 in every run |
| Queue, slowed consumer (5 ms) | mean latency 0.09 → 22 ms; producer blocked on 11 of 20 puts |
| Semaphore pool, 8 tasks | mean wait 348 ms with 1 block, 86 ms with 3, 17 ms with 6; peak never exceeds N |
| Livelock | lockstep: 465 retries each, 0 completed; random back-off: both finish |
| Dispatch latency | mean 341 µs, worst case 2.0 ms (5.9 × the mean) |
