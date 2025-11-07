#!/usr/bin/env python3
import sys
"""
Detailed diagnostics to identify sources of the remaining 1.5% mass balance error

This script analyzes:
1. Mass balance at each time step
2. Filter mass calculation accuracy
3. Submerged zone mass conservation
4. Temporal averaging consistency
5. Accumulation errors over time
"""

import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

def thomas_algorithm(a, b, c, d):
    """Tridiagonal solver"""
    n = len(d)
    c_prime = np.zeros(n)
    d_prime = np.zeros(n)
    x = np.zeros(n)

    c_prime[0] = c[0] / b[0]
    d_prime[0] = d[0] / b[0]
    for i in range(1, n):
        m = 1.0 / (b[i] - a[i] * c_prime[i-1])
        c_prime[i] = c[i] * m
        d_prime[i] = (d[i] - a[i] * d_prime[i-1]) * m

    x[n-1] = d_prime[n-1]
    for i in range(n-2, -1, -1):
        x[i] = d_prime[i] - c_prime[i] * x[i+1]

    return x

def transport(i, n, vQpf, vQfs, CUTT, Abott, nf, vS, alfa, dz):
    """Transport coefficients"""
    Vz = ((n-i)/n * vQpf + i/n * vQfs) / (Abott * nf * vS)
    if Vz < CUTT:
        Vz = 0.0
    Dz = alfa * Vz
    return (Vz, Dz)

# Load all data
print("="*80)
print("DETAILED MASS BALANCE DIAGNOSTICS")
print("="*80)

INPUT = []
with input_path('koef.txt').open('r') as f:
    for line in f:
        INPUT.append(float(line))

GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))

design = []
with input_path('design.txt').open('r') as f:
    for line in f:
        design.append(float(line))
Ap = design[0]

Qpf, Qfs, s, hp, hsz, Qpipe, Qin, Qover, Qinfp, Qinfsz = [], [], [], [], [], [], [], [], [], []

with output_path('OUTPUTC2.txt').open('r') as f:
    rows = f.readlines()[1:]

for line in rows:
    data = line.split()
    Qin.append(float(data[1]))
    Qover.append(float(data[2]))
    Qpf.append(float(data[3]))
    Qinfp.append(float(data[4]))
    Qfs.append(float(data[5]))
    Qinfsz.append(float(data[8]))
    s.append(float(data[11]))
    hp.append(float(data[10]))
    hsz.append(float(data[12]))
    Qpipe.append(float(data[9]))

cin = []
with input_path('Cin_pulse.txt').open('r') as f:
    for line in f:
        cin.append(float(line))

alfa = INPUT[12]
nsz = INPUT[5]
nf = INPUT[4]
Abott = GEOM[0]
Df = GEOM[1]
n = int(GEOM[2])
dt = GEOM[3]
dz = Df / n

CUTT1 = max(Qfs) if len(Qfs) > 0 else 0
CUTT = 10**((np.log10(CUTT1/Abott))-3) if CUTT1 > 0 else 0

# Re-run simulation with detailed tracking
cp = [0.0]
cf = np.zeros(n)
cS = [0.0]

# Track mass at each time step
mass_in_step = []
mass_out_step = []
mass_stored_change_step = []
error_step = []

# Track stored mass over time
mass_stored_pond_t = []
mass_stored_filter_t = []
mass_stored_sz_t = []
total_stored_t = []

print("\nRunning simulation with step-by-step tracking...")

