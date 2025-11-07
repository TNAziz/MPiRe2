"""
Diagnostic script to trace sorption mass balance in detail.
This will help identify where mass is being over-counted with high Kd.
"""

import numpy as np
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path, output_path

# Key question: Are we double-counting sorbed mass?
#
# In the transport model, there are TWO ways sorption affects mass:
# 1. Explicit sorption dynamics: sk[i] tracks sorbed concentration, changes mass on soil
# 2. Retardation factor R: slows transport, implicitly accounts for sorption
#
# Using BOTH simultaneously may cause double-counting!

print("=== Sorption Mass Balance Diagnostic ===\n")

# Read input parameters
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

# Extract key parameters
Kd1 = contam[1]
ro = INPUT[0]
fe1 = INPUT[1]
nf = INPUT[4]
alfak1 = contam[2]
Abott = GEOM[0]
Df = GEOM[1]
n = int(GEOM[2])
dt = GEOM[3]
dz = Df / n

# Calculate retardation factor
R = 1 + ro * fe1 * Kd1 / nf

print(f"Parameters:")
print(f"  Kd = {Kd1} L/kg")
print(f"  Bulk density (ro) = {ro} g/cm³")
print(f"  Fraction extractable (fe) = {fe1}")
print(f"  Porosity (nf) = {nf}")
print(f"  Sorption rate constant (alfak) = {alfak1} 1/s")
print(f"  Time step (dt) = {dt} s")
print(f"\nRetardation Factor R = {R:.2f}")
print(f"  (This means pollutant moves {R:.2f}x slower than water)\n")

# Simulate one sorption step
print("=== Simulating One Sorption Step ===\n")

# Initial conditions (cell i)
cf_initial = 1.0  # mg/L in water
skp_initial = 0.0  # mg/kg on soil
s = 1.0  # saturation

print(f"Initial state:")
print(f"  Water concentration cf[i] = {cf_initial} mg/L")
print(f"  Sorbed concentration skp[i] = {skp_initial} mg/kg")

# Calculate equilibrium sorbed concentration
sek = (1 - fe1) * Kd1 * cf_initial
print(f"\nEquilibrium sorbed concentration:")
print(f"  sek = (1-fe) * Kd * cf = {sek} mg/kg")

# Calculate sorption rate
Aprim = alfak1 * ro * (sek - skp_initial)
print(f"\nSorption rate:")
print(f"  Aprim = alfak * ro * (sek - skp) = {Aprim} mg/(m³·s)")

# New sorbed concentration
sk_new = skp_initial + dt * Aprim / ro
print(f"\nNew sorbed concentration:")
print(f"  sk = skp + dt * Aprim / ro = {sk_new} mg/kg")

# Mass gained on soil in cell i
volume_cell = dz * Abott
mass_soil_cell = ro * 1000.0 * volume_cell  # Convert ro from g/cm³ to kg/m³
mass_sorbed = (sk_new - skp_initial) * mass_soil_cell

print(f"\n=== Mass Accounting ===")
print(f"Cell volume = {volume_cell:.6f} m³")
print(f"Mass of soil in cell = {mass_soil_cell:.2f} kg")
print(f"Mass sorbed onto soil = {mass_sorbed:.6f} mg")

# How much mass is removed from water in the current code?
# From line 271-272:
# A_i = Aprim / (s * nf)
# d[i] -= (A_i / R + Bio * cf) * dt * (1/R)
#
# The concentration change from sorption is:
# Δc = (A_i / R) * dt * (1/R) = Aprim / (s * nf * R²) * dt

A_i = Aprim / (s * nf)
delta_c_from_code = (A_i / R) * dt * (1 / R)
water_volume_cell = s * nf * volume_cell
mass_removed_from_water_code = delta_c_from_code * water_volume_cell * 1000.0  # Convert to mg

print(f"\nMass removed from water (current code):")
print(f"  Δc = {delta_c_from_code:.6f} mg/L")
print(f"  Water volume in cell = {water_volume_cell:.6f} m³")
print(f"  Mass removed = {mass_removed_from_water_code:.6f} mg")

print(f"\n=== MASS BALANCE CHECK ===")
print(f"Mass added to soil:    {mass_sorbed:.6f} mg")
print(f"Mass removed from water: {mass_removed_from_water_code:.6f} mg")
print(f"DIFFERENCE:             {mass_removed_from_water_code - mass_sorbed:.6f} mg")

if abs(mass_removed_from_water_code - mass_sorbed) > 1e-6:
    print("\n❌ MASS CONSERVATION VIOLATED!")
    print(f"   Ratio: {mass_removed_from_water_code / mass_sorbed:.6f}")
    print(f"   The retardation factor R={R:.2f} is causing mass removal")
    print(f"   from water to be reduced by factor of R² = {R**2:.2f}")
    print("\n   ROOT CAUSE: Double-counting of sorption!")
    print("   - Explicit sorption (Aprim) adds mass to soil")
    print("   - Retardation (R) also accounts for sorption")
    print("   - Using both together violates conservation!")
else:
    print("\n✓ Mass is conserved")

# What should the correct formulation be?
print(f"\n=== CORRECT FORMULATION ===")
print(f"Option 1: Equilibrium sorption (instantaneous)")
print(f"  - Use retardation factor R in transport equation")
print(f"  - Calculate sorbed mass as: sk = Kd * cf (instantaneous equilibrium)")
print(f"  - NO separate sorption rate equation (no Aprim)")
print(f"\nOption 2: Kinetic sorption (rate-limited)")
print(f"  - Use kinetic equation: dS/dt = k*(S_eq - S)")
print(f"  - Set R = 1 (no retardation, sorption is explicit)")
print(f"  - Mass removed from water = Mass added to soil")
print(f"\nCURRENT CODE: Uses kinetic sorption WITH retardation (incorrect!)")

print(f"\n=== RECOMMENDED FIX ===")
print(f"Since the code already has kinetic sorption (Aprim), we should:")
print(f"1. Set R = 1 for sorption (only use R for other purposes if needed)")
print(f"2. Remove the 1/R factors from line 272")
print(f"3. Ensure mass removed from water = Aprim * dt * volume_cell")
