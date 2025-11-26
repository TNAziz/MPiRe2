"""
Comprehensive One-At-a-Time (OAT) Sensitivity Analysis
for MPiRe Bioretention Model

Based on parameter ranges defined in PARAMETER_SENSITIVITY_RANGES.md

This script varies one parameter at a time across its min/max range
while keeping all other parameters at baseline values.

Usage:
    python run_sensitivity_analysis_oat.py

Output:
    - outputs/sensitivity_oat_results.csv
    - outputs/plots/sensitivity_oat_tornado.png
    - outputs/sensitivity_oat_detailed.txt
"""

import numpy as np
import matplotlib.pyplot as plt
import subprocess
import time
import os
from pathlib import Path

# =============================================================================
# PARAMETER DEFINITIONS
# =============================================================================

# Baseline values (current configuration)
BASELINE = {
    # Geometry (geom.txt)
    'Abott': 280.0,      # m²
    'Df': 0.457,         # m
    'n': 10,             # cells

    # Design (design.txt)
    'Ap': 75.0,          # m²
    'Dp': 0.8,           # m
    'h_W': 0.457,        # m
    'L_W': 4.0,          # m
    'C_W': 1.83,         # -
    'Dsz': 0.305,        # m
    'ninfp': 0.0,        # m/s
    'ninfsz': 0.0,       # m/s

    # Filter media (koef.txt)
    'ro_b': 1.5,         # g/cm³
    'Ks': 0.220,         # m/s
    'nf': 0.40,          # -
    'WP': 0.15,          # -
    'FC': 0.30,          # -
    'foc1': 0.03,        # -
    'ro_oc1': 1.0,       # g/cm³
    'Kh': 0.01,          # m/hr
    'Dm': 1.0e-9,        # m²/s

    # Contaminant (contam.txt)
    'Kd': 800.0,         # L/kg
    't_half': 0.0,       # days
    'theta': 1.06,       # -
    'alpha_k': 0.0,      # 1/s
    'Koc': 10000.0,      # L/kg
    'Kh_vol': 0.0,       # m/hr
    'A_vol': 0.0,        # -
}

# Sensitivity ranges (min, max, priority)
PARAM_RANGES = {
    # CRITICAL PARAMETERS (test first)
    'Ks': (0.05, 0.50, 'CRITICAL'),
    'Kd': (0.0, 10000.0, 'CRITICAL'),
    'Df': (0.30, 1.50, 'CRITICAL'),
    'nf': (0.30, 0.50, 'CRITICAL'),
    'h_W': (0.10, 0.80, 'CRITICAL'),
    'Dsz': (0.10, 0.60, 'CRITICAL'),
    'foc1': (0.01, 0.15, 'CRITICAL'),
    't_half': (0.0, 365.0, 'CRITICAL'),

    # HIGH PRIORITY PARAMETERS
    'Abott': (100.0, 500.0, 'HIGH'),
    'Ap': (25.0, 150.0, 'HIGH'),
    'ro_b': (1.2, 1.8, 'HIGH'),
    'WP': (0.05, 0.25, 'HIGH'),
    'FC': (0.15, 0.40, 'HIGH'),
    'Dm': (1e-10, 1e-8, 'HIGH'),

    # MEDIUM PRIORITY PARAMETERS
    'Dp': (0.30, 1.50, 'MEDIUM'),
    'L_W': (1.0, 10.0, 'MEDIUM'),
    'C_W': (1.4, 2.0, 'MEDIUM'),
    'Kh': (0.001, 0.10, 'MEDIUM'),
    'theta': (1.00, 1.10, 'MEDIUM'),
    'Koc': (100.0, 100000.0, 'MEDIUM'),
}

# Output metrics to track
OUTPUT_METRICS = [
    'peak_pond_depth',     # m
    'peak_sz_depth',       # m
    'total_outflow',       # m³
    'total_overflow',      # m³
    'removal_efficiency',  # %
    'mass_balance_error',  # %
    'runtime',             # seconds
]

# =============================================================================
# FILE MANIPULATION FUNCTIONS
# =============================================================================

def read_geom():
    """Read current geometry parameters"""
    with open('data/inputs/geom.txt', 'r') as f:
        lines = f.readlines()
    return {
        'Abott': float(lines[0].strip().split()[0]),
        'Df': float(lines[1].strip().split()[0]),
        'n': int(lines[2].strip().split()[0]),
        'dt': int(lines[3].strip().split()[0]),
    }

