import contextlib
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, plot_path
from smooth_hydrograph import apply_gaussian_smoothing

SMOOTH_SIGMA = 6.0
SMOOTH_RADIUS = None  # let the kernel helper infer radius (≈ 4 * sigma)


def read_time_step() -> float:
    """Return the hydraulic time step (seconds) from geom.txt."""
    values: list[float] = []
    with input_path('geom.txt').open() as f:
        for raw_line in f:
            stripped = raw_line.strip()
            if stripped:
                values.append(float(stripped))

    if len(values) < 4:
        raise ValueError("geom.txt must contain at least four numeric entries (Ab, Df, n, dt).")
    return values[3]


def read_inflow() -> np.ndarray:
    """Load the raw inflow hydrograph (m³/s)."""
    return np.loadtxt(input_path('hydrograph.txt'))


def load_smoothed_inflow(flow: np.ndarray) -> np.ndarray:
    """Load a pre-smoothed hydrograph or create one on the fly."""
    smoothed_path = input_path('hydrograph_smoothed.txt')
    if smoothed_path.exists():
        smoothed = np.loadtxt(smoothed_path)
        if len(smoothed) == len(flow):
            return smoothed

    smoothed = apply_gaussian_smoothing(flow, sigma=SMOOTH_SIGMA, radius=SMOOTH_RADIUS)

    # Persist the smoothed series for reuse when possible (ignored on read-only filesystems).
    with contextlib.suppress(OSError):
        np.savetxt(smoothed_path, smoothed, fmt="%.10f")

    return smoothed


def build_time_axis(count: int, dt: float) -> np.ndarray:
    """Generate a time axis in hours with the requested spacing."""
    return np.arange(count) * dt / 3600.0


def liters_per_second(flow_m3s: np.ndarray) -> np.ndarray:
    return flow_m3s * 1000.0


def active_tail_index(data: np.ndarray, threshold: float = 1e-7) -> int:
    """Return the last index where data exceeds a small threshold."""
    idx = np.where(data > threshold)[0]
    return int(idx[-1]) if idx.size else len(data) - 1


def main() -> None:
    dt = read_time_step()
    inflow = read_inflow()
    smoothed = load_smoothed_inflow(inflow)

    time_hours = build_time_axis(len(inflow), dt)
    inflow_lps = liters_per_second(inflow)
    smoothed_lps = liters_per_second(smoothed)

    plt.figure(figsize=(10, 6))
    plt.step(time_hours, inflow_lps, where='post', label='Original', color='#ff7f0e', linewidth=1.5)
    plt.plot(time_hours, smoothed_lps, label='Smoothed', color='black', linewidth=2.5)

    plt.xlabel('Time (hours)')
    plt.ylabel('Flow rate (L/s)')
    plt.title('Inflow Hydrograph')
    plt.grid(True, alpha=0.35)
    plt.legend()

    # Focus the x-axis on the portion of the record that contains meaningful flow.
    last_idx = max(active_tail_index(inflow), active_tail_index(smoothed))
    tail_padding = int(round((60 * 60) / dt))  # extend roughly one hour beyond activity
    last_idx = min(len(time_hours) - 1, last_idx + tail_padding)
    plt.xlim(0.0, time_hours[last_idx])

    plt.ylim(0.0, smoothed_lps.max() * 1.1)

    plot_file = plot_path('hydrograph_comparison.png')
    plt.tight_layout()
    plt.savefig(plot_file, dpi=300)

    print(f"Comparison plot saved as {plot_file}")


if __name__ == "__main__":
    main()
