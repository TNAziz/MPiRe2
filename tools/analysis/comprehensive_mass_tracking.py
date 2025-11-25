#!/usr/bin/env python3
"""
Comprehensive mass tracking to find the missing ~954 mg
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from parameter_extractor import ParameterExtractor
from project_paths import input_path, output_path, ensure_directories
import subprocess
import sys

# Setup
ensure_directories()
extractor = ParameterExtractor()

print("="*80)
print("COMPREHENSIVE MASS TRACKING")
print("="*80)

# Create input file for extreme Kd case
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')
print(f"\nScenario: GAC + Benzo[a]pyrene")
print(f"  Kd = {result['Kd']:,.0f} L/kg")
print(f"  R ~ {1 + (1.5 * result['Kd']) / 0.4:,.0f}")

# Run simulation
subprocess.run([sys.executable, 'hydraulics.py'], capture_output=True, check=True)
subprocess.run([sys.executable, 'transport.py'], capture_output=True, check=True)

# Load all data
Cin = np.loadtxt(input_path('Cin.txt'))
hydraulic = np.loadtxt(output_path('OUTPUTC2.txt'), skiprows=1, usecols=range(13))
dt = 30  # seconds

Qin = hydraulic[:, 1]
Qover = hydraulic[:, 2]
Qpf = hydraulic[:, 3]
Qinfp = hydraulic[:, 4]
Qinfsz = hydraulic[:, 8]
Qpipe = hydraulic[:, 9]
hp = hydraulic[:, 10]

Ap = 13.0275  # m²

# Load pond concentration from outC.txt (if available)
try:
    with output_path('outC.txt').open('r') as f:
        cp_vals = [float(line.strip()) for line in f]
    cp = np.array(cp_vals[:-1])  # Remove last element to match timesteps
    cp = cp[:len(Qin)]
except:
    print("Warning: Could not load outC.txt")
    cp = None

n_steps = min(len(Cin), len(Qin))

# Calculate mass fluxes
print("\n" + "="*80)
print("MASS FLUX CALCULATIONS")
print("="*80)

mass_in_total = np.sum(Cin[:n_steps] * Qin[:n_steps] * dt * 1000)
print(f"\n1. Total Mass IN: {mass_in_total:.2f} mg")
print(f"   From {np.count_nonzero(Cin[:n_steps])} timesteps with contaminated inflow")

if cp is not None:
    # Calculate overflow mass using average concentration
    mass_out_overflow_total = 0
    for t in range(n_steps):
        if t < len(cp) - 1:
            cp_avg = 0.5 * (cp[t] + cp[t+1])
            mass_out_overflow_total += Qover[t] * cp_avg * dt * 1000

    print(f"\n2. Total Mass OUT via OVERFLOW: {mass_out_overflow_total:.2f} mg")
    print(f"   From {np.sum(Qover[:n_steps] > 0)} timesteps with overflow")

    # During overflow, what was the pond concentration?
    overflow_mask = Qover[:n_steps] > 0
    if np.any(overflow_mask):
        overflow_indices = np.where(overflow_mask)[0]
        cp_during_overflow = cp[overflow_indices]
        cin_during_overflow = Cin[overflow_indices]
        print(f"   Average cp during overflow: {np.mean(cp_during_overflow):.6f} mg/L")
        print(f"   Average Cin during overflow: {np.mean(cin_during_overflow):.6f} mg/L")
        print(f"   Ratio cp/Cin: {np.mean(cp_during_overflow) / np.mean(cin_during_overflow):.3f}")

# Calculate what SHOULD exit via overflow using mass balance
print(f"\n3. Expected Mass OUT (from mass balance):")
print(f"   IF final stored ≈ 0 and removal ≈ 5 mg:")
print(f"   Expected overflow = IN - removed ≈ {mass_in_total - 5:.2f} mg")

# What if ALL contaminated inflow went straight to overflow?
if cp is not None:
    mass_if_all_overflow = 0
    for t in range(n_steps):
        if Cin[t] > 0 and Qover[t] > 0:
            # If contaminated water entered AND overflowed
            mass_entering = Qin[t] * Cin[t] * dt * 1000
            mass_overflowing = Qover[t] * Cin[t] * dt * 1000  # Assume overflow at input concentration
            mass_if_all_overflow += min(mass_entering, mass_overflowing)

    print(f"\n4. Mass that COULD overflow (if at input concentration):")
    print(f"   Max possible: {mass_if_all_overflow:.2f} mg")

# Check pond retention
if cp is not None:
    print(f"\n5. Pond Mixing Analysis:")
    print(f"   Final pond depth: {hp[-1]:.3f} m")
    print(f"   Final pond volume: {hp[-1] * Ap:.2f} m³")
    print(f"   Final pond concentration: {cp[-1]:.6e} mg/L")
    print(f"   Final pond mass: {cp[-1] * hp[-1] * Ap * 1000:.6e} mg")

print("\n" + "="*80)
print("HYPOTHESIS")
print("="*80)
print("""
The missing ~954 mg likely went OUT via overflow, but the pond concentration
during overflow was LOWER than expected due to:

1. Dilution from percolating water (low concentration from filter)
2. Rapid turnover preventing full mixing
3. Volatilization losses from pond
4. Numerical diffusion in the explicit pond mixing equation

The model calculates overflow mass as Qover × cp_avg, but during rapid
overflow events, cp may not fully equilibrate with Cin before overflowing.
""")