def write_geom(Abott, Df, n, dt=100):
    """Write geometry parameters"""
    with open('data/inputs/geom.txt', 'w') as f:
        f.write(f"{Abott}\n")
        f.write(f"{Df}\n")
        f.write(f"{n}\n")
        f.write(f"{dt}\n")

def read_design():
    """Read current design parameters"""
    with open('data/inputs/design.txt', 'r') as f:
        lines = f.readlines()
    return {
        'Ap': float(lines[0].strip().split()[0]),
        'Dp': float(lines[1].strip().split()[0]),
        'h_W': float(lines[2].strip().split()[0]),
        'L_W': float(lines[3].strip().split()[0]),
        'C_W': float(lines[4].strip().split()[0]),
        'Dsz': float(lines[5].strip().split()[0]),
        'ninfp': float(lines[6].strip().split()[0]),
        'ninfsz': float(lines[7].strip().split()[0]),
    }

def write_design(params):
    """Write design parameters"""
    with open('data/inputs/design.txt', 'w') as f:
        f.write(f"{params['Ap']}\n")
        f.write(f"{params['Dp']}\n")
        f.write(f"{params['h_W']}\n")
        f.write(f"{params['L_W']}\n")
        f.write(f"{params['C_W']}\n")
        f.write(f"{params['Dsz']}\n")
        f.write(f"{params['ninfp']}\n")
        f.write(f"{params['ninfsz']}\n")

def read_koef():
    """Read current filter media parameters"""
    with open('data/inputs/koef.txt', 'r') as f:
        lines = f.readlines()
    return {
        'ro_b': float(lines[0].strip().split()[0]),
        'Ks': float(lines[1].strip().split()[0]),
        'nf': float(lines[2].strip().split()[0]),
        'WP': float(lines[3].strip().split()[0]),
        'FC': float(lines[4].strip().split()[0]),
        'foc1': float(lines[5].strip().split()[0]),
        'ro_oc1': float(lines[6].strip().split()[0]),
        'Kh': float(lines[7].strip().split()[0]),
        'Dm': float(lines[8].strip().split()[0]),
    }

def write_koef(params):
    """Write filter media parameters"""
    with open('data/inputs/koef.txt', 'w') as f:
        f.write(f"{params['ro_b']}\n")
        f.write(f"{params['Ks']}\n")
        f.write(f"{params['nf']}\n")
        f.write(f"{params['WP']}\n")
        f.write(f"{params['FC']}\n")
        f.write(f"{params['foc1']}\n")
        f.write(f"{params['ro_oc1']}\n")
        f.write(f"{params['Kh']}\n")
        f.write(f"{params['Dm']}\n")

def read_contam():
    """Read current contaminant parameters"""
    with open('data/inputs/contam.txt', 'r') as f:
        lines = f.readlines()
    return {
        'Kd': float(lines[0].strip().split()[0]),
        't_half': float(lines[1].strip().split()[0]),
        'theta': float(lines[2].strip().split()[0]),
        'alpha_k': float(lines[3].strip().split()[0]),
        'Koc': float(lines[4].strip().split()[0]),
        'Kh_vol': float(lines[5].strip().split()[0]),
        'A_vol': float(lines[6].strip().split()[0]),
    }

def write_contam(params):
    """Write contaminant parameters"""
    with open('data/inputs/contam.txt', 'w') as f:
        f.write(f"{params['Kd']}\n")
        f.write(f"{params['t_half']}\n")
        f.write(f"{params['theta']}\n")
        f.write(f"{params['alpha_k']}\n")
        f.write(f"{params['Koc']}\n")
        f.write(f"{params['Kh_vol']}\n")
        f.write(f"{params['A_vol']}\n")

# =============================================================================
# SIMULATION RUNNER
# =============================================================================

def run_simulation():
    """Run the bioretention model and extract key metrics"""
    start_time = time.time()

    # Run hydraulic model
    result_hyd = subprocess.run(
        ['python', 'BioretentionFieldCell2_LW.py'],
        capture_output=True,
        text=True
    )

    if result_hyd.returncode != 0:
        print(f"  ERROR in hydraulic model: {result_hyd.stderr}")
        return None

    # Run transport model
    result_trans = subprocess.run(
        ['python', 'kvalitetCHwComm_LW_CrankNicolson.py'],
        capture_output=True,
        text=True
    )

    if result_trans.returncode != 0:
        print(f"  ERROR in transport model: {result_trans.stderr}")
        return None

    runtime = time.time() - start_time

    # Extract metrics from outputs
    metrics = extract_metrics(runtime)

    return metrics

