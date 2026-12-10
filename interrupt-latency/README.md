# Priority-Based Interrupt Latency Simulator

Three periodic interrupt sources share one simulated CPU, following the top-half / bottom-half pattern
(Section 3.5 of the unit). Top halves (ISRs) always preempt bottom halves; bottom halves are scheduled by
strict priority from a `heapq` and can be preempted mid-execution, with the remainder re-queued.

For every interrupt occurrence the simulator logs:

| Measure | Definition |
|---|---|
| interrupt latency | top-half start − assertion |
| top-half duration | top-half end − top-half start |
| response latency | bottom-half finish − assertion |
| preemptions | times its bottom half was stopped mid-execution |

## Files

| File | Purpose |
|---|---|
| `code/config.py` | Sources (period, priority, top/bottom durations), the three configurations, sweep values |
| `code/sim.py` | The simulator: source threads, top halves, CPU worker, statistics |
| `code/step1_configs.py` | Runs baseline, long-top-half and long-bottom-half configurations (20 s each) |
| `code/step2_period_sweep.py` | Shortens the highest-priority source's period; tracks the lowest-priority source |
| `code/step3_timeline.py` | Timeline plot of a representative window showing preemption |
| `code/run_all.py` | Runs all three steps |
| `output/` | Tables (`configs.txt`, `sweep.txt`), JSON, per-occurrence CSVs, figures |

## Run

```
cd code
python run_all.py           # about 3 minutes
python run_all.py --quick   # short trial
```

Requires Python 3.9+ and matplotlib. On Windows the simulator raises its own process priority during a run
and leaves out (but still logs) occurrences that overlapped a pause caused by the host operating system.

## Main results

* Long top half on S1 (3 ms inside the ISR): S3 interrupt latency mean 0.66 → 2.84 ms, S3 worst-case response 12.7 → 16.8 ms.
* Same work moved to S1's bottom half: interrupt latency back to baseline (0.64 ms).
* Period sweep: with the long top half at a 4 ms period (102% load), S3's worst-case response grows without bound (> 8 s).
