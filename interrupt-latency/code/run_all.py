"""
Run every part of mini project 3.3 in order (about 2.5 minutes) and save all output in ../output.

    python run_all.py            # full lengths (20 s per configuration, 8 s per sweep run)
    python run_all.py --quick    # short trial (4 s / 3 s) to check everything works
"""
import os
import subprocess
import sys
import time

os.chdir(os.path.dirname(os.path.abspath(__file__)))
quick = "--quick" in sys.argv
STEPS = [["step1_configs.py"] + (["4"] if quick else []),
         ["step2_period_sweep.py"] + (["3"] if quick else []),
         ["step3_timeline.py"]]
t_all = time.time()
for i, s in enumerate(STEPS, 1):
    print("=" * 90 + f"\n[{i}/{len(STEPS)}] python {' '.join(s)}\n" + "=" * 90, flush=True)
    t0 = time.time()
    p = subprocess.run([sys.executable] + s)
    if p.returncode != 0:
        print(f"STOPPED: {s[0]} failed (exit code {p.returncode})")
        sys.exit(p.returncode)
    print(f"--- {s[0]} done in {time.time() - t0:.0f} s\n", flush=True)
print(f"All {len(STEPS)} steps finished in {time.time() - t_all:.0f} s. Outputs are in ../output")
