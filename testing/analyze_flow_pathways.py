#!/usr/bin/env python3
import sys
# -*- coding: utf-8 -*-
"""
Detailed mass balance diagnostic - track every pathway
"""

import numpy as np
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path

# Load all data
Qin, Qover, Qpf, Qfs, Qpipe, hp, hsz, s = [], [], [], [], [], [], [], []

with output_path('OUTPUTC2.txt').open('r') as f:
    rows = f.readlines()[1:]
for line in rows:
    data = line.split()
    Qin.append(float(data[1]))
    Qover.append(float(data[2]))
    Qpf.append(float(data[3]))
    Qfs.append(float(data[5]))
    Qpipe.append(float(data[9]))
    hp.append(float(data[10]))
    s.append(float(data[11]))
    hsz.append(float(data[12]))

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

print("="*80)
print("DETAILED FLOW AND MASS PATHWAYS ANALYSIS")
print("="*80)

# Check first 5 time steps in detail
for t in range(min(5, len(Qin)-1)):
    print(f"\n--- Time step {t} (t = {t*dt:.1f}s) ---")
    print(f"  Cin[{t}] = {cin[t]:.6f} mg/L")
    print(f"  hp[{t}] = {hp[t]:.6f} m (pond depth)")
    print(f"\n  FLOWS:")
    print(f"    Qin[{t}]   = {Qin[t]:.8f} m³/s  (total inflow)")
    print(f"    Qover[{t}] = {Qover[t]:.8f} m³/s  (overflow - bypasses filter)")
    print(f"    Qpf[{t}]   = {Qpf[t]:.8f} m³/s  (pond->filter)")
    print(f"    Qfs[{t}]   = {Qfs[t]:.8f} m³/s  (filter->submerged zone)")
    print(f"    Qpipe[{t}] = {Qpipe[t]:.8f} m³/s  (underdrain discharge)")
    print(f"\n  FLOW BALANCE CHECK:")
    print(f"    Qpf + Qover = {Qpf[t] + Qover[t]:.8f} m³/s")
    print(f"    Should equal Qin? {Qin[t]:.8f} m³/s")
    print(f"    Difference: {abs(Qin[t] - (Qpf[t] + Qover[t])):.8e} m³/s")

print("\n" + "="*80)
print("KEY INSIGHT CHECK:")
print("="*80)

# Calculate total mass in over full simulation
total_mass_in = sum(Qin[t] * cin[t] * dt * 1000 for t in range(len(Qin)-1))
total_flow_in = sum(Qin[t] * dt for t in range(len(Qin)-1))
total_overflow = sum(Qover[t] * dt for t in range(len(Qover)-1))
total_to_filter = sum(Qpf[t] * dt for t in range(len(Qpf)-1))

print(f"\nTotal Volume IN:          {total_flow_in:.6f} m³")
print(f"Total Volume OVERFLOW:    {total_overflow:.6f} m³")
print(f"Total Volume TO FILTER:   {total_to_filter:.6f} m³")
print(f"Sum (overflow + filter):  {total_overflow + total_to_filter:.6f} m³")
print(f"Balance check:            {abs(total_flow_in - (total_overflow + total_to_filter)):.6e} m³")

print(f"\nTotal MASS IN:            {total_mass_in:.2f} mg")
print(f"\nFor overflow accounting:")
print(f"  If pond concentration = 0 (hp=0), overflow should carry 0 mass")
print(f"  But influent mass still enters the system!")
print(f"  Where does it go when hp=0?")

# Check when there's flow but no pond
no_pond_but_flow = 0
for t in range(len(hp)-1):
    if hp[t] == 0 and Qin[t] > 0:
        no_pond_but_flow += 1

print(f"\nTime steps with Qin > 0 but hp = 0: {no_pond_but_flow}/{len(hp)-1}")
print("  -> When hp=0, inflow goes directly to filter (no pond mixing)")
