#!/usr/bin/env python3
"""Test that equilibrium sorption actually conserves mass"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np

# Test the equilibrium sorption formula
print("="*80)
print("TESTING EQUILIBRIUM SORPTION MASS CONSERVATION")
print("="*80)

# Parameters (typical values)
ro = 1.5  # kg/L bulk density
nf = 0.4  # porosity
theta = nf  # for simplicity
fe = 0.0  # no inert fraction

# Test with extreme Kd
Kd = 13_270_337  # L/kg

print(f"\nParameters:")
print(f"  Kd = {Kd:,.0f} L/kg")
print(f"  ro = {ro} kg/L")
print(f"  theta = {theta}")
print(f"  fe = {fe}")

# Initial total mass (concentration basis)
c_star = 1.0  # mg/L (arbitrary)

print(f"\nInitial total mass (concentration basis): c_star = {c_star} mg/L")

# Apply equilibrium sorption with mass conservation
R_effective = 1 + (ro * (1-fe) * Kd) / theta
c_dissolved = c_star / R_effective
sk = (1-fe) * Kd * c_dissolved

print(f"\nAfter equilibrium partitioning:")
print(f"  R_effective = {R_effective:,.0f}")
print(f"  c_dissolved = {c_dissolved:.6e} mg/L")
print(f"  sk = {sk:.6e} mg/kg")

# Verify mass conservation
mass_dissolved = c_dissolved * theta  # mg per unit volume
mass_sorbed = sk * ro  # mg per unit volume
total_mass = mass_dissolved + mass_sorbed
expected_total = c_star * theta

print(f"\nMass Conservation Check (per unit volume):")
print(f"  Dissolved mass = c_dissolved × theta = {mass_dissolved:.6e} mg")
print(f"  Sorbed mass = sk × ro = {mass_sorbed:.6e} mg")
print(f"  Total mass = {total_mass:.6e} mg")
print(f"  Expected total = c_star × theta = {expected_total:.6e} mg")
print(f"  Difference = {abs(total_mass - expected_total):.6e} mg")
print(f"  Relative error = {abs(total_mass - expected_total)/expected_total * 100:.6e} %")

if abs(total_mass - expected_total) / expected_total < 1e-10:
    print("\n✅ MASS IS CONSERVED!")
else:
    print(f"\n❌ MASS NOT CONSERVED!")

# Check that sorbed mass doesn't exceed total
print(f"\nPhysical Constraint Check:")
print(f"  Sorbed mass / Total mass = {mass_sorbed/total_mass:.2%}")
print(f"  Dissolved mass / Total mass = {mass_dissolved/total_mass:.6f}%")

if mass_sorbed <= total_mass:
    print("  ✅ Sorbed mass ≤ Total mass (physically realistic)")
else:
    print("  ❌ Sorbed mass > Total mass (UNPHYSICAL!)")

# Test with realistic cell volumes
print("\n" + "="*80)
print("REALISTIC CELL VOLUMES:")
print("="*80)

Abott = 13.0275  # m²
dz = 0.05  # m (10 cells in 0.5 m filter)
V_water = theta * dz * Abott  # m³ = L/1000
V_soil = dz * Abott  # m³

print(f"Cell dimensions:")
print(f"  Area = {Abott} m²")
print(f"  Height = {dz} m")
print(f"  Water volume = theta × dz × A = {V_water:.6f} m³ = {V_water*1000:.3f} L")
print(f"  Soil volume = {V_soil:.6f} m³")
print(f"  Soil mass = ro × V_soil = {ro * V_soil * 1000:.3f} kg")

# Mass in one cell
mass_diss_mg = c_dissolved * V_water * 1000  # mg/L × L
mass_sorbed_mg = sk * ro * V_soil * 1000  # mg/kg × kg

print(f"\nMass in one cell (if c_star = {c_star} mg/L):")
print(f"  Dissolved: {mass_diss_mg:.6e} mg")
print(f"  Sorbed: {mass_sorbed_mg:.6e} mg")
print(f"  Total: {mass_diss_mg + mass_sorbed_mg:.6e} mg")

print(f"\nFor 10 cells:")
print(f"  Total mass: {10 * (mass_diss_mg + mass_sorbed_mg):.6e} mg")

print("\n" + "="*80)
print("CONCLUSION:")
print("="*80)
print("""
The equilibrium sorption formula DOES conserve mass and respect physical bounds!

The "zero stored mass" in the output might be due to:
1. Very long simulation time → most mass has exited via overflow
2. Degradation reducing stored mass
3. Numerical roundoff in summation (concentrations ~ 10⁻²² mg/L)
4. Issue with how final stored mass is calculated in transport.py

The formula itself is mathematically correct.
""")
