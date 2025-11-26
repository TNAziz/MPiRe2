#!/usr/bin/env python3
"""
Contaminant-Media Test Matrix Runner

Runs MPiRe2 simulations for all combinations of:
- 17 contaminants (Atrazine, Copper, Lead, Zinc, etc.)
- 6 media types (Base, Biochar, GAC, Iron Filings, Wood Chip, Zeolite)

Total: 102 simulations using 2018 field data (1 year)

Each simulation uses average parameter values from the database.
"""

import pandas as pd
import numpy as np
import subprocess
import os
import sys
import time
from datetime import datetime
import csv

# Add project root to path
sys.path.insert(0, os.path.abspath('.'))

# ==============================================================================
# CONFIGURATION
# ==============================================================================

EXCEL_FILE = os.path.join('data', 'parameters', 'MPiRe contam summary v050825.xlsx')
CONTAM_FILE = os.path.join('data', 'inputs', 'contam.txt')
OUTPUT_DIR = 'outputs'
RESULTS_FILE = os.path.join(OUTPUT_DIR, 'contaminant_media_matrix_results.csv')
SUMMARY_FILE = os.path.join(OUTPUT_DIR, 'contaminant_media_matrix_summary.txt')

# ==============================================================================
# PARAMETER DATABASE FUNCTIONS
# ==============================================================================

def load_parameter_database():
    """Load the contaminant parameter database from Excel."""
    print("Loading parameter database...")
    df = pd.read_excel(EXCEL_FILE, sheet_name='Parameter Summary')
    print(f"  Loaded {len(df)} parameter records")
    return df


def get_contaminants_and_media(df):
    """Extract unique contaminants and media types."""
    contaminants = sorted(df['Contaminant'].unique())
    media = sorted(df['Media'].unique())
    return contaminants, media


def get_parameters_for_case(df, contaminant, media_type):
    """
    Extract average parameter values for a contaminant-media pair.

    Returns dictionary with keys: halfbio, Kd, alfak, cBack, skBack, Kvol
    """
    # Filter for this contaminant and media
    case_data = df[(df['Contaminant'] == contaminant) & (df['Media'] == media_type)]

    # Build parameter dictionary
    params = {
        'halfbio': 0.0,   # biodegradation half-life (days)
        'Kd': 0.0,        # partition coefficient (L/kg)
        'alfak': 0.0001,  # sorption kinetics rate (1/s)
        'cBack': 0.0,     # background concentration in media
        'skBack': 0.0,    # background sorbed concentration
        'Kvol': 0.0,      # volatilization rate (1/day)
    }

    # Extract each parameter's average value
    for param_name in ['halfbio', 'Kd', 'alfak', 'Kvol', 'cBack', 'skBack']:
        param_row = case_data[case_data['Parameter'] == param_name]
        if not param_row.empty:
            avg_value = param_row['Avg'].values[0]
            if pd.notna(avg_value):
                params[param_name] = float(avg_value)

    return params


def get_average_concentration(df, contaminant):
    """
    Get average influent concentration for a contaminant.

    Looks for CPUmin parameter (concentration in μg/L or mg/L).
    """
    # Get concentration parameter (CPUmin)
    conc_data = df[(df['Contaminant'] == contaminant) & (df['Parameter'] == 'CPUmin')]

    if conc_data.empty:
        print(f"  WARNING: No CPUmin found for {contaminant}, using 1.0 mg/L")
        return 1.0

    # Use average concentration
    avg_conc = conc_data['Avg'].values[0]
    if pd.notna(avg_conc):
        return float(avg_conc)
    else:
        print(f"  WARNING: Invalid CPUmin for {contaminant}, using 1.0 mg/L")
        return 1.0


# ==============================================================================
# MODEL INTERFACE FUNCTIONS
# ==============================================================================

def write_contam_file(params, avg_concentration):
    """
    Write contaminant parameters to contam.txt file.

    Format (9 lines):
    1. halfbio (days) - biodegradation half-life
    2. Kd (L/kg) - partition coefficient
    3. alfak (1/s) - sorption kinetics rate
    4. cBack - background concentration in media
    5. skBack - background sorbed concentration
    6. Hc - Henry's constant (not used, set to 0)
    7. kLkG - volatilization coefficient (not used, set to 0)
    8. KLgsur - surface volatilization (not used, set to 0)
    9. Kvol (1/day) - pond volatilization rate
    """
    with open(CONTAM_FILE, 'w') as f:
        f.write(f"{params['halfbio']}\n")      # t_half
        f.write(f"{params['Kd']}\n")           # Kd
        f.write(f"{params['alfak']}\n")        # alpha_k
        f.write(f"{params['cBack']}\n")        # cBack
        f.write(f"{params['skBack']}\n")       # skBack
        f.write("0.0\n")                        # Hc (not used)
        f.write("0.0\n")                        # kLkG (not used)
        f.write("0.0\n")                        # KLgsur (not used)
        f.write(f"{params['Kvol']}\n")         # Kh_vol