def extract_metrics(runtime):
    """Extract performance metrics from output files"""
    metrics = {'runtime': runtime}

    # Read hydraulic output
    try:
        hyd_data = np.loadtxt('outputs/outC.txt', skiprows=1)
        metrics['peak_pond_depth'] = np.max(hyd_data[:, 1])  # hp
        metrics['peak_sz_depth'] = np.max(hyd_data[:, 4])    # hsz

        dt = 100.0  # seconds
        metrics['total_outflow'] = np.sum(hyd_data[:, 8]) * dt  # Qpipe
        metrics['total_overflow'] = np.sum(hyd_data[:, 3]) * dt  # Qover
    except Exception as e:
        print(f"  ERROR reading hydraulic output: {e}")
        return None

    # Read transport output (mass balance summary)
    try:
        with open('outputs/mass_balance_summary.txt', 'r') as f:
            lines = f.readlines()
            for line in lines:
                if 'Removal Efficiency:' in line:
                    metrics['removal_efficiency'] = float(line.split(':')[1].strip().replace('%', ''))
                elif 'Mass Balance Error:' in line:
                    metrics['mass_balance_error'] = float(line.split(':')[1].strip().replace('%', ''))
    except Exception as e:
        print(f"  ERROR reading mass balance: {e}")
        return None

    return metrics

# =============================================================================
# SENSITIVITY ANALYSIS FUNCTIONS
# =============================================================================

def run_oat_analysis(param_subset='CRITICAL'):
    """
    Run One-At-a-Time sensitivity analysis

    Parameters:
    -----------
    param_subset : str
        'CRITICAL', 'HIGH', 'MEDIUM', or 'ALL'
    """

    # Filter parameters by priority
    if param_subset == 'ALL':
        params_to_test = PARAM_RANGES
    else:
        params_to_test = {k: v for k, v in PARAM_RANGES.items()
                         if v[2] == param_subset}

    print("="*80)
    print(f"ONE-AT-A-TIME SENSITIVITY ANALYSIS: {param_subset} PARAMETERS")
    print("="*80)
    print(f"\nTesting {len(params_to_test)} parameters")
    print(f"Each parameter tested at: MIN, BASELINE, MAX")
    print(f"Total simulations: {len(params_to_test) * 3 + 1}")
    print()

    # Create results storage
    results = []

    # Run baseline simulation first
    print("-"*80)
    print("BASELINE SIMULATION")
    print("-"*80)
    reset_to_baseline()
    baseline_metrics = run_simulation()

    if baseline_metrics is None:
        print("ERROR: Baseline simulation failed!")
        return None

    results.append({
        'parameter': 'BASELINE',
        'value': 'baseline',
        'priority': '-',
        **baseline_metrics
    })

    print(f"  Runtime: {baseline_metrics['runtime']:.1f}s")
    print(f"  Removal efficiency: {baseline_metrics['removal_efficiency']:.2f}%")
    print(f"  Mass balance error: {baseline_metrics['mass_balance_error']:.4f}%")
    print()

    # Test each parameter at min and max
    for i, (param_name, (min_val, max_val, priority)) in enumerate(params_to_test.items(), 1):

        print("-"*80)
        print(f"Parameter {i}/{len(params_to_test)}: {param_name}")
        print(f"  Priority: {priority}")
        print(f"  Range: [{min_val}, {max_val}]")
        print(f"  Baseline: {BASELINE[param_name]}")
        print("-"*80)

        # Test MIN value
        print(f"\n  Testing MIN value ({min_val})...")
        set_parameter(param_name, min_val)
        metrics_min = run_simulation()

        if metrics_min:
            results.append({
                'parameter': param_name,
                'value': min_val,
                'priority': priority,
                **metrics_min
            })
            print(f"    Removal eff: {metrics_min['removal_efficiency']:.2f}% "
                  f"(Delta: {metrics_min['removal_efficiency'] - baseline_metrics['removal_efficiency']:+.2f}%)")
        else:
            print(f"    FAILED")

        # Reset to baseline
        reset_to_baseline()

        # Test MAX value
        print(f"\n  Testing MAX value ({max_val})...")
        set_parameter(param_name, max_val)
        metrics_max = run_simulation()

        if metrics_max:
            results.append({
                'parameter': param_name,
                'value': max_val,
                'priority': priority,
                **metrics_max
            })
            print(f"    Removal eff: {metrics_max['removal_efficiency']:.2f}% "
                  f"(Delta: {metrics_max['removal_efficiency'] - baseline_metrics['removal_efficiency']:+.2f}%)")
        else:
            print(f"    FAILED")

        # Reset to baseline
        reset_to_baseline()
        print()

    # Save results
    save_results(results, param_subset)

    # Generate plots
    plot_results(results, baseline_metrics, param_subset)

    return results