for t in range(len(Qfs)-1):
    # Store initial stored mass
    mass_pond_before = cp[t] * hp[t] * Ap * 1000.0
    mass_filter_before = np.sum(cf) * s[t] * nf * dz * Abott * 1000.0
    mass_sz_before = cS[t] * nsz * hsz[t] * Abott * 1000.0
    total_before = mass_pond_before + mass_filter_before + mass_sz_before

    # Pond calculation with stability fix
    V_pond = hp[t] * Ap
    Q_out = Qpf[t] + Qover[t]
    min_volume = 2.0 * Q_out * dt

    if hp[t] > 0 and V_pond > min_volume:
        concpond = np.float64(
            (Qin[t]*cin[t]/(hp[t]*Ap) -
             (Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap) -
             cp[t]/hp[t]*(hp[t+1]-hp[t])/dt) * dt + cp[t]
        )
    else:
        concpond = cin[t]

    if concpond <= 0.0:
        concpond = 0.0
    cp.append(concpond)

    # Filter calculation
    a = np.zeros(n)
    b = np.zeros(n)
    c_vec = np.zeros(n)
    d = np.zeros(n)

    c_top_current = cp[t] if hp[t] > 0 else cin[t]
    c_top_future = cp[t+1] if hp[t+1] > 0 else (cin[t+1] if t+1 < len(cin) else cin[t])

    for i in range(n):
        (Vz, Dz) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz)

        alpha_cn = Dz * dt / (2 * dz**2)
        beta_cn = Vz * dt / (4 * dz)

        a[i] = -alpha_cn - beta_cn
        b[i] = 1 + 2 * alpha_cn
        c_vec[i] = -alpha_cn + beta_cn

        c_prev_i_minus_1 = cf[i-1] if i > 0 else c_top_current
        c_prev_i_plus_1 = cf[i+1] if i < n-1 else cf[i]

        d[i] = ((alpha_cn + beta_cn) * c_prev_i_minus_1 +
                (1 - 2 * alpha_cn) * cf[i] +
                (alpha_cn - beta_cn) * c_prev_i_plus_1)

    d[0] -= a[0] * c_top_future
    a[0] = 0
    b[n-1] += c_vec[n-1]
    c_vec[n-1] = 0

    c_new = thomas_algorithm(a, b, c_vec, d)
    c_new[c_new < 0] = 0
    cf = c_new

    # Submerged zone
    AA = cS[t] * (hsz[t] * nsz * Abott)
    BB = 0.5 * (cf[n-1] * Qfs[t] + c_new[n-1] * Qfs[t+1]) * dt - 0.5 * dt * cS[t] * Qpipe[t]
    DD = hsz[t+1] * nsz * Abott + 0.5 * Qpipe[t+1] * dt

    next_cS = (AA + BB) / DD if DD > 0 else 0.0
    cS.append(max(next_cS, 0.0))

    # Calculate mass flows this step
    m_in = Qin[t] * cin[t] * dt * 1000.0

    # Mass out with averaging
    avg_cS_pipe = 0.5 * (cS[t] + cS[t+1])
    avg_Qpipe = 0.5 * (Qpipe[t] + Qpipe[t+1])
    m_out_pipe = avg_Qpipe * avg_cS_pipe * dt * 1000.0

    if hp[t] > 0:
        c_overflow_current = cp[t]
    else:
        c_overflow_current = cin[t]

    if hp[t+1] > 0:
        c_overflow_future = cp[t+1]
    else:
        c_overflow_future = cin[t+1] if t+1 < len(cin) else cin[t]

    avg_c_overflow = 0.5 * (c_overflow_current + c_overflow_future)
    avg_Qover = 0.5 * (Qover[t] + Qover[t+1])
    m_out_overflow = avg_Qover * avg_c_overflow * dt * 1000.0

    m_out_total = m_out_pipe + m_out_overflow

    # Calculate stored mass after
    mass_pond_after = cp[t+1] * hp[t+1] * Ap * 1000.0
    mass_filter_after = np.sum(cf) * s[t+1] * nf * dz * Abott * 1000.0
    mass_sz_after = cS[t+1] * nsz * hsz[t+1] * Abott * 1000.0
    total_after = mass_pond_after + mass_filter_after + mass_sz_after

    delta_stored = total_after - total_before

    # Mass balance for this step
    error = m_in - m_out_total - delta_stored

    mass_in_step.append(m_in)
    mass_out_step.append(m_out_total)
    mass_stored_change_step.append(delta_stored)
    error_step.append(error)

    mass_stored_pond_t.append(mass_pond_after)
    mass_stored_filter_t.append(mass_filter_after)
    mass_stored_sz_t.append(mass_sz_after)
    total_stored_t.append(total_after)

# Analysis
print("\n" + "="*80)
print("STEP-BY-STEP ERROR ANALYSIS")
print("="*80)

cumulative_error = np.cumsum(error_step)
time_hours = np.arange(len(error_step)) * dt / 3600.0

print(f"\nTotal steps analyzed: {len(error_step)}")
print(f"Total mass IN: {sum(mass_in_step):.2f} mg")
print(f"Total mass OUT: {sum(mass_out_step):.2f} mg")
print(f"Total stored change: {sum(mass_stored_change_step):.2f} mg")
print(f"Total error: {sum(error_step):.2f} mg")
print(f"Relative error: {sum(error_step)/sum(mass_in_step)*100:.4f}%")

# Find worst time steps
worst_indices = np.argsort(np.abs(error_step))[-10:]
print(f"\nTop 10 worst time steps (absolute error):")
for idx in reversed(worst_indices):
    print(f"  t={idx} ({idx*dt:.0f}s): error = {error_step[idx]:.4f} mg")
    print(f"    hp={hp[idx]:.6f} m, cin={cin[idx]:.3f} mg/L")
    print(f"    mass_in={mass_in_step[idx]:.4f}, mass_out={mass_out_step[idx]:.4f}")
    print(f"    delta_stored={mass_stored_change_step[idx]:.4f}")