def update_influent_concentration(avg_concentration):
    """
    Update Cin.txt with average concentration.

    Reads existing file and scales all values by ratio of new/old avg.
    """
    cin_file = os.path.join('data', 'inputs', 'Cin.txt')

    # Read existing Cin data
    cin_data = np.loadtxt(cin_file)

    # Calculate current average (excluding zeros)
    nonzero = cin_data[cin_data > 0]
    if len(nonzero) > 0:
        current_avg = np.mean(nonzero)
    else:
        current_avg = 1.0

    # Scale to new average
    scale_factor = avg_concentration / current_avg
    new_cin = cin_data * scale_factor

    # Write updated Cin
    np.savetxt(cin_file, new_cin, fmt='%.6e')


def run_simulation():
    """Run hydraulic and transport models."""
    # Run hydraulics
    result_hyd = subprocess.run(
        ['python', 'core/hydraulics.py'],
        capture_output=True,
        text=True,
        timeout=600  # 10 minute timeout
    )

    if result_hyd.returncode != 0:
        raise RuntimeError(f"Hydraulics failed: {result_hyd.stderr}")

    # Run transport
    result_trans = subprocess.run(
        ['python', 'core/transport.py'],
        capture_output=True,
        text=True,
        timeout=1200  # 20 minute timeout
    )

    if result_trans.returncode != 0:
        raise RuntimeError(f"Transport failed: {result_trans.stderr}")


def extract_results():
    """
    Extract key results from mass_balance_summary.csv.

    Returns dictionary with:
    - removal_efficiency (%)
    - mass_balance_error (%)
    - stored_percent
    - biodegraded_percent
    - volatilized_percent
    - effluent_percent
    - overflow_percent
    """
    summary_file = os.path.join(OUTPUT_DIR, 'mass_balance_summary.csv')

    with open(summary_file, 'r') as f:
        reader = csv.DictReader(f)
        data = next(reader)

    # Convert fractions to percentages
    results = {
        'removal_efficiency': float(data['removal_efficiency_percent']),
        'mass_balance_error': float(data['mass_balance_error_closure_percent']),
        'stored_percent': float(data['fraction_stored']) * 100,
        'biodegraded_percent': float(data['fraction_biodegraded']) * 100,
        'volatilized_percent': float(data['fraction_volatilized']) * 100,
        'effluent_percent': float(data['fraction_effluent']) * 100,
        'overflow_percent': (float(data['mass_out_overflow_mg']) / float(data['total_input_mg'])) * 100,
    }

    return results


# ==============================================================================
# MAIN TEST MATRIX RUNNER
# ==============================================================================

def run_test_matrix():
    """Run all contaminant-media combination simulations."""

    print("=" * 80)
    print("CONTAMINANT-MEDIA TEST MATRIX")
    print("=" * 80)
    print()

    # Load parameter database
    df = load_parameter_database()
    contaminants, media = get_contaminants_and_media(df)

    print(f"Contaminants: {len(contaminants)}")
    for c in contaminants:
        print(f"  - {c}")
    print()

    print(f"Media types: {len(media)}")
    for m in media:
        print(f"  - {m}")
    print()

    total_cases = len(contaminants) * len(media)
    print(f"Total test cases: {total_cases}")
    print()

    # Initialize results storage
    results_list = []

    # Run each case
    case_num = 0
    start_time = time.time()

    for contaminant in contaminants:
        for media_type in media:
            case_num += 1

            print(f"\n[{case_num}/{total_cases}] {contaminant} + {media_type}")
            print("-" * 60)

            try:
                # Get parameters for this case
                params = get_parameters_for_case(df, contaminant, media_type)
                avg_conc = get_average_concentration(df, contaminant)

                print(f"  Parameters:")
                print(f"    Concentration: {avg_conc:.6f} mg/L")
                print(f"    Kd:            {params['Kd']:.2f} L/kg")
                print(f"    t_1/2:         {params['halfbio']:.2f} days")
                print(f"    Kvol:          {params['Kvol']:.6f} 1/day")
                print(f"    alpha_k:       {params['alfak']:.6f} 1/s")

                # Configure model
                write_contam_file(params, avg_conc)
                update_influent_concentration(avg_conc)

                # Run simulation
                print(f"  Running simulation...")
                sim_start = time.time()
                run_simulation()
                sim_time = time.time() - sim_start
                print(f"  Simulation completed in {sim_time:.1f} seconds")

                # Extract results
                results = extract_results()
                print(f"  Results:")
                print(f"    Removal:       {results['removal_efficiency']:.2f}%")
                print(f"    Stored:        {results['stored_percent']:.2f}%")
                print(f"    Biodegraded:   {results['biodegraded_percent']:.2f}%")
                print(f"    Volatilized:   {results['volatilized_percent']:.2f}%")
                print(f"    Effluent:      {results['effluent_percent']:.2f}%")
                print(f"    Overflow:      {results['overflow_percent']:.2f}%")
                print(f"    Mass balance:  {results['mass_balance_error']:.4f}%")

                # Store results
                result_row = {
                    'case_number': case_num,
                    'contaminant': contaminant,
                    'media': media_type,
                    'avg_concentration_mg_L': avg_conc,
                    'Kd_L_kg': params['Kd'],
                    't_half_days': params['halfbio'],
                    'Kvol_per_day': params['Kvol'],
                    'alpha_k_per_s': params['alfak'],
                    'removal_efficiency_percent': results['removal_efficiency'],
                    'stored_percent': results['stored_percent'],
                    'biodegraded_percent': results['biodegraded_percent'],
                    'volatilized_percent': results['volatilized_percent'],
                    'effluent_percent': results['effluent_percent'],
                    'overflow_percent': results['overflow_percent'],
                    'mass_balance_error_percent': results['mass_balance_error'],
                    'runtime_seconds': sim_time,
                }

                results_list.append(result_row)

                # Save intermediate results (in case of crash)
                save_results(results_list)

                print(f"  [OK] Success")

            except Exception as e:
                print(f"  [FAIL] FAILED: {str(e)}")
                # Log failure and continue
                result_row = {
                    'case_number': case_num,
                    'contaminant': contaminant,
                    'media': media_type,
                    'error': str(e),
                }
                results_list.append(result_row)

    # Final save
    total_time = time.time() - start_time
    print("\n" + "=" * 80)
    print("TEST MATRIX COMPLETE")
    print("=" * 80)
    print(f"Total runtime: {total_time/60:.1f} minutes")
    print(f"Results saved to: {RESULTS_FILE}")

    # Generate summary report
    generate_summary_report(results_list, total_time)


