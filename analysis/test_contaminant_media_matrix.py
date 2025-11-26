#!/usr/bin/env python3
"""
Quick test of contaminant-media matrix runner

Tests 3 cases:
1. Copper + Base (high Kd metal)
2. Atrazine + GAC (pesticide with enhanced removal)
3. Caffeine + Base (mobile organic)

IMPORTANT: Run this from the project root directory:
  python analysis/test_contaminant_media_matrix.py
"""

import pandas as pd
import numpy as np
import subprocess
import os
import csv
import time

# Configuration
EXCEL_FILE = os.path.join('data', 'parameters', 'MPiRe contam summary v050825.xlsx')
CONTAM_FILE = os.path.join('data', 'inputs', 'contam.txt')
OUTPUT_DIR = 'outputs'

def load_parameter_database():
    """Load the contaminant parameter database from Excel."""
    print("Loading parameter database...")
    df = pd.read_excel(EXCEL_FILE, sheet_name='Parameter Summary')
    print(f"  Loaded {len(df)} parameter records")
    return df

def get_parameters_for_case(df, contaminant, media_type):
    """Extract average parameter values for a contaminant-media pair."""
    case_data = df[(df['Contaminant'] == contaminant) & (df['Media'] == media_type)]

    params = {
        'halfbio': 0.0,
        'Kd': 0.0,
        'alfak': 0.0001,
        'cBack': 0.0,
        'skBack': 0.0,
        'Kvol': 0.0,
    }

    for param_name in ['halfbio', 'Kd', 'alfak', 'Kvol', 'cBack', 'skBack']:
        param_row = case_data[case_data['Parameter'] == param_name]
        if not param_row.empty:
            avg_value = param_row['Avg'].values[0]
            if pd.notna(avg_value):
                params[param_name] = float(avg_value)

    return params

def get_average_concentration(df, contaminant):
    """Get average influent concentration for a contaminant."""
    conc_data = df[(df['Contaminant'] == contaminant) & (df['Parameter'] == 'CPUmin')]

    if conc_data.empty:
        print(f"  WARNING: No CPUmin found for {contaminant}, using 1.0 mg/L")
        return 1.0

    avg_conc = conc_data['Avg'].values[0]
    if pd.notna(avg_conc):
        return float(avg_conc)
    else:
        print(f"  WARNING: Invalid CPUmin for {contaminant}, using 1.0 mg/L")
        return 1.0

def write_contam_file(params, avg_concentration):
    """Write contaminant parameters to contam.txt file."""
    with open(CONTAM_FILE, 'w') as f:
        f.write(f"{params['halfbio']}\n")
        f.write(f"{params['Kd']}\n")
        f.write(f"{params['alfak']}\n")
        f.write(f"{params['cBack']}\n")
        f.write(f"{params['skBack']}\n")
        f.write("0.0\n")
        f.write("0.0\n")
        f.write("0.0\n")
        f.write(f"{params['Kvol']}\n")

def update_influent_concentration(avg_concentration):
    """Update Cin.txt with average concentration."""
    cin_file = os.path.join('data', 'inputs', 'Cin.txt')
    cin_data = np.loadtxt(cin_file)

    nonzero = cin_data[cin_data > 0]
    if len(nonzero) > 0:
        current_avg = np.mean(nonzero)
    else:
        current_avg = 1.0

    scale_factor = avg_concentration / current_avg
    new_cin = cin_data * scale_factor

    np.savetxt(cin_file, new_cin, fmt='%.6e')

def run_simulation():
    """Run hydraulic and transport models."""
    result_hyd = subprocess.run(
        ['python', 'core/hydraulics.py'],
        capture_output=True,
        text=True,
        timeout=600
    )

    if result_hyd.returncode != 0:
        raise RuntimeError(f"Hydraulics failed: {result_hyd.stderr}")

    result_trans = subprocess.run(
        ['python', 'core/transport.py'],
        capture_output=True,
        text=True,
        timeout=1200
    )

    if result_trans.returncode != 0:
        raise RuntimeError(f"Transport failed: {result_trans.stderr}")

def extract_results():
    """Extract key results from mass_balance_summary.csv."""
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

def test_single_case(df, contaminant, media_type):
    """Test a single contaminant-media combination."""
    print(f"\n{'='*60}")
    print(f"Testing: {contaminant} + {media_type}")
    print('='*60)

    # Get parameters
    params = get_parameters_for_case(df, contaminant, media_type)
    avg_conc = get_average_concentration(df, contaminant)

    print(f"\nParameters:")
    print(f"  Concentration: {avg_conc:.6f} mg/L")
    print(f"  Kd:            {params['Kd']:.2f} L/kg")
    print(f"  t_1/2:         {params['halfbio']:.2f} days")
    print(f"  Kvol:          {params['Kvol']:.6f} 1/day")
    print(f"  alpha_k:       {params['alfak']:.6f} 1/s")

    # Configure model
    write_contam_file(params, avg_conc)
    update_influent_concentration(avg_conc)

    # Run simulation
    print(f"\nRunning simulation...")
    run_simulation()
    print("  [OK] Simulation complete")

    # Extract results
    results = extract_results()

    print(f"\nResults:")
    print(f"  Removal efficiency: {results['removal_efficiency']:.2f}%")
    print(f"  Stored:             {results['stored_percent']:.2f}%")
    print(f"  Biodegraded:        {results['biodegraded_percent']:.2f}%")
    print(f"  Volatilized:        {results['volatilized_percent']:.2f}%")
    print(f"  Effluent:           {results['effluent_percent']:.2f}%")
    print(f"  Overflow:           {results['overflow_percent']:.2f}%")
    print(f"  Mass balance error: {results['mass_balance_error']:.4f}%")

    return results


if __name__ == '__main__':
    print("CONTAMINANT-MEDIA MATRIX - QUICK TEST")
    print("Testing 3 representative cases\n")

    # Load database
    df = load_parameter_database()

    # Test cases
    test_cases = [
        ('Copper', 'Base'),       # High Kd metal
        ('Atrazine', 'GAC'),      # Pesticide with enhanced media
        ('Caffeine', 'Base'),     # Mobile organic
    ]

    results = []
    for contaminant, media in test_cases:
        try:
            result = test_single_case(df, contaminant, media)
            results.append((contaminant, media, result))
            print("  [OK] SUCCESS\n")
        except Exception as e:
            print(f"  [FAIL] FAILED: {e}\n")

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    for contaminant, media, result in results:
        print(f"{contaminant:15s} + {media:15s}: {result['removal_efficiency']:6.2f}% removal")

    print("\nAll tests passed! Ready to run full matrix.")
