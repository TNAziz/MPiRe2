"""
Detailed diagnostic for two-site model at high Kd.
Track mass balance components step by step.
"""

import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path, output_path

print("=== Two-Site Model Detailed Diagnostic ===\n")

# Read parameters
INPUT = []
with input_path('koef.txt').open('r') as f:
    for line in f:
        INPUT.append(float(line))

GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))

contam = []
with input_path('contam.txt').open('r') as f:
    for line in f:
        contam.append(float(line))

# Parameters
Kd1 = contam[1]
ro = INPUT[0]
fe1 = INPUT[1]
nf = INPUT[4]
Abott = GEOM[0]
Df = GEOM[1]
n = int(GEOM[2])
dz = Df / n

# Calculate retardation
R = 1 + ro * fe1 * Kd1 / nf

print(f"Current Parameters:")
print(f"  Kd = {Kd1:.4f} L/kg")
print(f"  fe = {fe1:.4f} (equilibrium fraction)")
print(f"  (1-fe) = {1-fe1:.4f} (kinetic fraction)")
print(f"  Retardation R = {R:.4f}")
print(f"  Bulk density ρ = {ro} g/cm³")
print(f"  Porosity θ = {nf}")
print(f"\n")

# Check with high Kd
print("=== High Kd Analysis ===\n")
for test_Kd in [0.0, 1.0, 2.0, 5.0, 10.0]:
    R_test = 1 + ro * fe1 * test_Kd / nf
    print(f"Kd = {test_Kd:4.1f} L/kg  →  R = {R_test:6.3f}")

    # At high R, transport becomes very slow
    if R_test > 5:
        print(f"  ⚠ High retardation: pollutant moves {R_test:.1f}x slower than water")
        print(f"  ⚠ Transport coefficients divided by {R_test:.1f}")
        print(f"  ⚠ May cause numerical issues with Crank-Nicolson")

print(f"\n{'='*70}\n")

# Check Crank-Nicolson stability with retardation
print("=== Crank-Nicolson Stability Analysis ===\n")

# Typical velocity
Vz_typical = 1e-6  # m/s
dt = GEOM[3]  # time step

print(f"Time step dt = {dt} s")
print(f"Cell size dz = {dz} m")
print(f"Typical velocity Vz = {Vz_typical} m/s\n")

for test_Kd in [1.0, 5.0, 10.0]:
    R_test = 1 + ro * fe1 * test_Kd / nf
    Vz_retarded = Vz_typical / R_test

    # Courant number for retarded transport
    Co = Vz_retarded * dt / dz

    print(f"Kd = {test_Kd:4.1f}:  R = {R_test:6.3f}  →  Vz/R = {Vz_retarded:.2e} m/s")
    print(f"         Courant number = {Co:.6f}")

    if Co > 1:
        print(f"  ⚠ WARNING: Courant > 1, transport unstable!")
    elif Co < 0.001:
        print(f"  ⚠ WARNING: Very small Courant, may cause mass accumulation")
    print()

print(f"{'='*70}\n")

# Analyze kinetic sorption dynamics
print("=== Kinetic Sorption Dynamics ===\n")

alfak = contam[2]
print(f"Sorption rate constant alfak = {alfak:.2e} s⁻¹")
print(f"Characteristic time τ = 1/alfak = {1/alfak:.1f} s = {1/alfak/3600:.2f} hours\n")

C_water = 1.0  # mg/L (example)
for test_Kd in [1.0, 5.0, 10.0]:
    # Equilibrium and kinetic targets
    S_eq_total = test_Kd * C_water  # mg/kg total
    S_eq_equilibrium = fe1 * test_Kd * C_water  # mg/kg on equilibrium sites
    S_eq_kinetic = (1 - fe1) * test_Kd * C_water  # mg/kg target for kinetic sites

    print(f"Kd = {test_Kd:4.1f}:")
    print(f"  Total equilibrium: S_total = {S_eq_total:.3f} mg/kg")
    print(f"  Equilibrium sites: S_e = {S_eq_equilibrium:.3f} mg/kg (instantaneous)")
    print(f"  Kinetic target:    S_k,eq = {S_eq_kinetic:.3f} mg/kg (rate-limited)")
    print(f"  Fraction on kinetic sites: {100*(1-fe1):.1f}%")
    print()

print(f"{'='*70}\n")

print("=== Potential Issues at High Kd ===\n")
print("1. High retardation (R >> 1):")
print("   - Transport becomes very slow (Vz/R → 0)")
print("   - Small Courant numbers may cause numerical diffusion")
print("   - Pollutant accumulates in filter")
print()
print("2. Mass balance accounting:")
print("   - Equilibrium sorbed mass (fe×Kd×C) is implicit in water")
print("   - Kinetic sorbed mass ((1-fe)×Kd×C) is explicit on soil")
print("   - At high Kd, stored mass increases significantly")
print("   - Small accounting errors become large in absolute terms")
print()
print("3. Kinetic sorption approaching equilibrium:")
print(f"   - With τ = {1/alfak/3600:.1f} hours, kinetics are relatively fast")
print(f"   - May approach equilibrium during simulation")
print(f"   - Hybrid equilibrium+kinetic may be slightly redundant")
print()

print(f"{'='*70}\n")
print("Recommendation: Check if kinetic sorption mass transfer is")
print("properly conserving mass when divided by R in retarded frame.")
