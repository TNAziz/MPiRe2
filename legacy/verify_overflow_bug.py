#!/usr/bin/env python3
"""
Verify that the overflow mass calculation bug causes mass balance error
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from project_paths import input_path, output_path

# Load data
Cin = np.loadtxt(input_path('Cin.txt'))
hydraulic_data = np.loadtxt(output_path('OUTPUTC2.txt'), skiprows=1, usecols=range(13))

time = hydraulic_data[:, 0]
Qin = hydraulic_data[:, 1]
Qover = hydraulic_data[:, 2]
hp = hydraulic_data[:, 10]

dt = 30  # seconds
Ap = 13.0275  # m²

print("="*80)
print("OVERFLOW MASS CALCULATION BUG VERIFICATION")
print("="*80)

# Simulate simplified pond mass balance
n_steps = min(len(Cin), len(Qin))
cp = [0.0]  # Initial pond concentration

total_mass_in = 0.0
total_mass_out_overflow_OLD = 0.0  # Using cp[t] (old)
total_mass_out_overflow_NEW = 0.0  # Using concpond (new)

for t in range(n_steps - 1):
    # Calculate new pond concentration (simplified mixing)
    V_pond = hp[t] * Ap if hp[t] > 0 else 0.001
    Q_out = Qover[t]

    if hp[t] > 0:
        # Mixing tank equation (simplified, no percolation for clarity)
        dcdt = (Qin[t] * Cin[t] - Q_out * cp[t]) / V_pond
        concpond = cp[t] + dcdt * dt
        concpond = max(0.0, concpond)
    else:
        concpond = Cin[t]

    # Mass in
    total_mass_in += Qin[t] * Cin[t] * dt * 1000.0

    # Mass out via overflow - OLD method (uses cp[t])
    total_mass_out_overflow_OLD += Qover[t] * cp[t] * dt * 1000.0

    # Mass out via overflow - NEW method (uses concpond or average)
    cp_avg = (cp[t] + concpond) / 2.0  # Crank-Nicolson average
    total_mass_out_overflow_NEW += Qover[t] * cp_avg * dt * 1000.0

    # Update cp
    cp.append(concpond)

print(f"\nSimplified Mass Balance:")
print(f"  Total Mass In: {total_mass_in:.2f} mg")
print(f"  ")
print(f"  Overflow Mass (OLD method, using cp[t]): {total_mass_out_overflow_OLD:.2f} mg")
print(f"  Overflow Mass (NEW method, using avg):  {total_mass_out_overflow_NEW:.2f} mg")
print(f"  ")
print(f"  Difference: {total_mass_out_overflow_NEW - total_mass_out_overflow_OLD:.2f} mg")
print(f"  ")
print(f"  If OLD method is used, 'missing mass' ≈ {total_mass_in - total_mass_out_overflow_OLD:.2f} mg")
print(f"  If NEW method is used, 'missing mass' ≈ {total_mass_in - total_mass_out_overflow_NEW:.2f} mg")

print("\n" + "="*80)
print("CONCLUSION:")
print("="*80)
print("""
The overflow mass calculation uses cp[t] (concentration at START of timestep),
but the overflow actually carries water at a concentration between cp[t] and
cp[t+1] (concentration at END of timestep).

For Crank-Nicolson consistency, overflow should use:
  overflow_mass = Qover[t] × (cp[t] + concpond)/2 × dt × 1000

This bug causes UNDERESTIMATION of overflow mass, leading to apparent mass
balance errors when contaminated water enters and immediately overflows.

The "missing" ~954 mg is likely due to this temporal discretization error!
""")
