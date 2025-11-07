import numpy as np
import sys
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, plot_path

"""
Analyze the relationship between spatial (dz) and temporal (dt) discretization
and calculate key dimensionless numbers for numerical stability.
"""

# Read geometry parameters
with input_path('geom.txt').open('r') as f:
    geom_lines = f.readlines()
Abott = float(geom_lines[0])  # m2
Df = float(geom_lines[1])      # m (filter depth)
n = int(float(geom_lines[2]))  # number of cells
base_dt = float(geom_lines[3]) # s (base time step)

# Read coefficients
with input_path('koef.txt').open('r') as f:
    INPUT = [float(line) for line in f]
nf = INPUT[4]      # porosity of filter
alfa = INPUT[12]   # dispersivity

# Calculate spatial step
dz = Df / n  # m

print("=" * 80)
print("SPATIAL AND TEMPORAL DISCRETIZATION ANALYSIS")
print("=" * 80)
print("\n--- Spatial Discretization ---")
print(f"Filter depth (Df):        {Df} m")
print(f"Number of cells (n):      {n}")
print(f"Spatial step (dz):        {dz:.4f} m = {dz*100:.2f} cm")
print(f"Filter porosity (nf):     {nf}")
print(f"Dispersivity (alpha):     {alfa} m")

# Read typical flows from OUTPUTC2.txt to estimate velocities
print("\n--- Analyzing Flow Velocities ---")
Qpf_values = []
Qfs_values = []
s_values = []

with output_path('OUTPUTC2.txt').open('r') as f:
    next(f)  # skip header
    for line in f:
        data = line.split()
        Qpf_values.append(float(data[3]))
        Qfs_values.append(float(data[5]))
        s_values.append(float(data[11]))

# Calculate typical velocities (based on transport function)
# Vz = Q / (Abott * nf * s)
Qpf_max = max(Qpf_values)
Qpf_mean = np.mean([q for q in Qpf_values if q > 0])
Qfs_max = max(Qfs_values)
Qfs_mean = np.mean([q for q in Qfs_values if q > 0])
s_mean = np.mean([s for s in s_values if s > 0])

# Use conservative estimate with maximum flow
V_max = Qpf_max / (Abott * nf * s_mean) if s_mean > 0 else 0
V_mean = Qpf_mean / (Abott * nf * s_mean) if s_mean > 0 else 0

print(f"Maximum flow (Qpf):       {Qpf_max:.6f} m³/s")
print(f"Mean saturation (s):      {s_mean:.3f}")
print(f"Maximum velocity (V_max): {V_max:.6e} m/s = {V_max*1000:.4f} mm/s")
print(f"Mean velocity (V_mean):   {V_mean:.6e} m/s = {V_mean*1000:.4f} mm/s")

# Calculate dispersion coefficient
D_max = alfa * V_max
D_mean = alfa * V_mean

print(f"Maximum dispersion (D):   {D_max:.6e} m²/s")
print(f"Mean dispersion (D):      {D_mean:.6e} m²/s")

# Calculate dimensionless numbers for different time steps
dt_multipliers = [0.2, 0.5, 1.0, 1.2, 1.5]
print("\n" + "=" * 80)
print("STABILITY CRITERIA FOR DIFFERENT TIME STEPS")
print("=" * 80)
print(f"\n{'dt (s)':<10} {'Courant':<12} {'Peclet':<12} {'dt/dz²':<12} {'Diffusion':<12} {'Status':<20}")
print("-" * 80)

results = []
for multiplier in dt_multipliers:
    dt = base_dt * multiplier

    # Courant number: Cr = V * dt / dz (should be < 1 for explicit schemes)
    Cr_max = V_max * dt / dz
    Cr_mean = V_mean * dt / dz

    # Peclet number: Pe = V * dz / D (measures advection vs dispersion)
    if D_max > 0:
        Pe_max = V_max * dz / D_max
    else:
        Pe_max = 999

    # Diffusion number: Fo = D * dt / dz² (should be < 0.5 for explicit schemes)
    if D_max > 0:
        Fo_max = D_max * dt / (dz**2)
    else:
        Fo_max = 0

    # dt/dz² ratio
    dt_dz2 = dt / (dz**2)

    # Determine stability status
    status = []
    if Cr_max > 1.0:
        status.append("High Courant")
    if Fo_max > 0.5:
        status.append("High Diffusion")
    if Pe_max > 10:
        status.append("Advection-dom")
    elif Pe_max < 0.1:
        status.append("Diffusion-dom")
    if not status:
        status.append("OK")

    status_str = ", ".join(status)

    print(f"{dt:<10.2f} {Cr_max:<12.4f} {Pe_max:<12.2f} {dt_dz2:<12.2f} {Fo_max:<12.4f} {status_str:<20}")

    results.append({
        'dt': dt,
        'Cr': Cr_max,
        'Pe': Pe_max,
        'Fo': Fo_max,
        'dt_dz2': dt_dz2
    })

print("=" * 80)

