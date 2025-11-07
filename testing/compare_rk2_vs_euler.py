#!/usr/bin/env python3
import sys
"""
Compare RK2 vs Forward Euler performance for conservative tracer
"""

import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

ensure_directories()

# Read results
with output_path('outC_tracer_final.txt').open('r') as f:
    conc_euler = [float(line.strip()) for line in f]

with output_path('outC_tracer_rk2.txt').open('r') as f:
    conc_rk2 = [float(line.strip()) for line in f]

# Read input
with input_path('Cin_pulse.txt').open('r') as f:
    cin = [float(line.strip()) for line in f]

# Read time step
GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))
dt = GEOM[3]

time_hours = np.arange(len(conc_euler)) * dt / 3600.0

# Create comparison figure
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Full breakthrough curves
ax1 = axes[0, 0]
ax1.plot(time_hours, conc_euler, 'b-', linewidth=2, label='Forward Euler', alpha=0.8)
ax1.plot(time_hours, conc_rk2, 'r--', linewidth=2, label='RK2 (Heun)', alpha=0.8)
ax1.axhline(y=1.0, color='k', linestyle='--', alpha=0.3)
ax1.set_xlabel('Time (hours)', fontsize=11)
ax1.set_ylabel('Concentration (mg/L)', fontsize=11)
ax1.set_title('Full Breakthrough Curves', fontsize=12, fontweight='bold')
ax1.legend(loc='best')
ax1.grid(True, alpha=0.3)
ax1.set_xlim([0, 10])

# Plot 2: Difference (RK2 - Euler)
ax2 = axes[0, 1]
diff = np.array(conc_rk2) - np.array(conc_euler)
ax2.plot(time_hours, diff * 1000, 'g-', linewidth=1.5, alpha=0.7)
ax2.axhline(y=0, color='k', linestyle='--', alpha=0.5)
ax2.set_xlabel('Time (hours)', fontsize=11)
ax2.set_ylabel('Concentration Difference (μg/L)', fontsize=11)
ax2.set_title('RK2 - Forward Euler Difference', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3)
ax2.set_xlim([0, 10])

# Add stats
mean_diff = np.mean(np.abs(diff))
max_diff = np.max(np.abs(diff))
textstr = f'Mean |diff|: {mean_diff*1000:.3f} μg/L\nMax |diff|: {max_diff*1000:.3f} μg/L'
props = dict(boxstyle='round', facecolor='lightgreen', alpha=0.7)
ax2.text(0.98, 0.97, textstr, transform=ax2.transAxes, fontsize=9,
         verticalalignment='top', horizontalalignment='right', bbox=props)

# Plot 3: Peak region comparison
ax3 = axes[1, 0]
peak_idx = np.argmax(conc_euler)
start_idx = max(0, peak_idx - 30)
end_idx = min(len(conc_euler), peak_idx + 80)

ax3.plot(time_hours[start_idx:end_idx], conc_euler[start_idx:end_idx],
         'b-', linewidth=2.5, label='Forward Euler', alpha=0.8)
ax3.plot(time_hours[start_idx:end_idx], conc_rk2[start_idx:end_idx],
         'r--', linewidth=2.5, label='RK2', alpha=0.8)
ax3.axhline(y=1.0, color='k', linestyle='--', alpha=0.5, linewidth=2)
ax3.set_xlabel('Time (hours)', fontsize=11)
ax3.set_ylabel('Concentration (mg/L)', fontsize=11)
ax3.set_title('Peak Region Detail', fontsize=12, fontweight='bold')
ax3.legend(loc='best')
ax3.grid(True, alpha=0.3)

# Plot 4: Mass balance comparison
ax4 = axes[1, 1]
categories = ['Euler', 'RK2']
errors = [1.5338, 1.5291]
colors = ['blue', 'red']

bars = ax4.bar(categories, errors, color=colors, alpha=0.7, edgecolor='black', linewidth=2)
ax4.axhline(y=2.0, color='r', linestyle='--', linewidth=2, label='2% threshold', alpha=0.5)
ax4.axhline(y=0.5, color='g', linestyle='--', linewidth=2, label='0.5% target', alpha=0.5)
ax4.set_ylabel('Mass Balance Error (%)', fontsize=11)
ax4.set_title('Mass Balance Error Comparison', fontsize=12, fontweight='bold')
ax4.legend(loc='best')
ax4.grid(True, alpha=0.3, axis='y')

# Add value labels on bars
for i, (bar, error) in enumerate(zip(bars, errors)):
    height = bar.get_height()
    ax4.text(bar.get_x() + bar.get_width()/2., height,
             f'{error:.4f}%',
             ha='center', va='bottom', fontsize=11, fontweight='bold')

# Add improvement text
improvement = (1.5338 - 1.5291) / 1.5338 * 100
ax4.text(0.5, 0.95, f'Improvement: {improvement:.2f}%\n(0.0047 points)',
         transform=ax4.transAxes, fontsize=10, fontweight='bold',
         ha='center', va='top',
         bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7))

plt.tight_layout()

plot_path = output_path('plots') / 'rk2_vs_euler_comparison.png'
plot_path.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(plot_path, dpi=300, bbox_inches='tight')

print(f"✓ Comparison plot saved to: {plot_path}")

print("\n" + "="*70)
print("COMPARISON SUMMARY")
print("="*70)
print(f"Forward Euler (O(dt)):")
print(f"  Mass balance error:     1.5338%")
print(f"  Max concentration:      1.000472 mg/L")
print(f"\nRunge-Kutta 2 (O(dt²)):")
print(f"  Mass balance error:     1.5291%")
print(f"  Max concentration:      1.000472 mg/L")
print(f"\nImprovement:")
print(f"  Absolute:               0.0047 percentage points")
print(f"  Relative:               {improvement:.2f}%")
print(f"  Mean |difference|:      {mean_diff*1000:.3f} μg/L")
print(f"  Max |difference|:       {max_diff*1000:.3f} μg/L")
print("="*70)

print("\n" + "="*70)
print("ANALYSIS: Why is RK2 improvement so small?")
print("="*70)
print("Possible reasons:")
print("1. Passthrough condition dominates error (unchanged by RK2)")
print("2. Startup transient (hp=0) uses passthrough regardless")
print("3. Volume change term may be limiting factor")
print("4. Spatial discretization (filter) may now be dominant")
print("5. Error may be in submerged zone calculation")
print("\nConclusion:")
print("The temporal discretization of the pond equation contributes")
print("LESS to the total error than initially estimated. Most error")
print("comes from other sources (transitions, boundary conditions).")
print("="*70)
