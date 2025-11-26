"""
Contaminant Property Sensitivity Analysis for MPiRe Model

Focuses on 4 key contaminant transport parameters:
- Kd: Partition coefficient (sorption strength)
- t_1/2: Biodegradation half-life
- Kvol: Volatilization rate constant
- alpha_k: Sorption kinetics rate constant

Emphasis on mass conservation and removal efficiency

Usage:
    python run_contaminant_sensitivity.py

Output:
    - outputs/contaminant_sensitivity_results.csv
    - outputs/contaminant_sensitivity_summary.txt
    - outputs/plots/contaminant_sensitivity_*.png
    - outputs/mass_balance_tracking.csv (detailed mass conservation check)
"""

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import subprocess
import time
from pathlib import Path

# =============================================================================
# PARAMETER RANGES (from PARAMETER_SENSITIVITY_RANGES.md)
# =============================================================================

CONTAMINANT_PARAMS = {
    # Parameter: (min, max, test_points, description)
    'Kd': {
        'min': 0.0,
        'max': 10000.0,
        'test_points': [0.0, 0.5, 5.0, 50.0, 200.0, 800.0, 2000.0, 10000.0],
        'unit': 'L/kg',
        'description': 'Partition coefficient (sorption)',
        'log_scale': True,
    },

    't_half': {
        'min': 0.0,
        'max': 365.0,
        'test_points': [0.0, 1.0, 7.0, 30.0, 100.0, 365.0],
        'unit': 'days',
        'description': 'Biodegradation half-life',
        'log_scale': False,
    },

    'Kh_vol': {  # This is Kvol in the code
        'min': 0.0,
        'max': 1.0,
        'test_points': [0.0, 0.001, 0.01, 0.1, 0.5, 1.0],
        'unit': '1/day',
        'description': 'Volatilization rate constant',
        'log_scale': False,
    },

    'alpha_k': {
        'min': 0.0,
        'max': 0.01,
        'test_points': [0.0, 0.0001, 0.0005, 0.001, 0.005, 0.01],
        'unit': '1/s',
        'description': 'Sorption kinetics rate constant',
        'log_scale': False,
    },
}

# Baseline contaminant parameters (matches current contam.txt)
BASELINE_CONTAM = {
    't_half': 0.0,      # halfbio
    'Kd': 800.0,        # Kd
    'alpha_k': 0.0001,  # alfak
    'cBack': 0.0,       # background water conc
    'skBack': 0.0,      # background soil conc
    'Hc': 0.0,          # Henry's constant
    'kLkG': 0.0,        # mass transfer coeff
    'KLgsur': 0.0,      # surface transfer coeff
    'Kh_vol': 0.0,      # Kvol (volatilization)
}

# =============================================================================
# FILE I/O FUNCTIONS
# =============================================================================

def read_contam():
    """Read current contaminant parameters from contam.txt

    Order in file:
    0: halfbio (t_half)
    1: Kd
    2: alfak (alpha_k)
    3: cBack
    4: skBack
    5: H'_c
    6: (kL/kG)_sur,p
    7: K_Lgsur,p
    8: Kvol (Kh_vol)
    """
    with open('data/inputs/contam.txt', 'r') as f:
        lines = f.readlines()

    return {
        't_half': float(lines[0].strip().split()[0]),
        'Kd': float(lines[1].strip().split()[0]),
        'alpha_k': float(lines[2].strip().split()[0]),
        'cBack': float(lines[3].strip().split()[0]),
        'skBack': float(lines[4].strip().split()[0]),
        'Hc': float(lines[5].strip().split()[0]),
        'kLkG': float(lines[6].strip().split()[0]),
        'KLgsur': float(lines[7].strip().split()[0]),
        'Kh_vol': float(lines[8].strip().split()[0]),
    }

