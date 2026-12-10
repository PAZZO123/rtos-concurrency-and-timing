"""
Every setting of the interrupt-latency simulator, in ONE place (times in milliseconds).

A source = one periodic interrupt line with its own period, top-half (ISR) duration,
bottom-half (deferred task) duration and priority (1 = highest). Change the numbers here,
not the simulator.
"""

def source(name, prio, period, top, bottom):
    return {"name": name, "prio": prio, "period": period, "top": top, "bottom": bottom}


# Baseline: short top halves throughout (Section 3.5's advice), real work deferred.
BASELINE = [
    source("S1", 1, 10.0, 0.2, 1.0),     # highest priority: every 10 ms, 0.2 ms ISR, 1 ms deferred work
    source("S2", 2, 20.0, 0.2, 2.0),
    source("S3", 3, 40.0, 0.2, 4.0),     # lowest priority
]

# Long top half: S1 does almost all of its work INSIDE the ISR (violates Section 3.5).
LONG_TOP = [
    source("S1", 1, 10.0, 3.0, 0.2),
    source("S2", 2, 20.0, 0.2, 2.0),
    source("S3", 3, 40.0, 0.2, 4.0),
]

# Same total work for S1 as LONG_TOP, but deferred to its bottom half (the correct pattern).
LONG_BOTTOM = [
    source("S1", 1, 10.0, 0.2, 3.0),
    source("S2", 2, 20.0, 0.2, 2.0),
    source("S3", 3, 40.0, 0.2, 4.0),
]

CONFIGS = {"baseline (short top halves)": BASELINE,
           "S1 long top half (3 ms in the ISR)": LONG_TOP,
           "S1 long bottom half (same 3 ms, deferred)": LONG_BOTTOM}

RUN_SECONDS = 20.0          # length of each configuration run (brief: e.g. 20 s)
SWEEP_SECONDS = 8.0         # length of each run in the period sweep
SWEEP_PERIODS = [20.0, 10.0, 6.0, 5.0, 4.0]    # S1 period values for the sweep (ms)
SLICE = 0.2                 # bottom halves run in slices of this length; between slices the
                            # CPU checks for interrupts (also the longest interrupt-masking window)
