#!/usr/bin/env python3
"""
Interpolate 100s resolution data to 20s resolution for timestep comparison.

This allows running the same 365-day simulation at both dt=100s and dt=20s
to properly compare numerical accuracy without confounding duration effects.
"""
import sys
from pathlib import Path
import numpy as np

# Add project root to path
_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_root))

from project_paths import input_path, ensure_directories


def interpolate_to_20s(data_100s):
    """
    Interpolate data from 100s to 20s resolution.

    Each 100s interval becomes 5 intervals of 20s.
    Uses linear interpolation between points.
    """
    n_original = len(data_100s)
    n_interpolated = (n_original - 1) * 5 + 1  # 5x more points

    # Create interpolated array
    x_original = np.arange(n_original)
    x_interpolated = np.linspace(0, n_original - 1, n_interpolated)

    data_20s = np.interp(x_interpolated, x_original, data_100s)

    return data_20s


def main():
    ensure_directories()

    print("="*70)
    print("INTERPOLATING DATA FROM 100s TO 20s RESOLUTION")
    print("="*70)

    # Read current input files (100s resolution)
    print("\nReading 100s resolution data...")

    # Hydrograph
    hydro_file = input_path('hydrograph_resampled.txt')
    with open(hydro_file, 'r') as f:
        hydro_100s = np.array([float(line.strip()) for line in f if line.strip()])
    print(f"  Hydrograph: {len(hydro_100s):,} points")

    # Cin (pollutograph)
    cin_file = input_path('Cin.txt')
    with open(cin_file, 'r') as f:
        cin_100s = np.array([float(line.strip()) for line in f if line.strip()])
    print(f"  Cin: {len(cin_100s):,} points")

    # PET
    pet_file = input_path('PET.txt')
    with open(pet_file, 'r') as f:
        pet_100s = np.array([float(line.strip()) for line in f if line.strip()])
    print(f"  PET: {len(pet_100s):,} points")

    # Verify all same length
    assert len(hydro_100s) == len(cin_100s) == len(pet_100s), "Input files have different lengths!"

    n_100s = len(hydro_100s)
    sim_days_100s = n_100s * 100 / 86400
    print(f"\n  Original: {n_100s:,} points at 100s = {sim_days_100s:.1f} days")

    # Interpolate to 20s
    print("\nInterpolating to 20s resolution...")
    hydro_20s = interpolate_to_20s(hydro_100s)
    cin_20s = interpolate_to_20s(cin_100s)
    pet_20s = interpolate_to_20s(pet_100s)

    n_20s = len(hydro_20s)
    sim_days_20s = n_20s * 20 / 86400
    print(f"  Interpolated: {n_20s:,} points at 20s = {sim_days_20s:.1f} days")

    # Verify conservation (total should be similar, scaled by timestep ratio)
    # For flow data, integral should be preserved
    total_flow_100s = np.sum(hydro_100s) * 100  # m³
    total_flow_20s = np.sum(hydro_20s) * 20  # m³
    flow_diff_pct = abs(total_flow_100s - total_flow_20s) / total_flow_100s * 100
    print(f"\n  Flow conservation check:")
    print(f"    Total volume (100s): {total_flow_100s:.2f} m³")
    print(f"    Total volume (20s):  {total_flow_20s:.2f} m³")
    print(f"    Difference: {flow_diff_pct:.4f}%")

    total_mass_100s = np.sum(cin_100s * hydro_100s) * 100  # mg (C * Q * dt)
    total_mass_20s = np.sum(cin_20s * hydro_20s) * 20  # mg
    mass_diff_pct = abs(total_mass_100s - total_mass_20s) / total_mass_100s * 100 if total_mass_100s > 0 else 0
    print(f"\n  Mass conservation check:")
    print(f"    Total mass (100s): {total_mass_100s:.2f} mg")
    print(f"    Total mass (20s):  {total_mass_20s:.2f} mg")
    print(f"    Difference: {mass_diff_pct:.4f}%")

    # Save interpolated files
    print("\nSaving interpolated files...")

    # Backup original files
    backup_suffix = '_100s_backup'
    for name, data in [('hydrograph_resampled', hydro_100s),
                       ('Cin', cin_100s),
                       ('PET', pet_100s)]:
        backup_file = input_path(f'{name}{backup_suffix}.txt')
        if not backup_file.exists():
            with open(backup_file, 'w') as f:
                for val in data:
                    f.write(f"{val}\n")
            print(f"  Backed up: {backup_file.name}")

    # Write interpolated files
    with open(input_path('hydrograph_resampled.txt'), 'w') as f:
        for val in hydro_20s:
            f.write(f"{val}\n")
    print(f"  Wrote: hydrograph_resampled.txt ({len(hydro_20s):,} lines)")

    with open(input_path('Cin.txt'), 'w') as f:
        for val in cin_20s:
            f.write(f"{val}\n")
    print(f"  Wrote: Cin.txt ({len(cin_20s):,} lines)")

    with open(input_path('PET.txt'), 'w') as f:
        for val in pet_20s:
            f.write(f"{val}\n")
    print(f"  Wrote: PET.txt ({len(pet_20s):,} lines)")

    # Update geom.txt to dt=20s
    geom_file = input_path('geom.txt')
    with open(geom_file, 'r') as f:
        geom_lines = f.readlines()

    # Update dt (line 4, 0-indexed line 3)
    geom_lines[3] = "20.0\n"

    with open(geom_file, 'w') as f:
        f.writelines(geom_lines)
    print(f"  Updated geom.txt: dt=20.0s")

    print("\n" + "="*70)
    print("INTERPOLATION COMPLETE")
    print("="*70)
    print(f"\nReady to run 365-day simulation at dt=20s")
    print(f"Data points: {n_20s:,}")
    print(f"Simulation duration: {sim_days_20s:.1f} days")
    print(f"\nTo run test suite:")
    print(f"  python3 tools/testing/comprehensive_test_suite.py --yes")


if __name__ == '__main__':
    main()