def write_contam(params):
    """Write contaminant parameters to contam.txt

    Order in file:
    0: halfbio (t_half)
    1: Kd
    2: alfak (alpha_k)
    3: cBack
    4: skBack
    5: H'_c
    6: (kL/kG)_sur,p
    7: K_Lgsur,p
    8: Kvol (Kh_vol)
    """
    with open('data/inputs/contam.txt', 'w') as f:
        f.write(f"{params['t_half']}\n")
        f.write(f"{params['Kd']}\n")
        f.write(f"{params['alpha_k']}\n")
        f.write(f"{params['cBack']}\n")
        f.write(f"{params['skBack']}\n")
        f.write(f"{params['Hc']}\n")
        f.write(f"{params['kLkG']}\n")
        f.write(f"{params['KLgsur']}\n")
        f.write(f"{params['Kh_vol']}\n")

def reset_to_baseline():
    """Reset contaminant parameters to baseline"""
    write_contam(BASELINE_CONTAM)

# =============================================================================
# SIMULATION RUNNER
# =============================================================================

def run_simulation():
    """Run bioretention model and extract mass balance metrics"""

    start_time = time.time()

    # Run hydraulic model
    result_hyd = subprocess.run(
        ['python', 'core/hydraulics.py'],
        capture_output=True,
        text=True
    )

    if result_hyd.returncode != 0:
        print(f"  ERROR in hydraulic model:")
        print(f"  {result_hyd.stderr[:200]}")
        return None

    # Run transport model
    result_trans = subprocess.run(
        ['python', 'core/transport.py'],
        capture_output=True,
        text=True
    )

    if result_trans.returncode != 0:
        print(f"  ERROR in transport model:")
        print(f"  {result_trans.stderr[:200]}")
        return None

    runtime = time.time() - start_time

    # Extract detailed mass balance metrics
    metrics = extract_mass_balance_metrics(runtime)

    return metrics

def extract_mass_balance_metrics(runtime):
    """
    Extract comprehensive mass balance metrics from model outputs

    Focus on:
    - Removal efficiency
    - Mass balance error
    - Pathway breakdown (pipe, overflow, storage, degradation)
    """

    metrics = {'runtime': runtime}

    # Parse mass balance summary CSV file
    try:
        import csv
        with open('outputs/mass_balance_summary.csv', 'r') as f:
            reader = csv.DictReader(f)
            data = next(reader)  # Read first (and only) data row

        # Extract key metrics from CSV
        metrics['removal_efficiency'] = float(data['removal_efficiency_percent'])
        metrics['mass_balance_error'] = float(data['mass_balance_error_closure_percent'])
        metrics['mass_effluent'] = float(data['cumulative_effluent_mass_mg'])
        metrics['mass_input'] = float(data['total_input_mg'])
        metrics['mass_pipe'] = float(data['mass_out_pipe_mg'])
        metrics['mass_overflow'] = float(data['mass_out_overflow_mg'])
        metrics['mass_biodegraded'] = float(data['mass_biodegraded_mg'])
        metrics['mass_volatilized'] = float(data['mass_volatilized_mg'])
        metrics['mass_stored'] = float(data['mass_stored_closure_method_mg'])
        metrics['mass_infilt_pond'] = float(data['mass_out_pond_infiltration_mg'])
        metrics['mass_infilt_sz'] = float(data['mass_out_sz_infiltration_mg'])

    except Exception as e:
        print(f"  ERROR reading mass_balance_summary.csv: {e}")
        return None

    # Calculate derived metrics
    if 'mass_input' in metrics and 'mass_effluent' in metrics:
        metrics['mass_removed'] = metrics['mass_input'] - metrics['mass_effluent']

        # Calculate fraction removed by each pathway
        if metrics['mass_input'] > 0:
            metrics['frac_biodegraded'] = metrics.get('mass_biodegraded', 0.0) / metrics['mass_input'] * 100
            metrics['frac_volatilized'] = metrics.get('mass_volatilized', 0.0) / metrics['mass_input'] * 100
            metrics['frac_stored'] = metrics.get('mass_stored', 0.0) / metrics['mass_input'] * 100
            metrics['frac_pipe'] = metrics.get('mass_pipe', 0.0) / metrics['mass_input'] * 100
            metrics['frac_overflow'] = metrics.get('mass_overflow', 0.0) / metrics['mass_input'] * 100

    return metrics

# =============================================================================
# ONE-AT-A-TIME SENSITIVITY ANALYSIS
# =============================================================================

