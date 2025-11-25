#!/usr/bin/env python3
"""
Systematic investigation of the ~55% mass balance error
Test each hypothesis with detailed tracking
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from parameter_extractor import ParameterExtractor
from project_paths import input_path, output_path, ensure_directories
import subprocess
import sys

ensure_directories()
extractor = ParameterExtractor()

print("="*80)
print("SYSTEMATIC MASS BALANCE ERROR INVESTIGATION")
print("="*80)

# Use GAC + Benzo[a]pyrene as test case
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')
print(f"\nTest scenario: GAC + Benzo[a]pyrene")
print(f"  Kd = {result['Kd']:,.0f} L/kg")

# Run simulation
subprocess.run([sys.executable, 'hydraulics.py'], capture_output=True, check=True)
subprocess.run([sys.executable, 'transport.py'], capture_output=True, check=True)

# Load all data
Cin = np.loadtxt(input_path('Cin.txt'))
hydraulic = np.loadtxt(output_path('OUTPUTC2.txt'), skiprows=1, usecols=range(13))
cp = np.loadtxt(output_path('outCpond.txt'))

dt = 30  # seconds
Ap = 13.0275  # m²
n_steps = min(len(Cin), len(hydraulic))

# Extract hydraulic variables
time = hydraulic[:n_steps, 0]
Qin = hydraulic[:n_steps, 1]
Qover = hydraulic[:n_steps, 2]
Qpf = hydraulic[:n_steps, 3]
Qinfp = hydraulic[:n_steps, 4]
hp = hydraulic[:n_steps, 10]

print("\n" + "="*80)
print("HYPOTHESIS 1: Initial Mass Calculation")
print("="*80)

# Check if initial conditions are zero or non-zero
print(f"\nInitial concentrations:")
print(f"  Cin[0] = {Cin[0]:.6f} mg/L")
print(f"  cp[0] = {cp[0]:.6f} mg/L")
print(f"  hp[0] = {hp[0]:.6f} m")

initial_pond_mass = cp[0] * hp[0] * Ap * 1000
print(f"\nInitial pond mass: {initial_pond_mass:.6f} mg")
print(f"Model reports initial mass: 0.00 mg")
print(f"Discrepancy: {initial_pond_mass:.6f} mg")

print("\n" + "="*80)
print("HYPOTHESIS 2: Pond Infiltration Not Tracked")
print("="*80)

# Calculate pond infiltration mass
mass_pond_infiltration = 0
for t in range(n_steps):
    if t < len(cp) - 1:
        cp_avg = 0.5 * (cp[t] + cp[t+1])
        mass_pond_infiltration += Qinfp[t] * cp_avg * dt * 1000

print(f"\nCalculated pond infiltration mass: {mass_pond_infiltration:.2f} mg")
print(f"Model reports pond infiltration: 0.00 mg")
print(f"Discrepancy: {mass_pond_infiltration:.2f} mg")

# When does pond infiltration occur?
infp_events = np.sum(Qinfp > 0)
if infp_events > 0:
    print(f"Timesteps with pond infiltration: {infp_events}")
    print(f"Total Qinfp volume: {np.sum(Qinfp * dt):.2f} m³")
else:
    print("No pond infiltration events found")

print("\n" + "="*80)
print("HYPOTHESIS 3: Mass Entering Filter Not Fully Accounted")
print("="*80)

# Calculate mass entering filter from pond
mass_entering_filter = 0
for t in range(n_steps):
    if t < len(cp) - 1:
        cp_avg = 0.5 * (cp[t] + cp[t+1])
        mass_entering_filter += Qpf[t] * cp_avg * dt * 1000

print(f"\nMass entering filter via percolation: {mass_entering_filter:.2f} mg")
print(f"This should equal: mass_in - mass_overflow - mass_pond_infiltration - mass_volatilized")

mass_in_total = np.sum(Cin[:n_steps] * Qin[:n_steps] * dt * 1000)
mass_overflow = 653.92  # From model output
mass_volatilized = 5.44  # From model output

expected_to_filter = mass_in_total - mass_overflow - mass_pond_infiltration - mass_volatilized
print(f"Expected mass to filter: {expected_to_filter:.2f} mg")
print(f"Discrepancy: {mass_entering_filter - expected_to_filter:.2f} mg")

print("\n" + "="*80)
print("HYPOTHESIS 4: Pond Equation Loses Mass During Mixing")
print("="*80)

# Track pond mass balance step by step
print("\nPond mass balance over time:")
pond_mass_start = cp[0] * hp[0] * Ap * 1000
pond_mass_end = cp[-1] * hp[-1] * Ap * 1000

cumulative_in = 0
cumulative_out_overflow = 0
cumulative_out_perc = 0
cumulative_out_infp = 0
cumulative_vol = 0

for t in range(n_steps):
    if t < len(cp) - 1:
        cp_avg = 0.5 * (cp[t] + cp[t+1])
        cumulative_in += Qin[t] * Cin[t] * dt * 1000
        cumulative_out_overflow += Qover[t] * cp_avg * dt * 1000
        cumulative_out_perc += Qpf[t] * cp_avg * dt * 1000
        cumulative_out_infp += Qinfp[t] * cp_avg * dt * 1000
        cumulative_vol += 5.44 * (t / n_steps)  # Approximate volatilization

print(f"  Initial pond mass: {pond_mass_start:.2f} mg")
print(f"  Total IN to pond: {cumulative_in:.2f} mg")
print(f"  Total OUT overflow: {cumulative_out_overflow:.2f} mg")
print(f"  Total OUT percolation: {cumulative_out_perc:.2f} mg")
print(f"  Total OUT pond infiltration: {cumulative_out_infp:.2f} mg")
print(f"  Total volatilized: 5.44 mg")
print(f"  Final pond mass: {pond_mass_end:.6f} mg")

pond_balance = pond_mass_start + cumulative_in - cumulative_out_overflow - cumulative_out_perc - cumulative_out_infp - 5.44 - pond_mass_end
print(f"\nPond mass balance error: {pond_balance:.2f} mg")

print("\n" + "="*80)
print("HYPOTHESIS 5: Volume Change Terms Missing")
print("="*80)

# Check if mass is lost due to volume changes in pond
print("\nPond volume changes:")
print(f"  Initial volume: {hp[0] * Ap:.2f} m³")
print(f"  Final volume: {hp[-1] * Ap:.6f} m³")
print(f"  Volume drained: {(hp[0] - hp[-1]) * Ap:.2f} m³")

# During volume decrease, if concentration is fixed, mass could be "lost"
# Check if the storage change term accounts for this
mass_from_volume_change = 0
for t in range(n_steps - 1):
    if t < len(cp) - 1:
        # Volume change contribution
        dV_dt = (hp[t+1] - hp[t]) / dt * Ap
        mass_from_volume_change += cp[t] * dV_dt * dt * 1000

print(f"Mass associated with volume changes: {mass_from_volume_change:.2f} mg")

print("\n" + "="*80)
print("SUMMARY OF FINDINGS")
print("="*80)

total_discrepancy = initial_pond_mass + mass_pond_infiltration + pond_balance + abs(mass_from_volume_change)

findings = []
if abs(initial_pond_mass) > 0.01:
    findings.append(f"Initial pond mass not counted: {initial_pond_mass:.2f} mg")
if abs(mass_pond_infiltration) > 0.01:
    findings.append(f"Pond infiltration not tracked: {mass_pond_infiltration:.2f} mg")
if abs(pond_balance) > 10:
    findings.append(f"Pond mixing equation error: {pond_balance:.2f} mg")
if abs(mass_from_volume_change) > 10:
    findings.append(f"Volume change mass: {mass_from_volume_change:.2f} mg")

if findings:
    print("\nPotential sources of the 954 mg discrepancy:")
    for i, finding in enumerate(findings, 1):
        print(f"  {i}. {finding}")
    print(f"\nTotal identified: {total_discrepancy:.2f} mg")
    print(f"Target: ~954 mg")
    print(f"Remaining unexplained: {954 - total_discrepancy:.2f} mg")
else:
    print("\nNo obvious discrepancies found in tested hypotheses.")
    print("The error may be in:")
    print("  - Filter internal mass balance")
    print("  - Submerged zone mass balance")
    print("  - Numerical integration accuracy")
    print("  - Reaction rate calculations")
