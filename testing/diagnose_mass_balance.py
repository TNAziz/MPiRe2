#!/usr/bin/env python3
import sys
# -*- coding: utf-8 -*-
"""
Diagnostic script to investigate mass balance issues in the tracer model.
"""

import numpy as np
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path

# Load data
Qin = []
Qover = []
Qpf = []
hp = []

with output_path('OUTPUTC2.txt').open('r') as f:
    rows = f.readlines()[1:]
for line in rows:
    data = line.split()
    Qin.append(float(data[1]))
    Qover.append(float(data[2]))
    Qpf.append(float(data[3]))
    hp.append(float(data[10]))

cin = []
with input_path('Cin_pulse.txt').open('r') as f:
    for line in f:
        cin.append(float(line.strip()))

design = []
with input_path('design.txt').open('r') as f:
    for line in f:
        design.append(float(line))
Ap = design[0]

GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))
dt = GEOM[3]

print("Diagnostic Analysis of Pond Mass Balance")
print("="*70)

# Check first few time steps where pulse enters
for t in range(min(10, len(Qin)-1)):
    print(f"\nTime step {t} (t={t*dt:.1f}s):")
    print(f"  Cin[t] = {cin[t]:.6f} mg/L")
    print(f"  Qin[t] = {Qin[t]:.6f} m³/s")
    print(f"  hp[t] = {hp[t]:.6f} m")
    print(f"  Qover[t] = {Qover[t]:.6f} m³/s")
    print(f"  Qpf[t] = {Qpf[t]:.6f} m³/s")

    if hp[t] > 0:
        # Check the rate terms
        inflow_rate = Qin[t]*cin[t]/(hp[t]*Ap)
        outflow_rate = (Qpf[t]+Qover[t])/(hp[t]*Ap)
        volume_change_rate = (hp[t+1]-hp[t])/dt/hp[t]

        print(f"  Inflow concentration rate: {inflow_rate:.6f} mg/L/s")
        print(f"  Outflow rate coefficient: {outflow_rate:.6f} 1/s")
        print(f"  Volume change rate: {volume_change_rate:.6f} 1/s")

        # Check if dt is too large
        print(f"  dt * outflow_rate = {dt * outflow_rate:.6f} (should be << 1)")

print("\n" + "="*70)
print("Maximum concentrations check:")
print(f"  Max Cin: {max(cin):.6f} mg/L")

# Load effluent to check
cp_calc = [0.0]  # Recalculate pond concentration
for t in range(len(Qin)-1):
    if hp[t] > 0:
        concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-
                               (Qpf[t]+Qover[t])*cp_calc[t]/(hp[t]*Ap)-
                               cp_calc[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp_calc[t])
    else:
        concpond = 0.0

    if concpond < 0:
        concpond = 0.0
    cp_calc.append(concpond)

print(f"  Max pond concentration: {max(cp_calc):.6f} mg/L")
print(f"  PROBLEM: Pond concentration exceeds input!" if max(cp_calc) > max(cin) else "  OK: Pond concentration within bounds")