def run_oat_contaminant_analysis():
    """
    Run One-At-a-Time sensitivity for contaminant parameters
    """

    print("="*80)
    print("CONTAMINANT PARAMETER SENSITIVITY ANALYSIS")
    print("One-At-a-Time (OAT) Method")
    print("="*80)
    print()

    total_sims = sum(len(p['test_points']) for p in CONTAMINANT_PARAMS.values()) + 1
    print(f"Parameters to test: {len(CONTAMINANT_PARAMS)}")
    print(f"Total simulations: {total_sims}")
    print()

    results = []

    # Run baseline first
    print("-"*80)
    print("BASELINE SIMULATION")
    print("-"*80)
    print(f"  Kd = {BASELINE_CONTAM['Kd']} L/kg")
    print(f"  t_1/2 = {BASELINE_CONTAM['t_half']} days")
    print(f"  Kvol = {BASELINE_CONTAM['Kh_vol']} 1/day")
    print(f"  alpha_k = {BASELINE_CONTAM['alpha_k']} 1/s")
    print()

    reset_to_baseline()
    baseline_metrics = run_simulation()

    if baseline_metrics is None:
        print("ERROR: Baseline simulation failed!")
        return None

    baseline_metrics['parameter'] = 'BASELINE'
    baseline_metrics['value'] = 'baseline'
    baseline_metrics['Kd'] = BASELINE_CONTAM['Kd']
    baseline_metrics['t_half'] = BASELINE_CONTAM['t_half']
    baseline_metrics['Kh_vol'] = BASELINE_CONTAM['Kh_vol']
    baseline_metrics['alpha_k'] = BASELINE_CONTAM['alpha_k']

    results.append(baseline_metrics)

    print(f"  Removal efficiency: {baseline_metrics['removal_efficiency']:.2f}%")
    print(f"  Mass balance error: {baseline_metrics['mass_balance_error']:.6f}%")
    print(f"  Runtime: {baseline_metrics['runtime']:.1f}s")
    print()

    # Test each parameter
    sim_count = 1

    for param_name, param_info in CONTAMINANT_PARAMS.items():

        print("-"*80)
        print(f"PARAMETER: {param_name}")
        print(f"Description: {param_info['description']}")
        print(f"Range: [{param_info['min']}, {param_info['max']}] {param_info['unit']}")
        print(f"Test points: {len(param_info['test_points'])}")
        print("-"*80)
        print()

        for test_value in param_info['test_points']:

            sim_count += 1
            print(f"[{sim_count}/{total_sims}] Testing {param_name} = {test_value} {param_info['unit']}")

            # Reset to baseline
            reset_to_baseline()

            # Set test parameter
            params = read_contam()
            params[param_name] = test_value
            write_contam(params)

            # Run simulation
            metrics = run_simulation()

            if metrics:
                # Add parameter info
                metrics['parameter'] = param_name
                metrics['value'] = test_value
                metrics['Kd'] = params['Kd']
                metrics['t_half'] = params['t_half']
                metrics['Kh_vol'] = params['Kh_vol']
                metrics['alpha_k'] = params['alpha_k']

                results.append(metrics)

                # Report key results
                removal_delta = metrics['removal_efficiency'] - baseline_metrics['removal_efficiency']
                mass_error = metrics['mass_balance_error']

                print(f"  Removal: {metrics['removal_efficiency']:.2f}% (Δ = {removal_delta:+.2f}%)")
                print(f"  Mass balance error: {mass_error:.6f}%")

                # Flag if mass balance is poor
                if abs(mass_error) > 0.1:
                    print(f"  WARNING: Mass balance error > 0.1%")

                # Show removal mechanisms
                if 'frac_biodegraded' in metrics:
                    print(f"  Biodegraded: {metrics['frac_biodegraded']:.2f}% of input")
                if 'frac_volatilized' in metrics:
                    print(f"  Volatilized: {metrics['frac_volatilized']:.2f}% of input")
                if 'frac_stored' in metrics:
                    print(f"  Stored: {metrics['frac_stored']:.2f}% of input")

            else:
                print(f"  SIMULATION FAILED")

            print()

        # Reset to baseline after each parameter
        reset_to_baseline()

    return results

# =============================================================================
# RESULTS ANALYSIS AND VISUALIZATION
# =============================================================================

