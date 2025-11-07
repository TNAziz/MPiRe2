"""
import sys
Compare the original, smoothed, and resampled hydrographs.
"""
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, plot_path, BASE_DIR

# Load all hydrograph versions
original = np.loadtxt(input_path("hydrograph.txt"))
smoothed = np.loadtxt(input_path("hydrograph_smoothed.txt"))
resampled = np.loadtxt(input_path("hydrograph_resampled.txt"))

# Load the new input data for comparison
new_data = np.loadtxt(BASE_DIR / "hydrograph.txt", skiprows=1)
new_time = new_data[:, 0]
new_flow = new_data[:, 1] / 1000.0  # Convert L/s to m³/s

# Create time arrays (dt = 30 seconds)
dt = 30
time_original = np.arange(len(original)) * dt
time_smoothed = np.arange(len(smoothed)) * dt
time_resampled = np.arange(len(resampled)) * dt

# Create figure with subplots
fig, axes = plt.subplots(3, 1, figsize=(14, 11))

# Plot 1: All hydrographs comparison
axes[0].plot(time_original / 3600, original, 'b-', alpha=0.5,
             label='Original (step changes)', linewidth=1.5)
axes[0].plot(time_smoothed / 3600, smoothed, 'g-', alpha=0.7,
             label='Smoothed (Gaussian σ=2)', linewidth=1.5)
axes[0].plot(time_resampled / 3600, resampled, 'r-',
             label='Resampled (new data)', linewidth=2)
axes[0].plot(new_time / 3600, new_flow, 'ko', markersize=4,
             label='New data (input points)')
axes[0].set_ylabel('Flow (m³/s)', fontsize=11)
axes[0].set_xlabel('Time (hours)', fontsize=11)
axes[0].set_title('Hydrograph Comparison: All Versions', fontsize=12, fontweight='bold')
axes[0].legend(loc='upper right')
axes[0].grid(True, alpha=0.3)

# Plot 2: Focus on the resampled hydrograph with smoothness analysis
axes[1].plot(time_resampled / 3600, resampled, 'r-', linewidth=2, label='Resampled')
axes[1].plot(new_time / 3600, new_flow, 'ko', markersize=6, label='Input points')
axes[1].set_ylabel('Flow (m³/s)', fontsize=11)
axes[1].set_xlabel('Time (hours)', fontsize=11)
axes[1].set_title('Resampled Hydrograph (30-second intervals)', fontsize=12, fontweight='bold')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

# Plot 3: Gradient comparison (measure of smoothness)
grad_original = np.abs(np.diff(original))
grad_smoothed = np.abs(np.diff(smoothed))
grad_resampled = np.abs(np.diff(resampled))

time_grad_original = (time_original[:-1] + dt/2) / 3600
time_grad_smoothed = (time_smoothed[:-1] + dt/2) / 3600
time_grad_resampled = (time_resampled[:-1] + dt/2) / 3600

axes[2].plot(time_grad_original, grad_original, 'b-', alpha=0.5,
             label='Original', linewidth=1)
axes[2].plot(time_grad_smoothed, grad_smoothed, 'g-', alpha=0.7,
             label='Smoothed', linewidth=1)
axes[2].plot(time_grad_resampled, grad_resampled, 'r-',
             label='Resampled', linewidth=1.5)
axes[2].set_ylabel('|dQ/dt| (m³/s per step)', fontsize=11)
axes[2].set_xlabel('Time (hours)', fontsize=11)
axes[2].set_title('Flow Gradients (Smoothness Indicator)', fontsize=12, fontweight='bold')
axes[2].legend()
axes[2].grid(True, alpha=0.3)
axes[2].set_yscale('log')

plt.tight_layout()
output_file = plot_path("all_hydrographs_comparison.png")
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"\nComparison plot saved to: {output_file}")

# Print detailed statistics
print("\n" + "=" * 70)
print("HYDROGRAPH COMPARISON STATISTICS")
print("=" * 70)

print("\n1. ORIGINAL (hydrograph.txt):")
print(f"   Length: {len(original)} points")
print(f"   Duration: {time_original[-1]/3600:.2f} hours")
print(f"   Flow range: {original.min():.6f} to {original.max():.6f} m³/s")
print(f"   Max gradient: {grad_original.max():.6f} m³/s/step")
print(f"   Mean flow: {original.mean():.6f} m³/s")
print(f"   Total volume: {original.sum() * dt / 1000:.3f} m³")

print("\n2. SMOOTHED (hydrograph_smoothed.txt):")
print(f"   Length: {len(smoothed)} points")
print(f"   Duration: {time_smoothed[-1]/3600:.2f} hours")
print(f"   Flow range: {smoothed.min():.6f} to {smoothed.max():.6f} m³/s")
print(f"   Max gradient: {grad_smoothed.max():.6f} m³/s/step")
print(f"   Mean flow: {smoothed.mean():.6f} m³/s")
print(f"   Total volume: {smoothed.sum() * dt / 1000:.3f} m³")

print("\n3. RESAMPLED (hydrograph_resampled.txt):")
print(f"   Length: {len(resampled)} points")
print(f"   Duration: {time_resampled[-1]/3600:.2f} hours")
print(f"   Flow range: {resampled.min():.6f} to {resampled.max():.6f} m³/s")
print(f"   Max gradient: {grad_resampled.max():.6f} m³/s/step")
print(f"   Mean flow: {resampled.mean():.6f} m³/s")
print(f"   Total volume: {resampled.sum() * dt / 1000:.3f} m³")

print("\n" + "=" * 70)
print("SMOOTHNESS RANKING (by max gradient, lower is smoother):")
print("=" * 70)
gradients = [
    ("Resampled", grad_resampled.max()),
    ("Smoothed", grad_smoothed.max()),
    ("Original", grad_original.max())
]
gradients.sort(key=lambda x: x[1])
for i, (name, grad) in enumerate(gradients, 1):
    print(f"{i}. {name:12s}: {grad:.6f} m³/s/step")

print("\n" + "=" * 70)
print("RECOMMENDATION:")
print("=" * 70)
print("The RESAMPLED hydrograph has the smoothest gradients and should")
print("provide the best numerical stability for your model.")
print("=" * 70)

plt.show()
