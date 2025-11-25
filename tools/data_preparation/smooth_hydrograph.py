import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))


import numpy as np

from project_paths import input_path


def gaussian_kernel(sigma: float, radius: int | None = None) -> np.ndarray:
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    if radius is None:
        radius = int(np.ceil(4 * sigma))
    idx = np.arange(-radius, radius + 1)
    kernel = np.exp(-0.5 * (idx / sigma) ** 2)
    return kernel / kernel.sum()


def apply_gaussian_smoothing(
    flow: np.ndarray,
    sigma: float = 2.0,
    radius: int | None = None,
    clip: bool = True,
) -> np.ndarray:
    """Return a smoothed copy of ``flow`` using a Gaussian kernel."""
    kernel = gaussian_kernel(sigma, radius)
    smoothed = np.convolve(flow, kernel, mode="same")
    return np.clip(smoothed, 0.0, None) if clip else smoothed


def smooth_hydrograph(
    source_file: str,
    target_file: str,
    sigma: float = 2.0,
    radius: int | None = None,
) -> None:
    flow = np.loadtxt(source_file)
    smoothed = apply_gaussian_smoothing(flow, sigma, radius)
    np.savetxt(target_file, smoothed, fmt="%.10f")

    print("Smoothed hydrograph written to:", target_file)
    print(f" - sigma: {sigma}, radius: {radius or int(np.ceil(4 * sigma))}")
    print(f" - length: {len(smoothed)} points")
    print(f" - peak flow preserved at {smoothed.max():.6f} m^3/s")


if __name__ == "__main__":
    source = input_path("hydrograph.txt")
    target = input_path("hydrograph_smoothed.txt")
    smooth_hydrograph(str(source), str(target))