def save_results(results):
    """Save results to CSV files"""

    df = pd.DataFrame(results)

    # Main results file
    csv_file = 'outputs/contaminant_sensitivity_results.csv'
    df.to_csv(csv_file, index=False)
    print(f"\nResults saved to: {csv_file}")

    # Detailed mass balance tracking file
    mass_balance_cols = ['parameter', 'value', 'Kd', 't_half', 'Kh_vol', 'alpha_k',
                         'mass_input', 'mass_effluent', 'mass_removed',
                         'mass_pipe', 'mass_overflow', 'mass_biodegraded',
                         'mass_volatilized', 'mass_stored', 'mass_balance_error']

    available_cols = [col for col in mass_balance_cols if col in df.columns]
    df_mass = df[available_cols]

    mass_file = 'outputs/contaminant_mass_balance_tracking.csv'
    df_mass.to_csv(mass_file, index=False)
    print(f"Mass balance tracking saved to: {mass_file}")

    return df

def generate_summary_report(results, baseline_metrics):
    """Generate text summary report"""

    df = pd.DataFrame(results)

    report_file = 'outputs/contaminant_sensitivity_summary.txt'

    with open(report_file, 'w', encoding='utf-8') as f:

        f.write("="*80 + "\n")
        f.write("CONTAMINANT PARAMETER SENSITIVITY ANALYSIS SUMMARY\n")
        f.write("="*80 + "\n\n")

        f.write("BASELINE PERFORMANCE\n")
        f.write("-"*80 + "\n")
        f.write(f"  Kd:                    {baseline_metrics['Kd']:10.1f} L/kg\n")
        f.write(f"  t_1/2:                 {baseline_metrics['t_half']:10.1f} days\n")
        f.write(f"  Kvol:                  {baseline_metrics['Kh_vol']:10.4f} 1/day\n")
        f.write(f"  alpha_k:               {baseline_metrics['alpha_k']:10.4f} 1/s\n")
        f.write(f"\n")
        f.write(f"  Removal Efficiency:    {baseline_metrics['removal_efficiency']:10.2f} %\n")
        f.write(f"  Mass Balance Error:    {baseline_metrics['mass_balance_error']:10.6f} %\n")
        f.write(f"  Mass Input:            {baseline_metrics.get('mass_input', 0):10.1f} mg\n")
        f.write(f"  Mass Effluent:         {baseline_metrics.get('mass_effluent', 0):10.1f} mg\n")
        f.write(f"  Mass Removed:          {baseline_metrics.get('mass_removed', 0):10.1f} mg\n")
        f.write("\n\n")

        # Sensitivity summary for each parameter
        for param_name in CONTAMINANT_PARAMS.keys():

            param_data = df[df['parameter'] == param_name]

            if len(param_data) == 0:
                continue

            f.write("="*80 + "\n")
            f.write(f"PARAMETER: {param_name}\n")
            f.write("="*80 + "\n\n")

            # Removal efficiency range
            removal_min = param_data['removal_efficiency'].min()
            removal_max = param_data['removal_efficiency'].max()
            removal_range = removal_max - removal_min

            # Get values at min/max removal
            min_value = param_data.loc[param_data['removal_efficiency'].idxmin(), 'value']
            max_value = param_data.loc[param_data['removal_efficiency'].idxmax(), 'value']

            # Format values properly (handle both numeric and string)
            if isinstance(min_value, str):
                min_val_str = min_value
            else:
                min_val_str = f"{min_value:.4f}"

            if isinstance(max_value, str):
                max_val_str = max_value
            else:
                max_val_str = f"{max_value:.4f}"

            f.write(f"REMOVAL EFFICIENCY SENSITIVITY:\n")
            f.write(f"  Minimum:  {removal_min:8.2f}% (at {param_name} = {min_val_str})\n")
            f.write(f"  Maximum:  {removal_max:8.2f}% (at {param_name} = {max_val_str})\n")
            f.write(f"  Range:    {removal_range:8.2f} percentage points\n")
            f.write(f"  Baseline: {baseline_metrics['removal_efficiency']:8.2f}%\n")
            f.write("\n")

            # Mass balance error range
            error_min = param_data['mass_balance_error'].min()
            error_max = param_data['mass_balance_error'].max()

            f.write(f"MASS BALANCE ERROR:\n")
            f.write(f"  Minimum:  {error_min:10.6f}%\n")
            f.write(f"  Maximum:  {error_max:10.6f}%\n")
            f.write(f"  Baseline: {baseline_metrics['mass_balance_error']:10.6f}%\n")

            if error_max > 0.1:
                f.write(f"  WARNING: Maximum error exceeds 0.1% threshold\n")

            f.write("\n")

            # Detailed results table
            f.write(f"DETAILED RESULTS:\n")
            f.write(f"{'Value':<12} {'Removal %':<12} {'Delta Removal':<12} {'Mass Error %':<15} {'Biodeg %':<12} {'Vol %':<12}\n")
            f.write("-"*80 + "\n")

            for _, row in param_data.iterrows():
                delta_removal = row['removal_efficiency'] - baseline_metrics['removal_efficiency']
                biodeg = row.get('frac_biodegraded', 0.0)
                vol = row.get('frac_volatilized', 0.0)

                # Format value - handle both numeric and string (like "baseline")
                if isinstance(row['value'], str):
                    value_str = f"{row['value']:<12}"
                else:
                    value_str = f"{row['value']:<12.4f}"

                f.write(f"{value_str} {row['removal_efficiency']:<12.2f} "
                       f"{delta_removal:<+12.2f} {row['mass_balance_error']:<15.6f} "
                       f"{biodeg:<12.2f} {vol:<12.2f}\n")

            f.write("\n\n")

        # Overall ranking
        f.write("="*80 + "\n")
        f.write("PARAMETER SENSITIVITY RANKING\n")
        f.write("="*80 + "\n\n")

        sensitivity_ranking = []
        for param_name in CONTAMINANT_PARAMS.keys():
            param_data = df[df['parameter'] == param_name]
            if len(param_data) > 0:
                removal_range = (param_data['removal_efficiency'].max() -
                               param_data['removal_efficiency'].min())
                sensitivity_ranking.append((param_name, removal_range))

        sensitivity_ranking.sort(key=lambda x: x[1], reverse=True)

        f.write("Ranked by removal efficiency range (sensitivity):\n\n")
        for rank, (param, range_val) in enumerate(sensitivity_ranking, 1):
            f.write(f"{rank}. {param:<15} Range = {range_val:8.2f} percentage points\n")

        f.write("\n")
        f.write("="*80 + "\n")
        f.write("END OF REPORT\n")
        f.write("="*80 + "\n")

    print(f"Summary report saved to: {report_file}")

