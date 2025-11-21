#!/usr/bin/env python3
"""
Prepare 2018 data for long-term bioretention simulation

This script extracts hydrograph and pollutant data from the 2018 CSV files
and creates model-compatible input files for extended simulation.

Usage:
    python prepare_1year_simulation.py --pollutant Copper --duration full
    python prepare_1year_simulation.py --pollutant Zinc --duration 30days
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import csv
import argparse
from pathlib import Path
from project_paths import input_path, ensure_directories

def load_2018_hydro_data(csv_file, pollutant='Copper'):
    """
    Load hydrograph and pollutant data from 2018 CSV file

    Returns:
        times: list of time values (minutes)
        runoff: list of runoff values (m³/s)
        concentration: list of pollutant concentrations (mg/L)
    """
    times = []
    runoff = []
    concentration = []

    print(f"Loading data from {csv_file}...")
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)

        # Check if pollutant exists
        fieldnames = reader.fieldnames
        if pollutant not in fieldnames:
            print(f"\nError: Pollutant '{pollutant}' not found in CSV.")
            print(f"Available pollutants: {[f for f in fieldnames if f not in ['', 'Unnamed: 0', 'Precipitation', 'Runoff']]}")
            return None, None, None

        for row in reader:
            times.append(float(row['Unnamed: 0']))
            runoff.append(float(row['Runoff']))
            concentration.append(float(row[pollutant]))

    print(f"  Loaded {len(times):,} timesteps")
    print(f"  Duration: {times[-1]/60/24:.1f} days")
    print(f"  Timestep: {(times[1]-times[0])*60:.1f} seconds")

    return times, runoff, concentration


def load_2018_pet_data(csv_file):
    """
    Load daily PET data from 2018 CSV file

    Returns:
        dates: list of date strings
        pet_daily: list of daily ET values (mm/day)
    """
    dates = []
    pet_daily = []

    print(f"Loading PET data from {csv_file}...")
    with open(csv_file, 'r', encoding='utf-8-sig') as f:  # utf-8-sig handles BOM
        reader = csv.DictReader(f)
        for row in reader:
            dates.append(row['Date'])
            pet_daily.append(float(row['Estimated Evapotranspiration (mm)']))

    print(f"  Loaded {len(dates)} days of PET data")

    return dates, pet_daily


def resample_pet_to_timesteps(pet_daily, num_timesteps, dt_seconds):
    """
    Resample daily PET data to match hydrograph timesteps

    PET is distributed uniformly within each day.

    Args:
        pet_daily: Daily PET values (mm/day)
        num_timesteps: Number of timesteps needed
        dt_seconds: Timestep size in seconds

    Returns:
        pet_resampled: PET values for each timestep (mm per timestep)
    """
    timesteps_per_day = int(86400 / dt_seconds)  # 86400 seconds per day

    pet_resampled = []

    for timestep in range(num_timesteps):
        day_index = int(timestep / timesteps_per_day)

        # If we exceed available PET data, repeat last day
        if day_index >= len(pet_daily):
            day_index = len(pet_daily) - 1

        # Convert daily PET to per-timestep value
        pet_per_timestep = pet_daily[day_index] / timesteps_per_day
        pet_resampled.append(pet_per_timestep)

    return pet_resampled


def write_hydrograph(runoff, output_file):
    """Write hydrograph data to text file (one value per line)"""
    print(f"Writing hydrograph to {output_file}...")
    with open(output_file, 'w') as f:
        for q in runoff:
            f.write(f"{q}\n")
    print(f"  Wrote {len(runoff):,} values")


def write_concentration(concentration, output_file):
    """Write concentration data to text file (one value per line)"""
    print(f"Writing concentration to {output_file}...")
    with open(output_file, 'w') as f:
        for c in concentration:
            f.write(f"{c}\n")
    print(f"  Wrote {len(concentration):,} values")


def write_pet(pet, output_file):
    """Write PET data to text file (one value per line)"""
    print(f"Writing PET to {output_file}...")
    with open(output_file, 'w') as f:
        for p in pet:
            f.write(f"{p}\n")
    print(f"  Wrote {len(pet):,} values")


def update_geom_file(dt_seconds):
    """Update geom.txt with new timestep"""
    geom_file = input_path('geom.txt')

    print(f"Updating {geom_file} with dt={dt_seconds} seconds...")

    # Read current geom.txt
    lines = geom_file.read_text().splitlines()

    # Update line 4 (index 3) with new dt
    if len(lines) >= 4:
        lines[3] = str(dt_seconds)

    # Write back
    geom_file.write_text('\n'.join(lines) + '\n')
    print(f"  Updated dt to {dt_seconds} seconds")


def get_simulation_stats(runoff, concentration, times):
    """Calculate and print simulation statistics"""
    dt_min = times[1] - times[0]
    dt_sec = dt_min * 60
    duration_days = times[-1] / 60 / 24

    nonzero_runoff = [r for r in runoff if r > 0]
    nonzero_conc = [c for c in concentration if c > 0]

    print("\n" + "="*60)
    print("SIMULATION STATISTICS")
    print("="*60)
    print(f"Total timesteps:        {len(times):,}")
    print(f"Timestep (dt):          {dt_sec:.1f} seconds ({dt_min:.4f} minutes)")
    print(f"Duration:               {duration_days:.1f} days ({duration_days*24:.1f} hours)")
    print()
    print("Hydrograph:")
    print(f"  Non-zero flows:       {len(nonzero_runoff):,} ({100*len(nonzero_runoff)/len(runoff):.1f}%)")
    print(f"  Max flow:             {max(runoff):.6f} m³/s")
    if nonzero_runoff:
        print(f"  Mean flow (active):   {sum(nonzero_runoff)/len(nonzero_runoff):.6f} m³/s")
    print()
    print("Pollutant:")
    print(f"  Non-zero conc:        {len(nonzero_conc):,}")
    if nonzero_conc:
        print(f"  Max concentration:    {max(concentration):.6f} mg/L")
        print(f"  Mean conc (active):   {sum(nonzero_conc)/len(nonzero_conc):.6f} mg/L")
    print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description='Prepare 2018 data for long-term bioretention simulation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Prepare full 73-day simulation with Copper
  python prepare_1year_simulation.py --pollutant Copper

  # List available pollutants
  python prepare_1year_simulation.py --list

  # Prepare with different pollutant
  python prepare_1year_simulation.py --pollutant Zinc
  python prepare_1year_simulation.py --pollutant Lead
  python prepare_1year_simulation.py --pollutant NH4
        """
    )

    parser.add_argument('--pollutant', type=str, default='Copper',
                        help='Pollutant to extract (default: Copper)')
    parser.add_argument('--list', action='store_true',
                        help='List available pollutants and exit')
    parser.add_argument('--output-suffix', type=str, default='_2018',
                        help='Suffix for output files (default: _2018)')
    parser.add_argument('--yes', '-y', action='store_true',
                        help='Auto-confirm all prompts')

    args = parser.parse_args()

    # File paths
    hydro_csv = Path('2018 Hydro and Pollutographs Smoothed_updated t100.csv')
    pet_csv = Path('2018 PET.csv')

    # Check files exist
    if not hydro_csv.exists():
        print(f"Error: {hydro_csv} not found")
        return 1

    if not pet_csv.exists():
        print(f"Error: {pet_csv} not found")
        return 1

    # If --list, show available pollutants
    if args.list:
        with open(hydro_csv, 'r') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            pollutants = [f for f in fieldnames if f not in ['', 'Unnamed: 0', 'Precipitation', 'Runoff']]
            print("\nAvailable pollutants:")
            for p in pollutants:
                print(f"  - {p}")
        return 0

    ensure_directories()

    print("\n" + "="*60)
    print("PREPARING 2018 DATA FOR LONG-TERM SIMULATION")
    print("="*60)
    print(f"Selected pollutant: {args.pollutant}\n")

    # Load hydrograph and pollutant data
    times, runoff, concentration = load_2018_hydro_data(hydro_csv, args.pollutant)

    if times is None:
        return 1

    # Load PET data
    dates, pet_daily = load_2018_pet_data(pet_csv)

    # Calculate dt in seconds
    dt_min = times[1] - times[0]
    dt_sec = dt_min * 60

    # Resample PET to match hydrograph timesteps
    print("\nResampling PET data...")
    pet_resampled = resample_pet_to_timesteps(pet_daily, len(times), dt_sec)
    print(f"  Generated {len(pet_resampled):,} PET values")

    # Write output files to data/inputs/
    suffix = args.output_suffix
    write_hydrograph(runoff, input_path(f'hydrograph_resampled{suffix}.txt'))
    write_concentration(concentration, input_path(f'Cin{suffix}.txt'))
    write_pet(pet_resampled, input_path(f'PET{suffix}.txt'))

    # Update geom.txt if needed
    geom_file = input_path('geom.txt')
    current_lines = geom_file.read_text().splitlines()
    current_dt = float(current_lines[3]) if len(current_lines) >= 4 else 30

    if abs(current_dt - dt_sec) > 0.1:
        print(f"\nWARNING: Current dt in geom.txt is {current_dt} seconds")
        print(f"         2018 data uses dt = {dt_sec} seconds")
        if args.yes:
            print("Auto-updating geom.txt (--yes flag)")
            update_geom_file(dt_sec)
        else:
            response = input("Update geom.txt? (y/n): ")
            if response.lower() == 'y':
                update_geom_file(dt_sec)

    # Print statistics
    get_simulation_stats(runoff, concentration, times)

    print("\n" + "="*60)
    print("NEXT STEPS:")
    print("="*60)
    print("1. Review the statistics above")
    print("2. Update input file references in your scripts:")
    print(f"   - Hydrograph: hydrograph_resampled{suffix}.txt")
    print(f"   - Concentration: Cin{suffix}.txt")
    print(f"   - PET: PET{suffix}.txt")
    print("3. Update contam.txt with appropriate Kd for " + args.pollutant)
    print("4. Run: python hydraulics.py")
    print("5. Run: python transport.py")
    print("="*60)

    return 0


if __name__ == '__main__':
    exit(main())
