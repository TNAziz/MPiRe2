import matplotlib.pyplot as plt
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, plot_path

# Read original model results
conc_original = []
with output_path('outC_original.txt').open('r') as f:
    for line in f:
        conc_original.append(float(line))

# Read Crank-Nicolson model results
conc_cn = []
with output_path('outC.txt').open('r') as f:
    for line in f:
        conc_cn.append(float(line))

# Read dt from geom.txt to create the correct time axis
geom = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        geom.append(float(line))
dt = geom[3]

# Create time vectors matching the length of the concentration data
time_original = [i * dt for i in range(len(conc_original))]
time_cn = [i * dt for i in range(len(conc_cn))]

# Create plot
plt.figure(figsize=(12, 6))
plt.plot(time_original, conc_original, label='Original Method', linestyle='--')
plt.plot(time_cn, conc_cn, label='Crank-Nicolson Method', alpha=0.8)

# Add labels and title
plt.xlabel('Time (s)')
plt.ylabel('Concentration (mg/L)')
plt.title('Comparison of Model Output Concentrations')
plt.legend()
plt.grid(True)

# Save the plot
plot_file = plot_path('concentration_comparison.png')
plt.savefig(plot_file)

print(f"Comparison plot saved as {plot_file}")
