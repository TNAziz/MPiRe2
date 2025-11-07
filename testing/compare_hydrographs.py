"""Compare original and smoothed hydrographs"""
import sys
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, plot_path

# Load data
original = np.loadtxt(input_path("hydrograph.txt"))
smoothed = np.loadtxt(input_path("hydrograph_smoothed.txt"))

# Create time array (assuming each point is a time step)
time = np.arange(len(original))

# Create figure with subplots
fig, axes = plt.subplots(3, 1, figsize=(12, 10))

# Plot 1: Original vs Smoothed
axes[0].plot(time, original, 'b-', alpha=0.6, label='Original', linewidth=1)
axes[0].plot(time, smoothed, 'r-', label='Smoothed (σ=2.0)', linewidth=1.5)
axes[0].set_ylabel('Flow (m³/s)')
axes[0].set_title('Hydrograph Comparison: Original vs Smoothed')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# Plot 2: Zoom in on first discontinuity region
zoom_start, zoom_end = 80, 160
axes[1].plot(time[zoom_start:zoom_end], original[zoom_start:zoom_end],
             'b-', alpha=0.6, label='Original', linewidth=2)
axes[1].plot(time[zoom_start:zoom_end], smoothed[zoom_start:zoom_end],
             'r-', label='Smoothed', linewidth=2)
axes[1].set_ylabel('Flow (m³/s)')
axes[1].set_title(f'Zoom: Steps {zoom_start}-{zoom_end} (showing discontinuity smoothing)')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

# Plot 3: Difference between original and smoothed
difference = smoothed - original
axes[2].plot(time, difference, 'g-', linewidth=1)
axes[2].axhline(y=0, color='k', linestyle='--', alpha=0.3)
axes[2].set_xlabel('Time Step')
axes[2].set_ylabel('Difference (m³/s)')
axes[2].set_title('Smoothed - Original')
axes[2].grid(True, alpha=0.3)

plt.tight_layout()
output_file = plot_path("hydrograph_comparison.png")
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"Comparison plot saved to: {output_file}")

# Print statistics
print("\n=== Hydrograph Statistics ===")
print(f"Original:  min={original.min():.6f}, max={original.max():.6f}, mean={original.mean():.6f}")
print(f"Smoothed:  min={smoothed.min():.6f}, max={smoothed.max():.6f}, mean={smoothed.mean():.6f}")
print(f"Max difference: {np.abs(difference).max():.6f}")

# Check for discontinuities (defined as large step changes)
original_gradients = np.abs(np.diff(original))
smoothed_gradients = np.abs(np.diff(smoothed))

print(f"\n=== Discontinuity Analysis ===")
print(f"Original max gradient: {original_gradients.max():.6f}")
print(f"Smoothed max gradient: {smoothed_gradients.max():.6f}")
print(f"Gradient reduction: {(1 - smoothed_gradients.max()/original_gradients.max())*100:.1f}%")

# Count large jumps
threshold = 0.0001
original_jumps = np.sum(original_gradients > threshold)
smoothed_jumps = np.sum(smoothed_gradients > threshold)
print(f"\nLarge jumps (>{threshold}):")
print(f"  Original: {original_jumps} jumps")
print(f"  Smoothed: {smoothed_jumps} jumps")
print(f"  Reduction: {original_jumps - smoothed_jumps} jumps removed")

plt.show()
