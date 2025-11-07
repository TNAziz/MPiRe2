#!/usr/bin/env python3
import sys
"""
Detailed investigation of pond mass balance equation
"""

import numpy as np
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path

# Load data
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

Qin, Qover, Qpf, hp = [], [], [], []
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

dt = GEOM[3]

print("="*80)
print("POND EQUATION MASS CONSERVATION ANALYSIS")
print("="*80)

print("\nPond Equation (from code line 169-171):")
print("  concpond = (Qin*cin/(hp*Ap) - (Qpf+Qover)*cp/(hp*Ap) - cp/hp*(hp[t+1]-hp[t])/dt)*dt + cp")
print("\nThis comes from mass balance:")
print("  d(V*C)/dt = Qin*Cin - Qout*C")
print("  where V = hp*Ap")
print("\nExpanding:")
print("  V*dC/dt + C*dV/dt = Qin*Cin - (Qpf+Qover)*C")
print("  dC/dt = [Qin*Cin - (Qpf+Qover)*C]/V - C/V * dV/dt")
print("  dC/dt = Qin*Cin/(hp*Ap) - (Qpf+Qover)*C/(hp*Ap) - C/hp * dhp/dt")
print("\nDiscretized with forward Euler:")
print("  C^(n+1) = C^n + dt * dC/dt|_n")

print("\n" + "="*80)
print("CHECKING FOR MASS CONSERVATION")
print("="*80)

# Simulate pond concentration with explicit tracking
cp = [0.0]
mass_in_pond = [0.0]  # Track mass in pond

# Also track mass flows
mass_entering = []
mass_leaving_overflow = []
mass_leaving_to_filter = []
mass_change_stored = []

for t in range(min(100, len(Qin)-1)):  # First 100 steps

    if hp[t] > 0:
        # Current pond mass
        current_mass = cp[t] * hp[t] * Ap * 1000.0  # mg

        # Calculate rate of change
        dCdt = (Qin[t]*cin[t]/(hp[t]*Ap) -
                (Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap) -
                cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)

        # Update concentration
        concpond = cp[t] + dt * dCdt

        if concpond < 0:
            concpond = 0.0
    else:
        concpond = 0.0
        current_mass = 0.0

    cp.append(concpond)

    # Calculate mass flows (mg)
    m_in = Qin[t] * cin[t] * dt * 1000.0
    m_out_over = Qover[t] * cp[t] * dt * 1000.0
    m_out_filter = Qpf[t] * cp[t] * dt * 1000.0

    # Mass stored in pond at end of time step
    if hp[t+1] > 0:
        next_mass = cp[t+1] * hp[t+1] * Ap * 1000.0
    else:
        next_mass = 0.0

    # Conservation check: current + in - out = next
    delta_stored = next_mass - current_mass

    mass_entering.append(m_in)
    mass_leaving_overflow.append(m_out_over)
    mass_leaving_to_filter.append(m_out_filter)
    mass_change_stored.append(delta_stored)

    # Check conservation
    expected_delta = m_in - m_out_over - m_out_filter
    error = abs(delta_stored - expected_delta)

    if t < 20 or (cin[t] > 0 and t < 30):
        print(f"\nTime step {t} (t={t*dt:.0f}s, hp={hp[t]:.4f}m, cin={cin[t]:.3f}mg/L):")
        print(f"  Pond concentration: {cp[t]:.6f} -> {cp[t+1]:.6f} mg/L")
        print(f"  Mass IN:            {m_in:.6f} mg")
        print(f"  Mass OUT overflow:  {m_out_over:.6f} mg")
        print(f"  Mass OUT to filter: {m_out_filter:.6f} mg")
        print(f"  Change in storage:  {delta_stored:.6f} mg")
        print(f"  Expected change:    {expected_delta:.6f} mg")
        print(f"  Error:              {error:.6e} mg ({error/max(m_in,1e-10)*100:.3f}%)")

print("\n" + "="*80)
print("STABILITY ANALYSIS")
print("="*80)

# Check Courant number for pond
print("\nPond 'Courant' condition:")
print("For stability of explicit scheme, we need:")
print("  dt * (Qout/V) << 1")

max_courant = 0
worst_time = 0
for t in range(len(hp)-1):
    if hp[t] > 0:
        V = hp[t] * Ap
        Qout = Qpf[t] + Qover[t]
        courant = dt * Qout / V
        if courant > max_courant:
            max_courant = courant
            worst_time = t

print(f"\nMaximum Courant number: {max_courant:.6f} at t={worst_time}")
print(f"Time step: dt = {dt} s")

if max_courant > 1:
    print(f"WARNING: Courant number > 1, explicit scheme may be UNSTABLE!")
elif max_courant > 0.5:
    print(f"WARNING: Courant number > 0.5, scheme may have accuracy issues")
else:
    print(f"OK: Courant number < 0.5, explicit scheme should be stable")

print("\n" + "="*80)
print("ACCUMULATION CHECK")
print("="*80)

total_in = sum(mass_entering)
total_out_over = sum(mass_leaving_overflow)
total_out_filt = sum(mass_leaving_to_filter)
total_delta = sum(mass_change_stored)

print(f"\nFor first 100 time steps:")
print(f"  Total mass IN:              {total_in:.2f} mg")
print(f"  Total mass OUT (overflow):  {total_out_over:.2f} mg")
print(f"  Total mass OUT (to filter): {total_out_filt:.2f} mg")
print(f"  Total stored change:        {total_delta:.2f} mg")
print(f"  Expected: IN - OUT = Delta")
print(f"  {total_in:.2f} - {total_out_over + total_out_filt:.2f} = {total_in - total_out_over - total_out_filt:.2f}")
print(f"  Actual delta: {total_delta:.2f}")
print(f"  Error: {abs(total_delta - (total_in - total_out_over - total_out_filt)):.6f} mg")

error_pct = abs(total_delta - (total_in - total_out_over - total_out_filt)) / total_in * 100 if total_in > 0 else 0
print(f"  Relative error: {error_pct:.6f}%")

print("\n" + "="*80)
print("CONCENTRATION RATIO CHECK")
print("="*80)

max_cp = max(cp)
max_cin = max(cin)

print(f"\nMaximum influent concentration:  {max_cin:.6f} mg/L")
print(f"Maximum pond concentration:       {max_cp:.6f} mg/L")
print(f"Ratio (pond/influent):            {max_cp/max_cin:.6f}")

if max_cp > max_cin:
    print(f"\nERROR: Pond concentration EXCEEDS influent!")
    print(f"This is impossible for a conservative tracer.")
    print(f"Possible causes:")
    print(f"  1. Numerical instability (check Courant number)")
    print(f"  2. Incorrect equation formulation")
    print(f"  3. Volume change term causing concentration")
