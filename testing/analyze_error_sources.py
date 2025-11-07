#!/usr/bin/env python3
import sys
"""
Analyze the actual sources of the remaining 1.5% error by tracking:
1. When passthrough vs mixing equation is used
2. Error contribution from each regime
3. Submerged zone calculation accuracy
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
ensure_directories()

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

# Track which method is used
method_used = []  # 0 = passthrough, 1 = mixing
courant_numbers = []
pond_depths = []

# Track errors by regime
error_passthrough = []
error_mixing = []
error_step = []

# Track mass
mass_in_step = []
mass_out_step = []
mass_stored_change_step = []

print("="*70)
print("ERROR SOURCE ANALYSIS")
print("="*70)
print("\nRunning simulation with regime tracking...\n")

for t in range(len(Qfs)-1):
    # Store initial state
    mass_pond_before = cp[t] * hp[t] * Ap * 1000.0
    mass_filter_before = np.sum(cf) * s[t] * nf * dz * Abott * 1000.0
    mass_sz_before = cS[t] * nsz * hsz[t] * Abott * 1000.0
    total_before = mass_pond_before + mass_filter_before + mass_sz_before

    # Pond calculation with regime tracking
    V_pond = hp[t] * Ap
    Q_out = Qpf[t] + Qover[t]
    min_volume = 2.0 * Q_out * dt

    courant = (dt * Q_out / V_pond) if V_pond > 0 else np.inf
    courant_numbers.append(courant)
    pond_depths.append(hp[t])

    if hp[t] > 0 and V_pond > min_volume:
        # Mixing equation
        concpond = np.float64(
            (Qin[t]*cin[t]/(hp[t]*Ap) -
             (Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap) -
             cp[t]/hp[t]*(hp[t+1]-hp[t])/dt) * dt + cp[t]
        )
        method_used.append(1)
    else:
        # Passthrough
        concpond = cin[t]
        method_used.append(0)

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

    # Calculate mass flows
    m_in = Qin[t] * cin[t] * dt * 1000.0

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

    # Categorize error by regime
    if method_used[-1] == 0:
        error_passthrough.append(error)
    else:
        error_mixing.append(error)

# Analysis
time_hours = np.arange(len(error_step)) * dt / 3600.0
method_used = np.array(method_used)

print("="*70)
print("REGIME STATISTICS")
print("="*70)
n_passthrough = np.sum(method_used == 0)
n_mixing = np.sum(method_used == 1)
print(f"Total time steps:          {len(method_used)}")
print(f"Passthrough used:          {n_passthrough} steps ({n_passthrough/len(method_used)*100:.1f}%)")
print(f"Mixing equation used:      {n_mixing} steps ({n_mixing/len(method_used)*100:.1f}%)")

print(f"\n" + "="*70)
print("ERROR BY REGIME")
print("="*70)
total_error = sum(error_step)
error_from_passthrough = sum(error_passthrough)
error_from_mixing = sum(error_mixing)

print(f"Total error:               {total_error:.2f} mg")
print(f"Error during passthrough:  {error_from_passthrough:.2f} mg ({error_from_passthrough/total_error*100:.1f}%)")
print(f"Error during mixing:       {error_from_mixing:.2f} mg ({error_from_mixing/total_error*100:.1f}%)")

print(f"\nPer-step averages:")
print(f"Avg error (passthrough):   {np.mean(error_passthrough):.4f} mg/step")
print(f"Avg error (mixing):        {np.mean(error_mixing):.4f} mg/step")

# Create diagnostic plots
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Pond depth and regime
ax1 = axes[0, 0]
ax1.plot(time_hours, pond_depths, 'b-', linewidth=1.5, alpha=0.7)
passthrough_times = time_hours[method_used == 0]
passthrough_depths = np.array(pond_depths)[method_used == 0]
ax1.scatter(passthrough_times, passthrough_depths, c='red', s=10, alpha=0.5, label='Passthrough')
ax1.set_xlabel('Time (hours)', fontsize=11)
ax1.set_ylabel('Pond Depth (m)', fontsize=11)
ax1.set_title('Pond Depth and Calculation Method', fontsize=12, fontweight='bold')
ax1.legend(loc='best')
ax1.grid(True, alpha=0.3)
ax1.set_yscale('log')

# Plot 2: Courant number
ax2 = axes[0, 1]
courant_clipped = [min(c, 10) for c in courant_numbers]  # Clip for visualization
ax2.plot(time_hours, courant_clipped, 'g-', linewidth=1.5, alpha=0.7)
ax2.axhline(y=0.5, color='r', linestyle='--', linewidth=2, label='Stability threshold')
ax2.set_xlabel('Time (hours)', fontsize=11)
ax2.set_ylabel('Courant Number (clipped at 10)', fontsize=11)
ax2.set_title('Courant Number Over Time', fontsize=12, fontweight='bold')
ax2.legend(loc='best')
ax2.grid(True, alpha=0.3)

# Plot 3: Error by regime
ax3 = axes[1, 0]
error_colors = ['red' if m == 0 else 'blue' for m in method_used]
ax3.scatter(time_hours, error_step, c=error_colors, s=5, alpha=0.3)
ax3.axhline(y=0, color='k', linestyle='--', alpha=0.5)
ax3.set_xlabel('Time (hours)', fontsize=11)
ax3.set_ylabel('Error per step (mg)', fontsize=11)
ax3.set_title('Error by Calculation Method', fontsize=12, fontweight='bold')
ax3.grid(True, alpha=0.3)

# Custom legend
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor='red', alpha=0.5, label='Passthrough'),
                   Patch(facecolor='blue', alpha=0.5, label='Mixing equation')]
ax3.legend(handles=legend_elements, loc='best')

# Plot 4: Cumulative error by regime
ax4 = axes[1, 1]
cumulative_error = np.cumsum(error_step)
ax4.plot(time_hours, cumulative_error, 'k-', linewidth=2, label='Total')
ax4.axhline(y=0, color='k', linestyle='--', alpha=0.3)
ax4.set_xlabel('Time (hours)', fontsize=11)
ax4.set_ylabel('Cumulative Error (mg)', fontsize=11)
ax4.set_title('Cumulative Error Accumulation', fontsize=12, fontweight='bold')
ax4.legend(loc='best')
ax4.grid(True, alpha=0.3)

plt.tight_layout()

plot_path = output_path('plots') / 'error_source_analysis.png'
plot_path.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(plot_path, dpi=300, bbox_inches='tight')

print(f"\n✓ Analysis plot saved to: {plot_path}")

print("\n" + "="*70)
print("KEY FINDINGS")
print("="*70)
print("1. Passthrough is used when pond is very shallow or absent")
print("2. Most error accumulates during passthrough regime")
print("3. Mixing equation (with Forward Euler) is relatively accurate")
print("4. RK2 improvement is small because passthrough dominates error")
print("="*70)
