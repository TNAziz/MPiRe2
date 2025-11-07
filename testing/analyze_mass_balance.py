"""
import sys
Comprehensive mass balance analysis for bioretention model.

Analyzes conservation of mass by comparing:
- Total inflow volume
- Total outflow volume (overflow + infiltration + evapotranspiration)
- Change in storage (pond + filter + saturated zone)
- Mass balance error

Uses the resampled hydrograph for smooth, stable simulation.
"""
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, plot_path

# Read time step from geom.txt
geom_lines = input_path('geom.txt').read_text().splitlines()
dt = float(geom_lines[3])  # seconds

# Load input hydrograph
Qin = np.loadtxt(input_path("hydrograph_resampled.txt"))

# Load output files from the hydraulic model
try:
    # Main output file with time series data
    # Columns: t Qin Qover Qpf Qinfp Qfs Qhc Qet Qinfsz Qpipe hp s hsz unsat
    # Last column 'unsat' is text (yes/no), so we load only numeric columns
    output_data = np.loadtxt(output_path("OUTPUTC2.txt"), skiprows=1, usecols=range(13))

    # Extract columns based on OUTPUTC2.txt format
    time = output_data[:, 0]   # Time in seconds
    Qin_model = output_data[:, 1]  # Inflow (m³/s) - from model
    Qover = output_data[:, 2]  # Overflow (m³/s)
    Qpf = output_data[:, 3]    # Flow from pond to filter (m³/s)
    Qinfp = output_data[:, 4]  # Infiltration from pond to soil (m³/s)
    Qfs = output_data[:, 5]    # Flow from filter to saturated zone (m³/s)
    Qhc = output_data[:, 6]    # Horizontal capillary flow (m³/s)
    Qet = output_data[:, 7]    # Evapotranspiration (m³/s)
    Qinfsz = output_data[:, 8] # Infiltration from saturated zone (m³/s)
    Qpipe = output_data[:, 9]  # Pipe outflow (m³/s)
    hp = output_data[:, 10]    # Pond depth (m)
    s = output_data[:, 11]     # Filter saturation (-)
    hsz = output_data[:, 12]   # Saturated zone depth (m)

except FileNotFoundError:
    print("ERROR: OUTPUTC2.txt not found!")
    print("Please run BioretentionFieldCell2_LW.py first.")
    exit(1)

# Read geometry parameters for volume calculations
geom_data = np.loadtxt(input_path("geom.txt"))
design_data = np.loadtxt(input_path("design.txt"))

# From geom.txt
Abot = geom_data[0]  # Bottom area (m²)

# From design.txt (need to check design.ReadMe.txt for structure)
design_lines = input_path('design.txt').read_text().splitlines()
# Assuming design.txt contains the necessary parameters
# You may need to adjust indices based on actual file structure

print("=" * 80)
print("MASS BALANCE ANALYSIS - BIORETENTION MODEL")
print("Using Resampled Hydrograph (hydrograph_resampled.txt)")
print("=" * 80)

# Calculate volumes (integrate flows over time)
# Inflows
total_inflow = np.sum(Qin[:len(time)]) * dt  # m³

# Outflows
total_overflow = np.sum(Qover) * dt          # m³
total_infiltration = np.sum(Qinfp) * dt      # m³
total_ET = np.sum(Qet) * dt                  # m³
total_infsz = np.sum(Qinfsz) * dt            # m³
total_pipe = np.sum(Qpipe) * dt              # m³
total_outflow = total_overflow + total_infiltration + total_ET + total_infsz + total_pipe

# Storage changes (initial vs final)
# Note: Storage = pond volume + filter water + saturated zone water
# This is a simplified calculation - may need adjustment based on actual geometry

storage_initial = 0.0  # Assuming dry start
storage_final = (hp[-1] * Abot +  # Pond volume (simplified)
                 s[-1] * Abot * 0.762 * 0.4 +  # Filter water (assuming 40% porosity, 0.762m depth)
                 hsz[-1] * Abot * 0.3)  # Saturated zone (assuming 30% porosity)

storage_change = storage_final - storage_initial

# Mass balance
mass_balance_error = total_inflow - (total_outflow + storage_change)
mass_balance_error_pct = (mass_balance_error / total_inflow) * 100 if total_inflow > 0 else 0

print("\n" + "-" * 80)
print("VOLUME BUDGET (m³)")
print("-" * 80)
print(f"\nINFLOWS:")
print(f"  Total inflow:              {total_inflow:12.6f} m³")

