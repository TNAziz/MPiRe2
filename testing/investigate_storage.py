"""
import sys
Detailed investigation of storage calculation and mass balance.

This script performs a comprehensive analysis of water storage in all compartments
and tracks mass balance at each timestep to identify where errors accumulate.
"""
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, plot_path

# Read time step
geom_lines = input_path('geom.txt').read_text().splitlines()
dt = float(geom_lines[3])  # seconds

# Read geometry parameters
geom_data = np.loadtxt(input_path("geom.txt"))
design_data = np.loadtxt(input_path("design.txt"))
koef_data = np.loadtxt(input_path("koef.txt"))

# Extract parameters with proper names
Abot = geom_data[0]  # Bottom area (m²) = 13.0275 m²
Df = geom_data[1]    # Filter depth (m) = 0.50 m
n_cells = int(geom_data[2])  # Number of cells = 10

# From design.txt (based on ReadMe)
Ap = design_data[0]   # Pond area (m²)
As = design_data[1]   # Surface area (m²)
Af = design_data[2]   # Filter area (m²)
hp_design = design_data[3]  # Design pond depth (m) - NOTE: This is 0!
h_maxWSUD = design_data[4]  # Max pond depth (m)
h_W = design_data[5]   # Weir height (m)
D_sz = design_data[6]  # Saturated zone depth (m)
Df_design = design_data[7]  # Filter depth from design (m)
h_pipe = design_data[8]  # Pipe elevation (m)

# From koef.txt (based on ReadMe)
neff = koef_data[4]  # Filter porosity (effective)
nsz = koef_data[5]   # Saturated zone porosity
Sfc = koef_data[6]   # Field capacity saturation
Ss = koef_data[7]    # Stress saturation
Sh = koef_data[8]    # Hygroscopic saturation

print("=" * 80)
print("STORAGE CALCULATION INVESTIGATION")
print("=" * 80)

print("\nGEOMETRY PARAMETERS:")
print(f"  Pond area (Ap):              {Ap:.4f} m2")
print(f"  Filter area (Af):            {Af:.4f} m2")
print(f"  Filter depth (Df):           {Df_design:.4f} m")
print(f"  Saturated zone depth (Dsz):  {D_sz:.4f} m")
print(f"  Max pond depth:              {h_maxWSUD:.4f} m")

print("\nPOROSITY PARAMETERS:")
print(f"  Filter porosity (neff):      {neff:.4f}")
print(f"  Saturated zone porosity (nsz): {nsz:.4f}")
print(f"  Field capacity (Sfc):        {Sfc:.4f}")
print(f"  Hygroscopic (Sh):            {Sh:.4f}")

# Load model output
output_data = np.loadtxt(output_path("OUTPUTC2.txt"), skiprows=1, usecols=range(13))

time = output_data[:, 0]
Qin = output_data[:, 1]
Qover = output_data[:, 2]
Qpf = output_data[:, 3]
Qinfp = output_data[:, 4]
Qfs = output_data[:, 5]
Qhc = output_data[:, 6]
Qet = output_data[:, 7]
Qinfsz = output_data[:, 8]
Qpipe = output_data[:, 9]
hp = output_data[:, 10]
s = output_data[:, 11]
hsz = output_data[:, 12]

print("\n" + "=" * 80)
print("STORAGE CALCULATION AT EACH TIMESTEP")
print("=" * 80)

# Calculate storage at each timestep
n_steps = len(time)

# Initialize storage arrays
V_pond = np.zeros(n_steps)
V_filter = np.zeros(n_steps)
V_satzone = np.zeros(n_steps)
V_total = np.zeros(n_steps)

for i in range(n_steps):
    # Pond storage (simple rectangular assumption)
    V_pond[i] = hp[i] * Ap

    # Filter storage (saturation * porosity * volume)
    # Water content in filter = saturation * porosity * filter_volume
    V_filter[i] = s[i] * neff * Af * Df_design

    # Saturated zone storage
    # Water in saturated zone = depth * porosity * area
    V_satzone[i] = hsz[i] * nsz * Af

    # Total storage
    V_total[i] = V_pond[i] + V_filter[i] + V_satzone[i]

