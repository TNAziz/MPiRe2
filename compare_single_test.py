#!/usr/bin/env python3
"""
Quick single test comparison: dt=100s vs dt=20s for Moderate_Sorption (Kd=50)
This gives you quick results to verify the approach works
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import subprocess
import shutil
import time
import numpy as np
import matplotlib.pyplot as plt
from project_paths import input_path, output_path, plot_path, ensure_directories

PYTHON_EXE = (
    shutil.which("python3")
    or shutil.which("python")
    or r'C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe'
)

def setup_input_files(dt):
    """Setup input files for the given timestep"""
    if dt == 20:
        shutil.copy2(input_path('hydrograph_resampled_20s.txt'), input_path('hydrograph_resampled.txt'))
        shutil.copy2(input_path('Cin_20s.txt'), input_path('Cin.txt'))
        shutil.copy2(input_path('PET_20s.txt'), input_path('PET.txt'))
    elif dt == 100:
        shutil.copy2(input_path('hydrograph_resampled_100s_backup.txt'), input_path('hydrograph_resampled.txt'))
        shutil.copy2(input_path('Cin_100s_backup.txt'), input_path('Cin.txt'))
        shutil.copy2(input_path('PET_100s_backup.txt'), input_path('PET.txt'))

def update_geom(dt):
    with open(input_path('geom.txt'), 'r') as f:
        lines = f.readlines()
    if len(lines) < 4:
        raise ValueError(f"geom.txt has only {len(lines)} lines, expected 4+. Restore from backup: cp data/inputs/geom_20s_backup.txt data/inputs/geom.txt")
    lines[3] = f"{dt}\n"
    with open(input_path('geom.txt'), 'w') as f:
        f.writelines(lines)

def update_contam(Kd=50.0):
    """Set Moderate Sorption parameters"""
    with open(input_path('contam.txt'), 'w') as f:
        f.write(f"0.0\n")      # HalfBio
        f.write(f"{Kd}\n")     # Kd1
        f.write(f"0.001\n")    # alfak1
        f.write(f"0.0\n")      # cBack
        f.write(f"0.0\n")      # skBack
        f.write(f"{Kd}\n")     # Kd2
        f.write(f"0.001\n")    # alfak2
        f.write(f"0.0\n")      # Kvol
        f.write(f"0.0\n")

def run_test(dt):
    print(f"\n{'='*80}")
    print(f"Running Moderate Sorption (Kd=50) with dt={dt}s")
    print(f"{'='*80}")

    setup_input_files(dt)
    update_geom(dt)
    update_contam(Kd=50.0)

    print("  [1/2] Running hydraulic model...")
    start = time.time()
    result = subprocess.run([PYTHON_EXE, 'core/hydraulics.py'], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ERROR: {result.stderr}")
        return None
    hyd_time = time.time() - start
    print(f"  Hydraulics completed in {hyd_time:.2f}s")

    print("  [2/2] Running transport model...")
    start = time.time()
    result = subprocess.run([PYTHON_EXE, 'core/transport.py'], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ERROR: {result.stderr}")
        return None
    trans_time = time.time() - start
    print(f"  Transport completed in {trans_time:.2f}s")

    total = hyd_time + trans_time
    print(f"  Total runtime: {total:.2f}s ({total/60:.2f} min)")

    # Backup outputs
    shutil.copy2(output_path('OUTPUTC2.txt'), output_path(f'OUTPUTC2_Kd50_dt{dt}s.txt'))
    shutil.copy2(output_path('outC.txt'), output_path(f'outC_Kd50_dt{dt}s.txt'))

    return total

def main():
    ensure_directories()

    print("="*80)
    print("QUICK TIMESTEP COMPARISON: dt=100s vs dt=20s")
    print("Test: Moderate Sorption (Kd=50)")
    print("="*80)

    # Run dt=20s
    time_20s = run_test(20)
    if time_20s is None:
        print("ERROR: dt=20s failed")
        return

    # Run dt=100s
    time_100s = run_test(100)
    if time_100s is None:
        print("ERROR: dt=100s failed")
        return

    # Summary
    print("\n" + "="*80)
    print("RESULTS SUMMARY")
    print("="*80)
    print(f"\nRuntime Comparison:")
    print(f"  dt=20s:  {time_20s:.2f}s ({time_20s/60:.2f} min)")
    print(f"  dt=100s: {time_100s:.2f}s ({time_100s/60:.2f} min)")
    print(f"  Speedup: {time_20s/time_100s:.2f}x")
    print(f"\nOutput files saved:")
    print(f"  - OUTPUTC2_Kd50_dt20s.txt")
    print(f"  - OUTPUTC2_Kd50_dt100s.txt")
    print(f"  - outC_Kd50_dt20s.txt")
    print(f"  - outC_Kd50_dt100s.txt")
    print("\nYou can now compare these files to see the differences.")

if __name__ == '__main__':
    main()