def save_results(results_list):
    """Save results to CSV file."""
    if not results_list:
        return

    df = pd.DataFrame(results_list)
    df.to_csv(RESULTS_FILE, index=False)


def generate_summary_report(results_list, total_time):
    """Generate text summary report."""

    df = pd.DataFrame(results_list)

    # Filter successful cases
    df_success = df[~df['removal_efficiency_percent'].isna()].copy()

    with open(SUMMARY_FILE, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("CONTAMINANT-MEDIA TEST MATRIX SUMMARY\n")
        f.write("=" * 80 + "\n\n")

        f.write(f"Total cases run: {len(df)}\n")
        f.write(f"Successful: {len(df_success)}\n")
        f.write(f"Failed: {len(df) - len(df_success)}\n")
        f.write(f"Total runtime: {total_time/3600:.2f} hours\n\n")

        if len(df_success) > 0:
            f.write("REMOVAL EFFICIENCY STATISTICS\n")
            f.write("-" * 80 + "\n")
            f.write(f"Mean:   {df_success['removal_efficiency_percent'].mean():.2f}%\n")
            f.write(f"Median: {df_success['removal_efficiency_percent'].median():.2f}%\n")
            f.write(f"Min:    {df_success['removal_efficiency_percent'].min():.2f}%\n")
            f.write(f"Max:    {df_success['removal_efficiency_percent'].max():.2f}%\n")
            f.write(f"Std:    {df_success['removal_efficiency_percent'].std():.2f}%\n\n")

            f.write("TOP 10 BEST PERFORMING COMBINATIONS\n")
            f.write("-" * 80 + "\n")
            top10 = df_success.nlargest(10, 'removal_efficiency_percent')
            for idx, row in top10.iterrows():
                f.write(f"{row['contaminant']:20s} + {row['media']:15s}: {row['removal_efficiency_percent']:6.2f}%\n")
            f.write("\n")

            f.write("TOP 10 WORST PERFORMING COMBINATIONS\n")
            f.write("-" * 80 + "\n")
            bottom10 = df_success.nsmallest(10, 'removal_efficiency_percent')
            for idx, row in bottom10.iterrows():
                f.write(f"{row['contaminant']:20s} + {row['media']:15s}: {row['removal_efficiency_percent']:6.2f}%\n")
            f.write("\n")

            f.write("REMOVAL EFFICIENCY BY MEDIA TYPE\n")
            f.write("-" * 80 + "\n")
            media_summary = df_success.groupby('media')['removal_efficiency_percent'].agg(['mean', 'std', 'min', 'max'])
            f.write(media_summary.to_string())
            f.write("\n\n")

            f.write("REMOVAL EFFICIENCY BY CONTAMINANT\n")
            f.write("-" * 80 + "\n")
            contam_summary = df_success.groupby('contaminant')['removal_efficiency_percent'].agg(['mean', 'std', 'min', 'max'])
            f.write(contam_summary.to_string())
            f.write("\n\n")

    print(f"Summary report saved to: {SUMMARY_FILE}")


# ==============================================================================
# COMMAND LINE INTERFACE
# ==============================================================================

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(
        description='Run contaminant-media test matrix (102 simulations)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run full test matrix
  python analysis/run_contaminant_media_matrix.py

  # Run with automatic yes to prompts
  python analysis/run_contaminant_media_matrix.py --yes
        """
    )

    parser.add_argument('--yes', '-y', action='store_true',
                       help='Skip confirmation prompt')

    args = parser.parse_args()

    # Confirmation
    if not args.yes:
        print("This will run 102 simulations (17 contaminants × 6 media types)")
        print("Estimated runtime: 2-4 hours")
        print()
        response = input("Continue? [y/N]: ")
        if response.lower() != 'y':
            print("Aborted.")
            sys.exit(0)

    run_test_matrix()
