#!/usr/bin/env python3
import sys
"""
Debug mass accounting in detail - trace the first few time steps
"""

import numpy as np
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path

# Load all data
INPUT = []
with input_path('koef.txt').open('r') as f:
    for line in f:
        INPUT.append(float(line))

GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))

design = []
with input_path('design.txt').open('r') as f:
    for line in f:
        design.append(float(line))
Ap = design[0]

Qin, Qover, Qpf, Qpipe, hp = [], [], [], [], []
with output_path('OUTPUTC2.txt').open('r') as f:
    rows = f.readlines()[1:]
for line in rows:
    data = line.split()
    Qin.append(float(data[1]))
    Qover.append(float(data[2]))
    Qpf.append(float(data[3]))
    Qpipe.append(float(data[9]))
    hp.append(float(data[10]))

cin = []
with input_path('Cin_pulse.txt').open('r') as f:
    for line in f:
        cin.append(float(line.strip()))

nf = INPUT[4]
Abott, Df, n, dt = GEOM[0], GEOM[1], int(GEOM[2]), GEOM[3]

print("="*80)
print("DETAILED MASS ACCOUNTING DEBUG")
print("="*80)

# Check when pulse enters
pulse_start = -1
for t in range(len(cin)):
    if cin[t] > 0 and pulse_start < 0:
        pulse_start = t
        break

print(f"\nPulse starts at t={pulse_start} (Cin = {cin[pulse_start]:.3f} mg/L)")
print(f"Time step: dt = {dt} s")

# Trace a few time steps around pulse entry
print("\n" + "-"*80)
print("MASS FLOWS DURING PULSE ENTRY:")
print("-"*80)

for t in range(max(0, pulse_start-2), min(pulse_start+10, len(Qin)-1)):
    mass_in_this_step = Qin[t] * cin[t] * dt * 1000.0  # mg

    # What should overflow carry?
    # Overflow at time t carries concentration from pond
    # But pond is calculated AFTER this point in the loop

    print(f"\nTime step {t} (t={t*dt:.0f}s, cin={cin[t]:.3f} mg/L):")
    print(f"  Mass IN this step: {mass_in_this_step:.3f} mg")
    print(f"  Qin={Qin[t]:.6f}, Qover={Qover[t]:.6f}, Qpf={Qpf[t]:.6f} m³/s")
    print(f"  hp={hp[t]:.6f} m")

    if hp[t] > 0:
        print(f"  Pond exists - overflow will carry pond concentration")
    else:
        print(f"  NO POND - overflow should carry influent concentration!")

    # The issue: when hp=0, we set cp=0, but if there's overflow,
    # it should carry cin, not 0!

# Calculate what happens to a unit mass pulse
print("\n" + "="*80)
print("MASS FATE OF PULSE:")
print("="*80)

total_pulse_mass = sum(Qin[t] * cin[t] * dt * 1000.0 for t in range(len(Qin)-1))
print(f"Total mass entering system: {total_pulse_mass:.2f} mg")

# Where does overflow go?
overflow_occurs = [(t, Qover[t], hp[t]) for t in range(len(Qover)) if Qover[t] > 0]
if overflow_occurs:
    print(f"\nOverflow occurs at {len(overflow_occurs)} time steps")
    print(f"First few overflow events:")
    for i, (t, qover, hp_val) in enumerate(overflow_occurs[:5]):
        print(f"  t={t}: Qover={qover:.6f} m³/s, hp={hp_val:.6f} m, cin={cin[t]:.3f} mg/L")

# The key insight: when does pulse arrive vs when does overflow happen?
pulse_times = [t for t in range(len(cin)) if cin[t] > 0]
overflow_times = [t for t in range(len(Qover)) if Qover[t] > 0]

print(f"\nPulse duration: t={min(pulse_times)} to t={max(pulse_times)} ({len(pulse_times)} steps)")
print(f"Overflow period: t={min(overflow_times)} to t={max(overflow_times)} ({len(overflow_times)} steps)")

overlap = set(pulse_times) & set(overflow_times)
print(f"Overlap (pulse + overflow): {len(overlap)} time steps")

if overlap:
    print("\nDURING OVERLAP, overflow carries tracer mass!")
    print("This mass is accounted using pond concentration cp[t]")
    print("But we need to check if cp[t] is correct...")