print(f"\nINITIAL CONDITIONS (t=0):")
print(f"  Pond depth:           {hp[0]:.6f} m")
print(f"  Pond volume:          {V_pond[0]:.6f} m3")
print(f"  Filter saturation:    {s[0]:.6f} (-)")
print(f"  Filter volume:        {V_filter[0]:.6f} m3")
print(f"  Sat zone depth:       {hsz[0]:.6f} m")
print(f"  Sat zone volume:      {V_satzone[0]:.6f} m3")
print(f"  TOTAL storage:        {V_total[0]:.6f} m3")

print(f"\nFINAL CONDITIONS (t={time[-1]/3600:.2f} hr):")
print(f"  Pond depth:           {hp[-1]:.6f} m")
print(f"  Pond volume:          {V_pond[-1]:.6f} m3")
print(f"  Filter saturation:    {s[-1]:.6f} (-)")
print(f"  Filter volume:        {V_filter[-1]:.6f} m3")
print(f"  Sat zone depth:       {hsz[-1]:.6f} m")
print(f"  Sat zone volume:      {V_satzone[-1]:.6f} m3")
print(f"  TOTAL storage:        {V_total[-1]:.6f} m3")

print(f"\nSTORAGE CHANGES:")
print(f"  Pond:                 {V_pond[-1] - V_pond[0]:+.6f} m3")
print(f"  Filter:               {V_filter[-1] - V_filter[0]:+.6f} m3")
print(f"  Saturated zone:       {V_satzone[-1] - V_satzone[0]:+.6f} m3")
print(f"  TOTAL change:         {V_total[-1] - V_total[0]:+.6f} m3")

# Cumulative mass balance at each timestep
cumulative_inflow = np.cumsum(Qin) * dt
cumulative_outflow = np.cumsum(Qover + Qinfp + Qet + Qinfsz + Qpipe) * dt
storage_change = V_total - V_total[0]

# Mass balance error at each timestep
mass_balance_error = cumulative_inflow - cumulative_outflow - storage_change
mass_balance_error_pct = (mass_balance_error / (cumulative_inflow + 1e-10)) * 100

print("\n" + "=" * 80)
print("CUMULATIVE MASS BALANCE")
print("=" * 80)
print(f"  Total inflow:         {cumulative_inflow[-1]:.6f} m3")
print(f"  Total outflow:        {cumulative_outflow[-1]:.6f} m3")
print(f"  Storage change:       {storage_change[-1]:.6f} m3")
print(f"  Mass balance error:   {mass_balance_error[-1]:.6f} m3")
print(f"  Error percentage:     {mass_balance_error_pct[-1]:.4f} %")

# Find when error is largest
max_error_idx = np.argmax(np.abs(mass_balance_error))
print(f"\nMAX ERROR OCCURS AT:")
print(f"  Time:                 {time[max_error_idx]/3600:.2f} hours")
print(f"  Error:                {mass_balance_error[max_error_idx]:.6f} m3")
print(f"  Error %:              {mass_balance_error_pct[max_error_idx]:.4f} %")

# Create detailed visualization
fig = plt.figure(figsize=(16, 14))
gs = fig.add_gridspec(5, 2, hspace=0.35, wspace=0.3)

# Plot 1: Storage components over time
ax1 = fig.add_subplot(gs[0, :])
ax1.plot(time/3600, V_pond, 'b-', label='Pond', linewidth=2)
ax1.plot(time/3600, V_filter, 'g-', label='Filter', linewidth=2)
ax1.plot(time/3600, V_satzone, 'c-', label='Saturated zone', linewidth=2)
ax1.plot(time/3600, V_total, 'r-', label='Total storage', linewidth=2.5)
ax1.set_ylabel('Storage (m3)', fontsize=11)
ax1.set_title('Water Storage in Each Compartment', fontsize=12, fontweight='bold')
ax1.legend(loc='upper left')
ax1.grid(True, alpha=0.3)
ax1.set_xlim([0, time[-1]/3600])

# Plot 2: Cumulative water balance
ax2 = fig.add_subplot(gs[1, :])
ax2.plot(time/3600, cumulative_inflow, 'b-', label='Cumulative inflow', linewidth=2)
ax2.plot(time/3600, cumulative_outflow, 'r-', label='Cumulative outflow', linewidth=2)
ax2.plot(time/3600, cumulative_outflow + storage_change, 'g--',
         label='Outflow + Storage change', linewidth=2)