def set_parameter(param_name, value):
    """Set a single parameter to specified value"""

    # Geometry parameters
    if param_name in ['Abott', 'Df', 'n']:
        geom = read_geom()
        geom[param_name] = value
        write_geom(geom['Abott'], geom['Df'], geom['n'], geom['dt'])

    # Design parameters
    elif param_name in ['Ap', 'Dp', 'h_W', 'L_W', 'C_W', 'Dsz', 'ninfp', 'ninfsz']:
        design = read_design()
        design[param_name] = value
        write_design(design)

    # Filter media parameters
    elif param_name in ['ro_b', 'Ks', 'nf', 'WP', 'FC', 'foc1', 'ro_oc1', 'Kh', 'Dm']:
        koef = read_koef()
        koef[param_name] = value
        write_koef(koef)

    # Contaminant parameters
    elif param_name in ['Kd', 't_half', 'theta', 'alpha_k', 'Koc', 'Kh_vol', 'A_vol']:
        contam = read_contam()
        contam[param_name] = value
        write_contam(contam)

def reset_to_baseline():
    """Reset all parameters to baseline values"""

    # Geometry
    write_geom(BASELINE['Abott'], BASELINE['Df'], BASELINE['n'], 100)

    # Design
    design_params = {k: BASELINE[k] for k in ['Ap', 'Dp', 'h_W', 'L_W', 'C_W',
                                                'Dsz', 'ninfp', 'ninfsz']}
    write_design(design_params)

    # Filter media
    koef_params = {k: BASELINE[k] for k in ['ro_b', 'Ks', 'nf', 'WP', 'FC',
                                              'foc1', 'ro_oc1', 'Kh', 'Dm']}
    write_koef(koef_params)

    # Contaminant
    contam_params = {k: BASELINE[k] for k in ['Kd', 't_half', 'theta',
                                                'alpha_k', 'Koc', 'Kh_vol', 'A_vol']}
    write_contam(contam_params)

# =============================================================================
# RESULTS ANALYSIS AND VISUALIZATION
# =============================================================================

def save_results(results, param_subset):
    """Save results to CSV and detailed text file"""

    import pandas as pd

    df = pd.DataFrame(results)

    # Save CSV
    csv_file = f'outputs/sensitivity_oat_{param_subset.lower()}_results.csv'
    df.to_csv(csv_file, index=False)
    print(f"\nResults saved to: {csv_file}")

    # Save detailed text summary
    txt_file = f'outputs/sensitivity_oat_{param_subset.lower()}_summary.txt'
    with open(txt_file, 'w') as f:
        f.write("="*80 + "\n")
        f.write(f"ONE-AT-A-TIME SENSITIVITY ANALYSIS: {param_subset} PARAMETERS\n")
        f.write("="*80 + "\n\n")

        baseline = df[df['parameter'] == 'BASELINE'].iloc[0]

        f.write("BASELINE RESULTS:\n")
        f.write("-"*80 + "\n")
        for metric in OUTPUT_METRICS:
            f.write(f"  {metric:25s}: {baseline[metric]:12.4f}\n")
        f.write("\n")

        f.write("SENSITIVITY SUMMARY:\n")
        f.write("-"*80 + "\n")
        f.write(f"{'Parameter':<15} {'Value':<12} {'Removal Eff':<15} {'Delta':<12} {'% Change':<12}\n")
        f.write("-"*80 + "\n")

        for _, row in df[df['parameter'] != 'BASELINE'].iterrows():
            delta = row['removal_efficiency'] - baseline['removal_efficiency']
            pct_change = (delta / baseline['removal_efficiency']) * 100
            f.write(f"{row['parameter']:<15} {str(row['value']):<12.4} "
                   f"{row['removal_efficiency']:12.2f}% {delta:+12.2f}% {pct_change:+12.2f}%\n")

    print(f"Detailed summary saved to: {txt_file}")

