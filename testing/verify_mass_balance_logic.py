#!/usr/bin/env python3
import sys
"""
Verify mass balance accounting logic
"""

import numpy as np
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path

# Load data
Qin, Qover, Qpf = [], [], []
with output_path('OUTPUTC2.txt').open('r') as f:
    rows = f.readlines()[1:]
for line in rows:
    data = line.split()
    Qin.append(float(data[1]))
    Qover.append(float(data[2]))
    Qpf.append(float(data[3]))

cin = []
with input_path('Cin_pulse.txt').open('r') as f:
    for line in f:
        cin.append(float(line.strip()))

GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))
dt = GEOM[3]

print("="*80)
print("MASS BALANCE ACCOUNTING LOGIC CHECK")
print("="*80)

print("\nFLOW BALANCE:")
total_qin = sum(Qin[t] * dt for t in range(len(Qin)-1))
total_qover = sum(Qover[t] * dt for t in range(len(Qover)-1))
total_qpf = sum(Qpf[t] * dt for t in range(len(Qpf)-1))

print(f"Total volume IN:       {total_qin:.6f} m³")
print(f"Total volume OVERFLOW: {total_qover:.6f} m³")
print(f"Total volume TO FILTER:{total_qpf:.6f} m³")
print(f"Sum (over + filter):   {total_qover + total_qpf:.6f} m³")
print(f"Balance check:         {abs(total_qin - (total_qover + total_qpf)):.6e} m³")

print("\n" + "-"*80)
print("MASS ACCOUNTING LOGIC:")
print("-"*80)

print("\nOPTION 1 (Current approach):")
print("  Mass IN = Qin * Cin (total mass entering system)")
print("  Mass OUT = Qover * Cp + Qpipe * Cs")
print("")
print("OPTION 2 (Alternative - track by pathway):")
print("  Mass via overflow = Qover * C_overflow")
print("  Mass via filter = Qpf * C_entering_filter -> ... -> Qpipe * C_exiting")
print("  Total = overflow + filter_out")

total_mass_in_option1 = sum(Qin[t] * cin[t] * dt * 1000.0 for t in range(len(Qin)-1))
total_mass_overflow_if_cin = sum(Qover[t] * cin[t] * dt * 1000.0 for t in range(len(Qover)-1))
total_mass_to_filter_if_cin = sum(Qpf[t] * cin[t] * dt * 1000.0 for t in range(len(Qpf)-1))

print(f"\nWith Option 1 logic:")
print(f"  Total Mass IN = {total_mass_in_option1:.2f} mg")

print(f"\nIf overflow carried Cin directly (no pond mixing):")
print(f"  Mass via overflow = {total_mass_overflow_if_cin:.2f} mg")
print(f"  Mass to filter = {total_mass_to_filter_if_cin:.2f} mg")
print(f"  Sum = {total_mass_overflow_if_cin + total_mass_to_filter_if_cin:.2f} mg")

print("\n" + "="*80)
print("KEY INSIGHT:")
print("="*80)
print("Option 1 counts mass IN once: Qin * Cin")
print("Then we track where it goes:")
print("  - Some goes out via overflow: Qover * Cp")
print("  - Some goes through filter: Qpf * Cp -> filter -> Qpipe * Cs")
print("")
print("The error occurs if we count:")
print("  Mass IN: Qin * Cin = 32073 mg")
print("  Mass OUT overflow: Qover * Cp")
print("  Mass OUT pipe: Qpipe * Cs")
print("")
print("But (Qover + Qpf) ≈ Qin, so we should have:")
print("  (Qover * Cp + input to filter) = Qin * Cin")
print("")
print("The mass to filter is: Qpf * Cp (not Qpf * Cin!)")
print("Because pond mixes everything first")

print("\n" + "="*80)
print("CONCLUSION:")
print("="*80)
print("The accounting IS correct:")
print("  1. Mass enters via Qin at concentration Cin")
print("  2. In pond, it mixes to concentration Cp")
print("  3. Mass leaves via:")
print("     - Overflow: Qover * Cp")
print("     - To filter: Qpf * Cp")
print("  4. Filter processes and outputs: Qpipe * Cs")
print("")
print("So the issue must be elsewhere - perhaps in how Cp or Cs are calculated?")