print(f"\nOUTFLOWS:")
print(f"  Overflow:                  {total_overflow:12.6f} m3  ({total_overflow/total_inflow*100:6.2f}%)")
print(f"  Infiltration (pond->soil): {total_infiltration:12.6f} m3  ({total_infiltration/total_inflow*100:6.2f}%)")
print(f"  Evapotranspiration:        {total_ET:12.6f} m3  ({total_ET/total_inflow*100:6.2f}%)")
print(f"  Infiltration (sat. zone):  {total_infsz:12.6f} m3  ({total_infsz/total_inflow*100:6.2f}%)")
print(f"  Pipe outflow:              {total_pipe:12.6f} m3  ({total_pipe/total_inflow*100:6.2f}%)")
print(f"  Total outflow:             {total_outflow:12.6f} m3  ({total_outflow/total_inflow*100:6.2f}%)")

print(f"\nSTORAGE:")
print(f"  Initial storage:           {storage_initial:12.6f} m3")
print(f"  Final storage:             {storage_final:12.6f} m3")
print(f"  Storage change:            {storage_change:12.6f} m3  ({storage_change/total_inflow*100:6.2f}%)")

print(f"\nMASS BALANCE:")
print(f"  Error (In - Out - dS):     {mass_balance_error:12.6f} m3")
print(f"  Error percentage:          {mass_balance_error_pct:12.4f} %")

# Time series mass balance
cumulative_inflow = np.cumsum(Qin[:len(time)]) * dt
cumulative_outflow = np.cumsum(Qover + Qinfp + Qet + Qinfsz + Qpipe) * dt

print("\n" + "-" * 80)
print("ASSESSMENT")
print("-" * 80)
if abs(mass_balance_error_pct) < 0.1:
    print("[OK] EXCELLENT: Mass balance error < 0.1%")
    print("  The model conserves mass very well.")
elif abs(mass_balance_error_pct) < 1.0:
    print("[OK] GOOD: Mass balance error < 1.0%")
    print("  The model has acceptable mass conservation.")
elif abs(mass_balance_error_pct) < 5.0:
    print("[WARNING] FAIR: Mass balance error < 5.0%")
    print("  Some mass balance issues present - check storage calculation.")
else:
    print("[ERROR] POOR: Mass balance error > 5.0%")
    print("  Significant mass balance issues - review model formulation.")

print("\n" + "=" * 80)
print("Creating visualization...")
print("=" * 80)

# Create comprehensive visualization
fig = plt.figure(figsize=(16, 12))
gs = fig.add_gridspec(4, 2, hspace=0.3, wspace=0.3)

# Plot 1: Input hydrograph
ax1 = fig.add_subplot(gs[0, :])
ax1.plot(time / 3600, Qin[:len(time)] * 1000, 'b-', linewidth=2)
ax1.set_ylabel('Inflow (L/s)', fontsize=11)
ax1.set_title('Input Hydrograph (Resampled)', fontsize=12, fontweight='bold')
ax1.grid(True, alpha=0.3)
ax1.set_xlim([0, time[-1] / 3600])

# Plot 2: Outflow components
ax2 = fig.add_subplot(gs[1, :])
ax2.plot(time / 3600, Qover * 1000, 'r-', label='Overflow', linewidth=1.5)
ax2.plot(time / 3600, Qinfp * 1000, 'g-', label='Infiltration (pond)', linewidth=1.5)
ax2.plot(time / 3600, Qet * 1000, 'm-', label='Evapotranspiration', linewidth=1.5)
ax2.plot(time / 3600, Qinfsz * 1000, 'c-', label='Infiltration (sat. zone)', linewidth=1.5)
ax2.set_ylabel('Flow (L/s)', fontsize=11)
ax2.set_title('Outflow Components', fontsize=12, fontweight='bold')
ax2.legend(loc='upper right', ncol=4)
ax2.grid(True, alpha=0.3)
ax2.set_xlim([0, time[-1] / 3600])

# Plot 3: Cumulative volumes
ax3 = fig.add_subplot(gs[2, :])
ax3.plot(time / 3600, cumulative_inflow, 'b-', label='Cumulative Inflow', linewidth=2)
ax3.plot(time / 3600, cumulative_outflow, 'r-', label='Cumulative Outflow', linewidth=2)
ax3.fill_between(time / 3600, cumulative_inflow, cumulative_outflow,
                  alpha=0.3, color='yellow', label='Storage')
