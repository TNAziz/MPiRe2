"""
Test mass conservation of kinetic sorption term in retarded frame.
"""

import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path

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

ro = INPUT[0]
fe1 = INPUT[1]
nf = INPUT[4]
Abott = GEOM[0]
Df = GEOM[1]
n = int(GEOM[2])
dz = Df / n
dt = GEOM[3]
alfak = contam[2]

print("=== Kinetic Sorption Mass Conservation Test ===\n")

# Test at different Kd values
for test_Kd in [1.0, 5.0, 10.0]:
    R = 1 + ro * fe1 * test_Kd / nf

    print(f"Kd = {test_Kd} L/kg, R = {R:.4f}")
    print("-" * 60)

    # Initial conditions for one cell
    C_water = 1.0  # mg/L
    S_k_initial = 0.0  # mg/kg (no kinetic sorbed mass initially)
    s = 1.0  # saturation

    # Equilibrium target for kinetic sites
    S_k_eq = (1 - fe1) * test_Kd * C_water

    # Kinetic sorption rate
    Aprim = alfak * ro * (S_k_eq - S_k_initial)  # mg/m³/s

    # Update kinetic sorbed concentration
    S_k_new = S_k_initial + dt * Aprim / ro  # mg/kg

    # Mass added to soil in one cell
    volume_cell = dz * Abott  # m³
    mass_soil_cell = ro * 1000.0 * volume_cell  # kg
    mass_added_to_soil = (S_k_new - S_k_initial) * mass_soil_cell  # mg

    print(f"  S_k equilibrium target: {S_k_eq:.6f} mg/kg")
    print(f"  Sorption rate Aprim: {Aprim:.6e} mg/m³/s")
    print(f"  Mass added to soil: {mass_added_to_soil:.6f} mg")

    # How much mass is removed from water in the code?
    A_i = Aprim / (s * nf)  # mg/L/s
    mass_removed_code = (A_i / R) * dt * (s * nf * volume_cell) * 1000.0  # mg

    print(f"  Mass removed from water (with /R): {mass_removed_code:.6f} mg")
    print(f"  Ratio (removed/added): {mass_removed_code / mass_added_to_soil:.6f}")

    # What if we don't divide by R?
    mass_removed_no_R = A_i * dt * (s * nf * volume_cell) * 1000.0  # mg
    print(f"  Mass removed from water (no /R): {mass_removed_no_R:.6f} mg")
    print(f"  Ratio (removed/added): {mass_removed_no_R / mass_added_to_soil:.6f}")

    if abs(mass_removed_code - mass_added_to_soil) > 1e-10:
        print(f"  ❌ IMBALANCE with /R: {mass_removed_code - mass_added_to_soil:.6e} mg")
    else:
        print(f"  ✓ Mass conserved with /R")

    if abs(mass_removed_no_R - mass_added_to_soil) > 1e-10:
        print(f"  ❌ IMBALANCE without /R: {mass_removed_no_R - mass_added_to_soil:.6e} mg")
    else:
        print(f"  ✓ Mass conserved without /R")

    print()

print("=" * 60)
print("\nConclusion:")
print("The kinetic sorption term should NOT be divided by R for")
print("mass conservation. The retardation R only applies to the")
print("equilibrium fraction (fe), which is already handled via")
print("retarded transport coefficients (Vz/R, Dz/R).")
print("\nThe kinetic fraction (1-fe) exchanges mass explicitly,")
print("and this exchange should be 1:1 between water and soil,")
print("regardless of the retardation affecting the equilibrium fraction.")
