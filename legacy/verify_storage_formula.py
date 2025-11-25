#!/usr/bin/env python3
"""
Verify the stored mass formula is dimensionally correct
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np

print("="*80)
print("VERIFICATION OF STORED MASS FORMULAS")
print("="*80)

# Filter parameters
n = 10  # cells
Df = 0.5  # m
Abott = 13.0275  # m²
dz = Df / n  # 0.05 m
ro = 1.5  # kg/L = 1500 kg/m³
nf = 0.4  # porosity
s_final = 0.5  # final saturation (example)

print("\nFilter geometry:")
print(f"  n = {n} cells")
print(f"  dz = {dz} m (cell height)")
print(f"  Abott = {Abott} m² (area)")
print(f"  Df = {Df} m (total depth)")

print("\n" + "="*80)
print("FORMULA 1: Filter Water Mass (Line 575)")
print("="*80)

print("\nCurrent formula:")
print("  final_filter_water_volume_m3 = s[-1] * nf * dz * Abott")
print("  mass_stored_filter_water = np.sum(cf) * final_filter_water_volume_m3 * 1000.0")

# Example calculation
cf_example = np.array([0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01])  # mg/L
final_filter_water_volume_m3 = s_final * nf * dz * Abott

mass_current = np.sum(cf_example) * final_filter_water_volume_m3 * 1000.0

print(f"\nExample: cf = [0.01, 0.01, ..., 0.01] mg/L (all 10 cells)")
print(f"  np.sum(cf) = {np.sum(cf_example)} mg/L")
print(f"  final_filter_water_volume_m3 = {final_filter_water_volume_m3:.4f} m³")
print(f"  Calculated mass = {mass_current:.2f} mg")

print(f"\nBut the CORRECT mass should be:")
print(f"  Each cell has:")
print(f"    Concentration: 0.01 mg/L")
print(f"    Water volume: {final_filter_water_volume_m3:.4f} m³ (ONE cell)")
print(f"    Mass: 0.01 × {final_filter_water_volume_m3:.4f} × 1000 = {0.01 * final_filter_water_volume_m3 * 1000:.4f} mg")
print(f"  Total for {n} cells: {0.01 * final_filter_water_volume_m3 * 1000 * n:.4f} mg")

print(f"\nDiscrepancy: {mass_current:.2f} mg (formula) vs {0.01 * final_filter_water_volume_m3 * 1000 * n:.4f} mg (correct)")
print(f"Formula is off by factor of: {(0.01 * final_filter_water_volume_m3 * 1000 * n) / mass_current:.1f}")

print("\n" + "="*80)
print("FORMULA 2: Filter Soil Mass (Line 577)")
print("="*80)

print("\nCurrent formula:")
print("  mass_stored_filter_soil = np.sum(skp) * (ro * 1000.0) * (dz * Abott)")

# Example
skp_example = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])  # mg/kg

mass_soil_current = np.sum(skp_example) * (ro * 1000.0) * (dz * Abott)

print(f"\nExample: skp = [1.0, 1.0, ..., 1.0] mg/kg (all 10 cells)")
print(f"  np.sum(skp) = {np.sum(skp_example)} mg/kg")
print(f"  ro * 1000.0 = {ro * 1000.0} kg/m³")
print(f"  dz * Abott = {dz * Abott:.4f} m³")
print(f"  Calculated mass = {mass_soil_current:.2f} mg")

soil_mass_per_cell = ro * 1000.0 * dz * Abott  # kg
print(f"\nBut the CORRECT mass should be:")
print(f"  Each cell has:")
print(f"    Concentration: 1.0 mg/kg")
print(f"    Soil mass: {soil_mass_per_cell:.0f} kg (ONE cell)")
print(f"    Mass: 1.0 mg/kg × {soil_mass_per_cell:.0f} kg = {soil_mass_per_cell:.0f} mg")
print(f"  Total for {n} cells: {soil_mass_per_cell * n:.0f} mg")

print(f"\nInteresting! The formula gives: {mass_soil_current:.0f} mg")
print(f"Which equals {n} cells × {soil_mass_per_cell:.0f} mg/cell = CORRECT! ✓")

print("\n" + "="*80)
print("KEY INSIGHT")
print("="*80)
print("""
The SORBED mass formula (line 577) is CORRECT because:
  np.sum(skp) [mg/kg] × soil_mass_per_cell [kg] = total mass [mg]
  The sum of concentrations times mass per cell gives the right total.

But the DISSOLVED mass formula (line 575) is WRONG because:
  np.sum(cf) [mg/L] × water_volume_per_cell [L] ≠ total mass
  It uses volume of ONE cell, not total volume!

The dissolved formula should be:
  mass = np.sum(cf) × (s[-1] * nf * dz * Abott * n) × 1000.0
  OR equivalently:
  mass = np.mean(cf) × (s[-1] * nf * Df * Abott) × 1000.0

Wait... let me recalculate more carefully with proper units.""")

# Recalculate with proper unit tracking
print("\n" + "="*80)
print("CAREFUL UNIT ANALYSIS")
print("="*80)

print("\nFor SORBED mass:")
print("  skp[i] = concentration in cell i [mg/kg]")
print("  M_soil_i = soil mass in cell i = ro × dz × Abott [kg]")
print("  mass_i = skp[i] × M_soil_i [mg]")
print("  Total = Σ(skp[i] × M_soil_i) = M_soil_i × Σ(skp[i])")
print("  Because M_soil_i is SAME for all cells!")
print("  = (ro × dz × Abott) × np.sum(skp) ✓ CORRECT")

print("\nFor DISSOLVED mass:")
print("  cf[i] = concentration in cell i [mg/L]")
print("  V_water_i = water volume in cell i = s[t] × nf × dz × Abott [m³]")
print("  mass_i = cf[i] × V_water_i × 1000 [mg/L × m³ × L/m³ = mg]")
print("  Total = Σ(cf[i] × V_water_i × 1000)")
print("  If V_water_i is SAME for all cells:")
print("  = V_water_i × 1000 × Σ(cf[i])")
print("  = (s[-1] × nf × dz × Abott) × 1000 × np.sum(cf) ✓ CORRECT")

print("\nSo BOTH formulas are actually CORRECT if all cells have equal volume!")
print("The issue must be elsewhere...")
