"""
import sys
Resample the new hydrograph data to match the model's time step.

Reads hydrograph.txt with irregular time steps and flow in L/s,
then interpolates to regular 30-second intervals with flow in m³/s.
"""
import numpy as np
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import BASE_DIR, input_path

# Read the new hydrograph data
hydrograph_file = BASE_DIR / "hydrograph.txt"
data = np.loadtxt(hydrograph_file, skiprows=1)  # Skip header row

# Extract time (seconds) and flow (L/s)
time_original = data[:, 0]
flow_Ls = data[:, 1]

# Convert flow from L/s to m³/s
flow_m3s = flow_Ls / 1000.0

# Define the target time step (from geom.txt)
dt = 30  # seconds

# Determine the time range
t_start = time_original[0]
t_end = time_original[-1]

# Create regular time array with 30-second intervals
time_regular = np.arange(t_start, t_end + dt, dt)

# Interpolate flow to regular time intervals
flow_regular = np.interp(time_regular, time_original, flow_m3s)

# Save the resampled data
output_file = input_path("hydrograph_resampled.txt")
np.savetxt(output_file, flow_regular, fmt="%.6f")

print("=" * 60)
print("Hydrograph Resampling Complete")
print("=" * 60)
print(f"\nInput file:  {hydrograph_file}")
print(f"Output file: {output_file}")
print(f"\nOriginal data:")
print(f"  - Time range: {t_start:.0f} to {t_end:.0f} seconds ({t_end/3600:.2f} hours)")
print(f"  - Number of points: {len(time_original)}")
print(f"  - Time step: irregular")
print(f"  - Flow units: L/s")
print(f"  - Flow range: {flow_Ls.min():.2f} to {flow_Ls.max():.2f} L/s")
print(f"\nResampled data:")
print(f"  - Time range: {time_regular[0]:.0f} to {time_regular[-1]:.0f} seconds ({time_regular[-1]/3600:.2f} hours)")
print(f"  - Number of points: {len(time_regular)}")
print(f"  - Time step: {dt} seconds")
print(f"  - Flow units: m³/s")
print(f"  - Flow range: {flow_regular.min():.6f} to {flow_regular.max():.6f} m³/s")
print(f"\nThe resampled hydrograph is ready for use in the model.")
print("=" * 60)

# Calculate some smoothness metrics
gradients_original = np.abs(np.diff(flow_m3s))
gradients_resampled = np.abs(np.diff(flow_regular))

print(f"\nSmoothness check:")
print(f"  - Original max gradient: {gradients_original.max():.6f} m³/s per step")
print(f"  - Resampled max gradient: {gradients_resampled.max():.6f} m³/s per step")
print(f"\nNote: Linear interpolation preserves the smooth nature of the input data.")