# Key interpretations
print("\n--- Stability Criterion Interpretations ---")
print("1. Courant Number (Cr = V·dt/dz):")
print("   - For explicit schemes: Cr < 1 required for stability")
print("   - For implicit schemes: No restriction (unconditionally stable)")
print("   - Measures how many cells a particle travels per time step")
print()
print("2. Peclet Number (Pe = V·dz/D):")
print("   - Pe >> 1: Advection-dominated (use upwind differencing)")
print("   - Pe << 1: Diffusion-dominated (use central differencing)")
print("   - Typical transition: Pe ~ 2")
print()
print("3. Diffusion Number (Fo = D·dt/dz²):")
print("   - For explicit schemes: Fo < 0.5 required for stability")
print("   - For implicit schemes: No restriction")
print("   - Measures diffusive transport per time step")
print()
print("4. dt/dz^2 Ratio:")
print("   - Large values -> temporal resolution >> spatial resolution")
print("   - Can lead to oscillations and mass balance errors")
print("   - Ideally should be O(1) or smaller")

# Create visualization
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))

dt_vals = [r['dt'] for r in results]
Cr_vals = [r['Cr'] for r in results]
Pe_vals = [r['Pe'] for r in results]
Fo_vals = [r['Fo'] for r in results]
dt_dz2_vals = [r['dt_dz2'] for r in results]

# Plot 1: Courant Number
ax1.plot(dt_vals, Cr_vals, 'o-', linewidth=2, markersize=8, color='blue')
ax1.axhline(1.0, color='red', linestyle='--', linewidth=2, label='Stability limit (explicit)')
ax1.set_xlabel('Time Step dt (s)', fontsize=11)
ax1.set_ylabel('Courant Number (V·dt/dz)', fontsize=11)
ax1.set_title('Courant Number vs Time Step', fontsize=12, fontweight='bold')
ax1.grid(True, alpha=0.3)
ax1.legend()

# Plot 2: Peclet Number
ax2.plot(dt_vals, Pe_vals, 's-', linewidth=2, markersize=8, color='green')
ax2.axhline(2.0, color='orange', linestyle='--', linewidth=2, label='Scheme transition (Pe=2)')
ax2.set_xlabel('Time Step dt (s)', fontsize=11)
ax2.set_ylabel('Peclet Number (V·dz/D)', fontsize=11)
ax2.set_title('Peclet Number vs Time Step', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3)
ax2.legend()

# Plot 3: Diffusion Number
ax3.plot(dt_vals, Fo_vals, '^-', linewidth=2, markersize=8, color='purple')
ax3.axhline(0.5, color='red', linestyle='--', linewidth=2, label='Stability limit (explicit)')
ax3.set_xlabel('Time Step dt (s)', fontsize=11)
ax3.set_ylabel('Diffusion Number (D·dt/dz²)', fontsize=11)
ax3.set_title('Diffusion Number vs Time Step', fontsize=12, fontweight='bold')
ax3.grid(True, alpha=0.3)
ax3.legend()

# Plot 4: dt/dz² ratio
ax4.plot(dt_vals, dt_dz2_vals, 'd-', linewidth=2, markersize=8, color='red')
ax4.set_xlabel('Time Step dt (s)', fontsize=11)
ax4.set_ylabel('dt/dz^2 (s/m^2)', fontsize=11)
ax4.set_title('Temporal/Spatial Resolution Ratio', fontsize=12, fontweight='bold')
ax4.grid(True, alpha=0.3)
ax4.set_yscale('log')

plt.tight_layout()
plot_file = plot_path('stability_analysis.png')
plt.savefig(plot_file, dpi=150)
print(f"\nPlot saved as '{plot_file}'")

# Additional analysis
print("\n" + "=" * 80)
print("KEY INSIGHTS")
print("=" * 80)
print(f"\nSpatial step: dz = {dz:.4f} m ({dz*100:.2f} cm)")
print(f"This is relatively COARSE for typical bioretention modeling.")
print()

if any(r['Cr'] > 1.0 for r in results):
    print("WARNING: Courant number > 1 for some time steps!")
    print("  -> Explicit scheme may be unstable at small dt")
    print("  -> Crank-Nicolson (implicit) is unconditionally stable")
    print()

print(f"Peclet number ~ {Pe_vals[2]:.1f} (at base dt)")
if Pe_vals[2] > 2:
    print("  -> System is ADVECTION-DOMINATED")
    print("  -> Explicit scheme switches to upwind differencing")
    print("  -> Upwind is first-order accurate (more numerical diffusion)")
else:
    print("  -> System uses central differencing")

print()
print("Why small dt performs poorly:")
print(f"1. At dt=6s: dt/dz^2 = {dt_dz2_vals[0]:.1f} s/m^2")
print(f"2. At dt=36s: dt/dz^2 = {dt_dz2_vals[3]:.1f} s/m^2")
print()
print("   Small dt with large dz creates TEMPORAL OVERSAMPLING:")
print("   - Many time steps to cross a single spatial cell")
print("   - Accumulated truncation errors from coarse spatial grid")
print("   - Mass balance errors compound over many iterations")
print()
print("   Optimal balance achieved when dt and dz^2 are proportional!")
print("=" * 80)