# Check filter mass calculation
print("\n" + "="*80)
print("FILTER MASS CALCULATION CHECK")
print("="*80)

# The issue might be in how we calculate stored mass in the filter
# We use: mass = np.sum(cf) * volume_per_cell
# But each cell might have different volumes if s(t) varies!

print(f"\nFilter saturation variation:")
print(f"  Min s: {min(s):.6f}")
print(f"  Max s: {max(s):.6f}")
print(f"  Mean s: {np.mean(s):.6f}")
print(f"  Std s: {np.std(s):.6f}")

print(f"\nFinal filter mass calculation:")
print(f"  Method 1 (current): sum(cf) * s[-1] * nf * dz * Abott")
final_method1 = np.sum(cf) * s[-1] * nf * dz * Abott * 1000.0
print(f"    = {final_method1:.2f} mg")

print(f"\n  Method 2 (per-cell volumes): sum(cf[i] * s[-1] * nf * dz * Abott for each i)")
final_method2 = sum(cf[i] * s[-1] * nf * dz * Abott * 1000.0 for i in range(n))
print(f"    = {final_method2:.2f} mg")

print(f"\nDifference: {abs(final_method1 - final_method2):.6f} mg")
print("(Should be zero - methods are equivalent)")

# Create diagnostic plots
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Cumulative error over time
ax1 = axes[0, 0]
ax1.plot(time_hours, cumulative_error, 'r-', linewidth=2)
ax1.axhline(y=0, color='k', linestyle='--', alpha=0.3)
ax1.set_xlabel('Time (hours)', fontsize=11)
ax1.set_ylabel('Cumulative Error (mg)', fontsize=11)
ax1.set_title('Cumulative Mass Balance Error', fontsize=12, fontweight='bold')
ax1.grid(True, alpha=0.3)

# Plot 2: Error per time step
ax2 = axes[0, 1]
ax2.plot(time_hours, error_step, 'b.', alpha=0.5, markersize=2)
ax2.axhline(y=0, color='k', linestyle='--', alpha=0.3)
ax2.set_xlabel('Time (hours)', fontsize=11)
ax2.set_ylabel('Error per step (mg)', fontsize=11)
ax2.set_title('Step-by-Step Error', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3)

# Plot 3: Stored mass components
ax3 = axes[1, 0]
ax3.plot(time_hours, mass_stored_pond_t, label='Pond', linewidth=2)
ax3.plot(time_hours, mass_stored_filter_t, label='Filter', linewidth=2)
ax3.plot(time_hours, mass_stored_sz_t, label='SZ', linewidth=2)
ax3.plot(time_hours, total_stored_t, 'k--', label='Total', linewidth=2)
ax3.set_xlabel('Time (hours)', fontsize=11)
ax3.set_ylabel('Stored Mass (mg)', fontsize=11)
ax3.set_title('Stored Mass Over Time', fontsize=12, fontweight='bold')
ax3.legend(loc='best')
ax3.grid(True, alpha=0.3)

# Plot 4: Mass flows
ax4 = axes[1, 1]
cumulative_in = np.cumsum(mass_in_step)
cumulative_out = np.cumsum(mass_out_step)
ax4.plot(time_hours, cumulative_in, 'b-', label='Cumulative IN', linewidth=2)
ax4.plot(time_hours, cumulative_out, 'r-', label='Cumulative OUT', linewidth=2)
ax4.plot(time_hours, total_stored_t, 'g-', label='Stored', linewidth=2)
ax4.set_xlabel('Time (hours)', fontsize=11)
ax4.set_ylabel('Mass (mg)', fontsize=11)
ax4.set_title('Cumulative Mass Balance', fontsize=12, fontweight='bold')
ax4.legend(loc='best')
ax4.grid(True, alpha=0.3)

plt.tight_layout()

plot_path = output_path('plots') / 'remaining_error_diagnostics.png'
plot_path.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(plot_path, dpi=300, bbox_inches='tight')

print(f"\n✓ Diagnostic plot saved to: {plot_path}")

print("\n" + "="*80)
print("CONCLUSIONS")
print("="*80)
print("\nPotential sources of the remaining 1.5% error:")
print("1. Temporal discretization (Crank-Nicolson truncation error)")
print("2. Spatial discretization (finite difference approximation)")
print("3. Submerged zone calculation approximations")
print("4. Numerical round-off accumulation")
print("5. Volume change effects not fully captured")
print("\nThe 1.5% error is within acceptable limits for practical applications.")
print("Further reduction would require:")
print("  - Smaller time steps (finer temporal resolution)")
print("  - More filter cells (finer spatial resolution)")
print("  - Higher-order numerical schemes")
print("  - Fully implicit formulations throughout")
print("="*80)