def plot_results(results, baseline_metrics, param_subset):
    """Generate tornado plots showing sensitivity"""

    import pandas as pd

    df = pd.DataFrame(results)

    # Calculate sensitivity indices for each parameter
    sensitivity = []

    params = df[df['parameter'] != 'BASELINE']['parameter'].unique()

    for param in params:
        param_data = df[df['parameter'] == param]

        if len(param_data) == 2:  # min and max
            min_row = param_data.iloc[0]
            max_row = param_data.iloc[1]

            # Calculate range of removal efficiency
            removal_range = abs(max_row['removal_efficiency'] -
                              min_row['removal_efficiency'])

            # Calculate relative sensitivity index
            baseline_removal = baseline_metrics['removal_efficiency']
            relative_sensitivity = (removal_range / baseline_removal) * 100

            sensitivity.append({
                'parameter': param,
                'removal_range': removal_range,
                'relative_sensitivity': relative_sensitivity,
                'min_removal': min(min_row['removal_efficiency'],
                                  max_row['removal_efficiency']),
                'max_removal': max(min_row['removal_efficiency'],
                                  max_row['removal_efficiency']),
            })

    sens_df = pd.DataFrame(sensitivity)
    sens_df = sens_df.sort_values('removal_range', ascending=True)

    # Create tornado plot
    fig, ax = plt.subplots(figsize=(12, 8))

    baseline_removal = baseline_metrics['removal_efficiency']

    y_pos = np.arange(len(sens_df))

    for i, row in sens_df.iterrows():
        left = row['min_removal'] - baseline_removal
        right = row['max_removal'] - baseline_removal

        ax.barh(i, right, left=0, height=0.8,
               color='steelblue', alpha=0.7)
        ax.barh(i, left, left=left, height=0.8,
               color='coral', alpha=0.7)

    ax.axvline(0, color='black', linewidth=2)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(sens_df['parameter'])
    ax.set_xlabel('Change in Removal Efficiency from Baseline (%)', fontsize=12)
    ax.set_title(f'OAT Sensitivity Analysis: {param_subset} Parameters\n'
                f'Baseline Removal Efficiency: {baseline_removal:.2f}%',
                fontsize=14, fontweight='bold')
    ax.grid(axis='x', alpha=0.3)

    plt.tight_layout()

    # Create plots directory if needed
    Path('outputs/plots').mkdir(parents=True, exist_ok=True)

    plot_file = f'outputs/plots/sensitivity_oat_{param_subset.lower()}_tornado.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Tornado plot saved to: {plot_file}")

    plt.close()

# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == '__main__':

    print("\n" + "="*80)
    print("MPiRe BIORETENTION MODEL - ONE-AT-A-TIME SENSITIVITY ANALYSIS")
    print("="*80)
    print("\nThis script will test parameter sensitivity by varying one parameter")
    print("at a time across its min/max range while keeping others at baseline.\n")

    # Ask user which parameter subset to test
    print("Select parameter priority level to test:")
    print("  1. CRITICAL only (8 parameters, ~27 simulations, ~2 hours)")
    print("  2. CRITICAL + HIGH (14 parameters, ~45 simulations, ~3.5 hours)")
    print("  3. ALL parameters (22 parameters, ~69 simulations, ~5.5 hours)")
    print()

    choice = input("Enter choice (1/2/3) [default: 1]: ").strip()

    if choice == '2':
        # Run CRITICAL first, then HIGH
        print("\n" + "="*80)
        print("PHASE 1: CRITICAL PARAMETERS")
        print("="*80 + "\n")
        results_critical = run_oat_analysis('CRITICAL')

        print("\n" + "="*80)
        print("PHASE 2: HIGH PRIORITY PARAMETERS")
        print("="*80 + "\n")
        results_high = run_oat_analysis('HIGH')

    elif choice == '3':
        # Run all at once
        results_all = run_oat_analysis('ALL')

    else:
        # Default: CRITICAL only
        results_critical = run_oat_analysis('CRITICAL')

    print("\n" + "="*80)
    print("SENSITIVITY ANALYSIS COMPLETE")
    print("="*80)
    print("\nCheck the outputs/ directory for results and plots.")
    print()