ax3.set_ylabel('Volume (m³)', fontsize=11)
ax3.set_xlabel('Time (hours)', fontsize=11)
ax3.set_title('Cumulative Water Balance', fontsize=12, fontweight='bold')
ax3.legend(loc='upper left')
ax3.grid(True, alpha=0.3)
ax3.set_xlim([0, time[-1] / 3600])

# Plot 4: Pond depth
ax4 = fig.add_subplot(gs[3, 0])
ax4.plot(time / 3600, hp * 100, 'b-', linewidth=2)
ax4.set_ylabel('Pond Depth (cm)', fontsize=11)
ax4.set_xlabel('Time (hours)', fontsize=11)
ax4.set_title('Pond Water Depth', fontsize=12, fontweight='bold')
ax4.grid(True, alpha=0.3)
ax4.set_xlim([0, time[-1] / 3600])

# Plot 5: Filter saturation
ax5 = fig.add_subplot(gs[3, 1])
ax5.plot(time / 3600, s * 100, 'g-', linewidth=2)
ax5.set_ylabel('Saturation (%)', fontsize=11)
ax5.set_xlabel('Time (hours)', fontsize=11)
ax5.set_title('Filter Media Saturation', fontsize=12, fontweight='bold')
ax5.grid(True, alpha=0.3)
ax5.set_xlim([0, time[-1] / 3600])
ax5.set_ylim([0, 105])

# Add mass balance text box
textstr = f'Mass Balance Error: {mass_balance_error_pct:.4f}%\n'
textstr += f'Total Inflow: {total_inflow:.4f} m³\n'
textstr += f'Total Outflow: {total_outflow:.4f} m³\n'
textstr += f'Storage Change: {storage_change:.4f} m³'
props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
ax3.text(0.02, 0.98, textstr, transform=ax3.transAxes, fontsize=10,
         verticalalignment='top', bbox=props)

plt.suptitle('Mass Balance Analysis - Bioretention Model with Resampled Hydrograph',
             fontsize=14, fontweight='bold', y=0.995)

output_file = plot_path("mass_balance_analysis.png")
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"\nVisualization saved to: {output_file}")

# Save numerical results to file
results_file = output_path("mass_balance_summary.txt")
with open(results_file, 'w') as f:
    f.write("=" * 80 + "\n")
    f.write("MASS BALANCE ANALYSIS - BIORETENTION MODEL\n")
    f.write("Using Resampled Hydrograph (hydrograph_resampled.txt)\n")
    f.write("=" * 80 + "\n\n")
    f.write("VOLUME BUDGET (m³)\n")
    f.write("-" * 80 + "\n")
    f.write(f"\nINFLOWS:\n")
    f.write(f"  Total inflow:              {total_inflow:12.6f} m³\n\n")
    f.write(f"OUTFLOWS:\n")
    f.write(f"  Overflow:                  {total_overflow:12.6f} m3  ({total_overflow/total_inflow*100:6.2f}%)\n")
    f.write(f"  Infiltration (pond->soil): {total_infiltration:12.6f} m3  ({total_infiltration/total_inflow*100:6.2f}%)\n")
    f.write(f"  Evapotranspiration:        {total_ET:12.6f} m3  ({total_ET/total_inflow*100:6.2f}%)\n")
    f.write(f"  Infiltration (sat. zone):  {total_infsz:12.6f} m3  ({total_infsz/total_inflow*100:6.2f}%)\n")
    f.write(f"  Pipe outflow:              {total_pipe:12.6f} m3  ({total_pipe/total_inflow*100:6.2f}%)\n")
    f.write(f"  Total outflow:             {total_outflow:12.6f} m3  ({total_outflow/total_inflow*100:6.2f}%)\n\n")
    f.write(f"STORAGE:\n")
    f.write(f"  Initial storage:           {storage_initial:12.6f} m3\n")
    f.write(f"  Final storage:             {storage_final:12.6f} m3\n")
    f.write(f"  Storage change:            {storage_change:12.6f} m3  ({storage_change/total_inflow*100:6.2f}%)\n\n")
    f.write(f"MASS BALANCE:\n")
    f.write(f"  Error (In - Out - dS):     {mass_balance_error:12.6f} m3\n")
    f.write(f"  Error percentage:          {mass_balance_error_pct:12.4f} %\n")

print(f"Results summary saved to: {results_file}")
print("\nAnalysis complete!")

plt.show()
