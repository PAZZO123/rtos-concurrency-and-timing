"""
Run every step of mini project 3.2 in order and save all console output in ../output.

    python run_all.py

Works from any folder. Stops at the first step that fails.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
STEPS = ["step1_shared_state.py", "step2_flawed.py", "step3_watchdog.py", "step4_fixed.py",
         "step5_measure.py", "step6_capacity_sweep.py", "step7_chart.py"]
os.makedirs("../output", exist_ok=True)
t_all = time.time()
for i, s in enumerate(STEPS, 1):
    print("=" * 90 + f"\n[{i}/{len(STEPS)}] python {s}\n" + "=" * 90, flush=True)
    t0 = time.time()
    p = subprocess.run([sys.executable, s], capture_output=True, text=True, encoding="utf-8")
    print(p.stdout, end="")
    if p.returncode != 0:
        print(p.stderr)
        print(f"STOPPED: {s} failed (exit code {p.returncode})")
        sys.exit(p.returncode)
    if s in ("step1_shared_state.py", "step2_flawed.py"):      # these two only print; keep their output too
        open(os.path.join("..", "output", s.replace(".py", ".txt")), "w", encoding="utf-8").write(p.stdout)
    print(f"--- {s} done in {time.time() - t0:.1f} s\n", flush=True)
print(f"All {len(STEPS)} steps finished in {time.time() - t_all:.0f} s. Outputs are in ../output")
