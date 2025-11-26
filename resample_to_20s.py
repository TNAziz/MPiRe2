#!/usr/bin/env python3
"""
Resample 100s resolution data to 20s resolution for timestep comparison

Takes the existing 100s backup files and interpolates to 20s resolution
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
from project_paths import input_path

def resample_series(series_100s, dt_from=100, dt_to=20):
    """Resample time series from one resolution to another using interpolation"""
    # Create time grids
    n_100s = len(series_100s)
    time_100s = np.arange(n_100s) * dt_from

    # Total duration
    total_duration = time_100s[-1]

    # Create 20s grid
    n_20s = int(total_duration / dt_to) + 1
    time_20s = np.arange(n_20s) * dt_to

    # Interpolate
    series_20s = np.interp(time_20s, time_100s, series_100s)

    return series_20s

def read_series(file_path):
    """Read time series from file"""
    data = []
    with open(file_path, 'r') as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                try:
                    data.append(float(stripped))
                except ValueError:
                    continue
    return np.array(data)

def write_series(series, file_path):
    """Write time series to file"""
    with open(file_path, 'w') as f:
        for value in series:
            f.write(f"{value:.10e}\n")

def main():
    print("Resampling 100s data to 20s resolution...")

    # Resample hydrograph
    print("\n[1/3] Resampling hydrograph...")
    hydro_100s = read_series(input_path('hydrograph_resampled_100s_backup.txt'))
    print(f"  100s data: {len(hydro_100s):,} timesteps ({len(hydro_100s)*100/86400:.1f} days)")

    hydro_20s = resample_series(hydro_100s, dt_from=100, dt_to=20)
    print(f"  20s data:  {len(hydro_20s):,} timesteps ({len(hydro_20s)*20/86400:.1f} days)")

    write_series(hydro_20s, input_path('hydrograph_resampled_20s.txt'))
    print(f"  Saved: hydrograph_resampled_20s.txt")

    # Resample Cin
    print("\n[2/3] Resampling Cin...")
    cin_100s = read_series(input_path('Cin_100s_backup.txt'))
    print(f"  100s data: {len(cin_100s):,} timesteps")

    cin_20s = resample_series(cin_100s, dt_from=100, dt_to=20)
    print(f"  20s data:  {len(cin_20s):,} timesteps")

    write_series(cin_20s, input_path('Cin_20s.txt'))
    print(f"  Saved: Cin_20s.txt")

    # Resample PET
    print("\n[3/3] Resampling PET...")
    # PET file should also exist for 100s
    try:
        pet_100s = read_series(input_path('PET_100s_backup.txt'))
        print(f"  100s data: {len(pet_100s):,} timesteps")

        pet_20s = resample_series(pet_100s, dt_from=100, dt_to=20)
        print(f"  20s data:  {len(pet_20s):,} timesteps")

        write_series(pet_20s, input_path('PET_20s.txt'))
        print(f"  Saved: PET_20s.txt")
    except FileNotFoundError:
        print("  PET_100s_backup.txt not found, will create from scratch")
        # Create simple PET series (constant low value)
        pet_20s = np.full(len(hydro_20s), 0.00001)  # mm per 20s timestep
        write_series(pet_20s, input_path('PET_20s.txt'))
        print(f"  Created PET_20s.txt with {len(pet_20s):,} values")

    print("\n✓ Resampling complete!")
    print(f"\nFiles created:")
    print(f"  - hydrograph_resampled_20s.txt ({len(hydro_20s):,} lines)")
    print(f"  - Cin_20s.txt ({len(cin_20s):,} lines)")
    print(f"  - PET_20s.txt ({len(pet_20s):,} lines)")

if __name__ == '__main__':
    main()