def plot_contaminant_sensitivity(results, baseline_metrics):
    """Generate comprehensive visualization of contaminant sensitivity"""

    df = pd.DataFrame(results)

    # Create figure with multiple subplots
    fig = plt.figure(figsize=(18, 12))
    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)

    # Color scheme
    colors = {
        'Kd': 'steelblue',
        't_half': 'darkgreen',
        'Kh_vol': 'coral',
        'alpha_k': 'purple',
    }

    # Plot 1: Removal Efficiency vs Each Parameter (2x2 grid)
    for idx, param_name in enumerate(CONTAMINANT_PARAMS.keys()):

        row = idx // 2
        col = idx % 2
        ax = fig.add_subplot(gs[row, col])

        param_data = df[df['parameter'] == param_name].copy()

        if len(param_data) == 0:
            continue

        # Convert value to numeric for proper sorting
        param_data['value_numeric'] = pd.to_numeric(param_data['value'], errors='coerce')
        param_data = param_data.sort_values('value_numeric')

        param_info = CONTAMINANT_PARAMS[param_name]

        # Plot line using numeric values
        ax.plot(param_data['value_numeric'], param_data['removal_efficiency'],
               marker='o', linewidth=2.5, markersize=8,
               color=colors[param_name], label=param_name)

        # Add baseline reference line
        ax.axhline(baseline_metrics['removal_efficiency'],
                  color='red', linestyle='--', linewidth=1.5,
                  label='Baseline', alpha=0.7)

        # Formatting
        ax.set_xlabel(f"{param_name} ({param_info['unit']})", fontsize=11, fontweight='bold')
        ax.set_ylabel('Removal Efficiency (%)', fontsize=11)
        ax.set_title(f"{param_info['description']}", fontsize=12, fontweight='bold')
        ax.grid(alpha=0.3)
        ax.legend(loc='best', fontsize=9)

        # Use log scale if appropriate (only for numeric values)
        if param_info['log_scale']:
            # Check if all numeric values are positive
            if param_data['value_numeric'].min() > 0:
                ax.set_xscale('log')

    # Plot 5: Mass Balance Error vs Parameter Value
    ax5 = fig.add_subplot(gs[2, 0])

    for param_name, color in colors.items():
        param_data = df[df['parameter'] == param_name].sort_values('value')
        if len(param_data) > 0:
            ax5.semilogy(range(len(param_data)), param_data['mass_balance_error'].abs() + 1e-10,
                        marker='o', label=param_name, color=color, linewidth=2)

    ax5.axhline(0.01, color='orange', linestyle='--', linewidth=1.5,
               label='0.01% threshold', alpha=0.7)
    ax5.axhline(0.1, color='red', linestyle='--', linewidth=1.5,
               label='0.1% threshold', alpha=0.7)
    ax5.set_xlabel('Test Point Index', fontsize=11, fontweight='bold')
    ax5.set_ylabel('|Mass Balance Error| (%)', fontsize=11)
    ax5.set_title('Mass Conservation Check', fontsize=12, fontweight='bold')
    ax5.legend(loc='best', fontsize=9)
    ax5.grid(alpha=0.3)

    # Plot 6: Removal Pathways Breakdown (Stacked Bar)
    ax6 = fig.add_subplot(gs[2, 1])

    # Get data for each parameter at max value
    pathway_data = []
    labels = []

    for param_name in CONTAMINANT_PARAMS.keys():
        param_data = df[df['parameter'] == param_name]
        if len(param_data) > 0:
            # Get row with max removal
            max_row = param_data.loc[param_data['removal_efficiency'].idxmax()]

            frac_bio = max_row.get('frac_biodegraded', 0.0)
            frac_vol = max_row.get('frac_volatilized', 0.0)
            frac_stored = max_row.get('frac_stored', 0.0)
            frac_pipe = max_row.get('frac_pipe', 0.0)
            frac_overflow = max_row.get('frac_overflow', 0.0)

            pathway_data.append([frac_stored, frac_bio, frac_vol, frac_pipe, frac_overflow])
            labels.append(f"{param_name}\n(max)")

    # Add baseline
    baseline_row = df[df['parameter'] == 'BASELINE'].iloc[0]
    pathway_data.append([
        baseline_row.get('frac_stored', 0.0),
        baseline_row.get('frac_biodegraded', 0.0),
        baseline_row.get('frac_volatilized', 0.0),
        baseline_row.get('frac_pipe', 0.0),
        baseline_row.get('frac_overflow', 0.0),
    ])
    labels.append('BASELINE')

    pathway_data = np.array(pathway_data).T

    x_pos = np.arange(len(labels))

    ax6.bar(x_pos, pathway_data[0], label='Stored', color='gray', alpha=0.8)
    ax6.bar(x_pos, pathway_data[1], bottom=pathway_data[0],
           label='Biodegraded', color='green', alpha=0.8)
    ax6.bar(x_pos, pathway_data[2], bottom=pathway_data[0] + pathway_data[1],
           label='Volatilized', color='lightblue', alpha=0.8)
    ax6.bar(x_pos, pathway_data[3], bottom=pathway_data[0] + pathway_data[1] + pathway_data[2],
           label='Pipe out', color='orange', alpha=0.8)
    ax6.bar(x_pos, pathway_data[4],
           bottom=pathway_data[0] + pathway_data[1] + pathway_data[2] + pathway_data[3],
           label='Overflow', color='red', alpha=0.8)

    ax6.set_xticks(x_pos)
    ax6.set_xticklabels(labels, fontsize=9)
    ax6.set_ylabel('% of Input Mass', fontsize=11)
    ax6.set_title('Mass Fate Pathways (at max removal)', fontsize=12, fontweight='bold')
    ax6.legend(loc='upper left', fontsize=9)
    ax6.grid(axis='y', alpha=0.3)

    # Plot 7: Sensitivity Tornado
    ax7 = fig.add_subplot(gs[2, 2])

    sensitivity_data = []
    param_names = []

    for param_name in CONTAMINANT_PARAMS.keys():
        param_data = df[df['parameter'] == param_name]
        if len(param_data) > 0:
            removal_min = param_data['removal_efficiency'].min()
            removal_max = param_data['removal_efficiency'].max()

            delta_min = removal_min - baseline_metrics['removal_efficiency']
            delta_max = removal_max - baseline_metrics['removal_efficiency']

            sensitivity_data.append((delta_min, delta_max))
            param_names.append(param_name)

    # Sort by range
    sensitivity_data = [(p, d) for p, d in zip(param_names, sensitivity_data)]
    sensitivity_data.sort(key=lambda x: abs(x[1][1] - x[1][0]))

    param_names = [s[0] for s in sensitivity_data]
    delta_mins = [s[1][0] for s in sensitivity_data]
    delta_maxs = [s[1][1] for s in sensitivity_data]

    y_pos = np.arange(len(param_names))

    for i, (param, dmin, dmax) in enumerate(zip(param_names, delta_mins, delta_maxs)):
        # Negative change
        if dmin < 0:
            ax7.barh(i, abs(dmin), left=dmin, height=0.8,
                    color='coral', alpha=0.7)
        # Positive change
        if dmax > 0:
            ax7.barh(i, dmax, left=0, height=0.8,
                    color='darkgreen', alpha=0.7)

    ax7.axvline(0, color='black', linewidth=2)
    ax7.set_yticks(y_pos)
    ax7.set_yticklabels(param_names)
    ax7.set_xlabel('Δ Removal Efficiency (%)', fontsize=11, fontweight='bold')
    ax7.set_title('Sensitivity Ranking (Tornado)', fontsize=12, fontweight='bold')
    ax7.grid(axis='x', alpha=0.3)

    # Overall title
    fig.suptitle('Contaminant Parameter Sensitivity Analysis\n' +
                'Mass Conservation and Removal Efficiency',
                fontsize=16, fontweight='bold', y=0.98)

    # Save figure
    Path('outputs/plots').mkdir(parents=True, exist_ok=True)
    plot_file = 'outputs/plots/contaminant_sensitivity_comprehensive.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Comprehensive plot saved to: {plot_file}")

    plt.close()

# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == '__main__':

    print("\n" + "="*80)
    print("CONTAMINANT PARAMETER SENSITIVITY ANALYSIS")
    print("MPiRe Bioretention Model")
    print("="*80)
    print()
    print("This script tests 4 key contaminant transport parameters:")
    print("  1. Kd - Partition coefficient (sorption strength)")
    print("  2. t_1/2 - Biodegradation half-life")
    print("  3. Kvol - Volatilization rate constant")
    print("  4. alpha_k - Sorption kinetics rate")
    print()
    print("Focus: Mass conservation and removal efficiency")
    print()

    # Run OAT analysis
    print("Starting One-At-a-Time (OAT) sensitivity analysis...")
    print()

    results = run_oat_contaminant_analysis()

    if results is None or len(results) == 0:
        print("\nERROR: No results generated!")
        exit(1)

    # Get baseline metrics
    baseline_metrics = [r for r in results if r['parameter'] == 'BASELINE'][0]

    # Save results
    print("\n" + "="*80)
    print("SAVING RESULTS")
    print("="*80)

    df = save_results(results)

    # Generate summary report
    generate_summary_report(results, baseline_metrics)

    # Generate plots
    print("\nGenerating visualizations...")
    plot_contaminant_sensitivity(results, baseline_metrics)

    # Reset to baseline
    reset_to_baseline()

    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print()
    print("Output files:")
    print("  - outputs/contaminant_sensitivity_results.csv")
    print("  - outputs/contaminant_mass_balance_tracking.csv")
    print("  - outputs/contaminant_sensitivity_summary.txt")
    print("  - outputs/plots/contaminant_sensitivity_comprehensive.png")
    print()
    print("Baseline parameters have been restored to contam.txt")
    print()
