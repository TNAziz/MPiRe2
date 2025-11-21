#!/usr/bin/env python3
"""Quick debug script to understand sorption mass balance"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from project_paths import input_path, output_path

# Read parameters
INPUT = []
with input_path('koef.txt').open('r') as f:
    INPUT = [float(line) for line in f]

GEOM = []
with input_path('geom.txt').open('r') as f:
    GEOM = [float(line) for line in f]

contam = []
with input_path('contam.txt').open('r') as f:
    contam = [float(line) for line in f]

Kd1 = contam[1]
ro = INPUT[0]
fe1 = INPUT[1]
nf = INPUT[4]
Df = GEOM[1]
n = int(GEOM[2])
dz = Df/n
Abott = GEOM[0]

print(f"Parameters:")
print(f"  Kd = {Kd1} L/kg")
print(f"  ro = {ro} g/cm³ = {ro*1000} kg/m³")
print(f"  n = {n} cells")
print(f"  dz = {dz} m/cell")
print(f"  Abott = {Abott} m²")
print(f"  Total filter depth = {Df} m")
print(f"  nf (porosity) = {nf}")
print()

# Calculate cell masses
soil_mass_per_cell = ro * 1000 * dz * Abott  # kg
water_volume_per_cell = nf * dz * Abott  # m³

print(f"Per cell:")
print(f"  Soil mass = {soil_mass_per_cell} kg")
print(f"  Water volume = {water_volume_per_cell} m³")
print()

# Read output to get final concentrations
print("Reading transport output...")
with output_path('outC.txt').open('r') as f:
    lines = f.readlines()
    final_cS = float(lines[-1].strip())

print(f"Final SZ concentration: {final_cS} mg/L")
print()

# Estimate what sorbed concentration should be at equilibrium
equilibrium_sorbed = (1 - fe1) * Kd1 * final_cS
print(f"Equilibrium sorbed concentration:")
print(f"  S_eq = (1-fe) × Kd × C = (1-{fe1}) × {Kd1} × {final_cS}")
print(f"       = {equilibrium_sorbed} mg/kg")
print()

# If all cells had this concentration
total_if_equilibrium = equilibrium_sorbed * n * soil_mass_per_cell
print(f"If all {n} cells at equilibrium:")
print(f"  Total sorbed mass = {equilibrium_sorbed} mg/kg × {n} cells × {soil_mass_per_cell} kg/cell")
print(f"                    = {total_if_equilibrium} mg")
print()

print("For comparison, total input mass is ~1616 mg")
print(f"Ratio: {total_if_equilibrium / 1616:.2f}x input")