ax2.set_ylabel('Volume (m3)', fontsize=11)
ax2.set_title('Cumulative Water Balance', fontsize=12, fontweight='bold')
ax2.legend(loc='upper left')
ax2.grid(True, alpha=0.3)
ax2.set_xlim([0, time[-1]/3600])

# Plot 3: Mass balance error over time
ax3 = fig.add_subplot(gs[2, :])
ax3.plot(time/3600, mass_balance_error, 'r-', linewidth=2)
ax3.axhline(y=0, color='k', linestyle='--', alpha=0.3)
ax3.fill_between(time/3600, 0, mass_balance_error, alpha=0.3, color='red')
ax3.set_ylabel('Mass Balance Error (m3)', fontsize=11)
ax3.set_xlabel('Time (hours)', fontsize=11)
ax3.set_title('Mass Balance Error: Inflow - Outflow - Storage Change', fontsize=12, fontweight='bold')
ax3.grid(True, alpha=0.3)
ax3.set_xlim([0, time[-1]/3600])

# Plot 4: Error percentage
ax4 = fig.add_subplot(gs[3, :])
ax4.plot(time/3600, mass_balance_error_pct, 'r-', linewidth=2)
ax4.axhline(y=0, color='k', linestyle='--', alpha=0.3)
ax4.axhline(y=5, color='orange', linestyle=':', alpha=0.5, label='5% threshold')
ax4.axhline(y=-5, color='orange', linestyle=':', alpha=0.5)
ax4.set_ylabel('Error (%)', fontsize=11)
ax4.set_xlabel('Time (hours)', fontsize=11)
ax4.set_title('Mass Balance Error Percentage', fontsize=12, fontweight='bold')
ax4.legend()
ax4.grid(True, alpha=0.3)
ax4.set_xlim([0, time[-1]/3600])

# Plot 5: State variables
ax5 = fig.add_subplot(gs[4, 0])
ax5.plot(time/3600, hp*100, 'b-', linewidth=2)
ax5.set_ylabel('Pond Depth (cm)', fontsize=11)
ax5.set_xlabel('Time (hours)', fontsize=11)
ax5.set_title('Pond Water Depth', fontsize=11, fontweight='bold')
ax5.grid(True, alpha=0.3)
ax5.set_xlim([0, time[-1]/3600])

# Plot 6: Filter saturation
ax6 = fig.add_subplot(gs[4, 1])
ax6.plot(time/3600, s*100, 'g-', linewidth=2)
ax6.axhline(y=Sfc*100, color='orange', linestyle='--', label=f'Field capacity ({Sfc*100:.1f}%)')
ax6.set_ylabel('Saturation (%)', fontsize=11)
ax6.set_xlabel('Time (hours)', fontsize=11)
ax6.set_title('Filter Media Saturation', fontsize=11, fontweight='bold')
ax6.legend()
ax6.grid(True, alpha=0.3)
ax6.set_xlim([0, time[-1]/3600])
ax6.set_ylim([0, 105])

plt.suptitle('Detailed Storage and Mass Balance Investigation',
             fontsize=14, fontweight='bold', y=0.995)

output_file = plot_path("storage_investigation.png")
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"\nVisualization saved to: {output_file}")

# Save detailed timestep data for inspection
output_file2 = output_path("storage_timeseries.txt")
with open(output_file2, 'w') as f:
    f.write("Time(hr)\tQin\tQout\tV_pond\tV_filter\tV_satzone\tV_total\tdV/dt\tCum_in\tCum_out\tError\tError%\n")
    for i in range(n_steps):
        Qout_total = Qover[i] + Qinfp[i] + Qet[i] + Qinfsz[i] + Qpipe[i]
        dV_dt = (V_total[i] - V_total[i-1])/dt if i > 0 else 0
        f.write(f"{time[i]/3600:.4f}\t{Qin[i]:.6f}\t{Qout_total:.6f}\t")
        f.write(f"{V_pond[i]:.6f}\t{V_filter[i]:.6f}\t{V_satzone[i]:.6f}\t{V_total[i]:.6f}\t")
        f.write(f"{dV_dt:.6f}\t{cumulative_inflow[i]:.6f}\t{cumulative_outflow[i]:.6f}\t")
        f.write(f"{mass_balance_error[i]:.6f}\t{mass_balance_error_pct[i]:.6f}\n")

print(f"Detailed timeseries saved to: {output_file2}")

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)

plt.show()
