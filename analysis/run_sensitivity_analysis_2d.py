"""
Two-Parameter Interaction Sensitivity Analysis
for MPiRe Bioretention Model

Tests combinations of two critical parameters to identify
non-linear interactions and synergistic effects.

Key interactions to explore:
1. Kd × Ks (sorption × hydraulic conductivity)
2. Df × nf (depth × porosity - affects residence time)
3. h_W × Ks (weir height × conductivity - flow partitioning)
4. Kd × t_half (sorption × biodegradation)

Usage:
    python run_sensitivity_analysis_2d.py

Output:
    - outputs/sensitivity_2d_[param1]_[param2]_results.csv
    - outputs/plots/sensitivity_2d_[param1]_[param2]_heatmap.png
    - outputs/sensitivity_2d_interactions_summary.txt
"""

import numpy as np
import matplotlib.pyplot as plt
import subprocess
import time
import os
from pathlib import Path
import pandas as pd

# Import file manipulation functions from OAT script
from run_sensitivity_analysis_oat import (
    read_geom, write_geom, read_design, write_design,
    read_koef, write_koef, read_contam, write_contam,
    run_simulation, BASELINE
)

# =============================================================================
# 2D INTERACTION DEFINITIONS
# =============================================================================

# Define parameter pairs to test for interactions
INTERACTION_PAIRS = [
    # (param1, param2, param1_range, param2_range, n_points, description)
    ('Kd', 'Ks',
     (0.0, 1000.0), (0.05, 0.40), 5,
     'Sorption × Hydraulic Conductivity'),

    ('Df', 'nf',
     (0.30, 1.00), (0.30, 0.50), 5,
     'Filter Depth × Porosity (residence time)'),

    ('h_W', 'Ks',
     (0.20, 0.70), (0.05, 0.40), 5,
     'Weir Height × Conductivity (flow partitioning)'),

    ('Kd', 't_half',
     (0.0, 1000.0), (0.0, 100.0), 5,
     'Sorption × Biodegradation'),

    ('Abott', 'Ap',
     (200.0, 400.0), (50.0, 125.0), 4,
     'Cell Area × Pond Area (area ratio)'),

    ('Df', 'Dsz',
     (0.30, 0.80), (0.15, 0.50), 4,
     'Filter Depth × Submerged Zone Depth'),
]

# =============================================================================
# SIMULATION FUNCTIONS
# =============================================================================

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
# 2D SENSITIVITY ANALYSIS
# =============================================================================

def run_2d_analysis(param1, param2, range1, range2, n_points, description):
    """
    Run 2D sensitivity analysis for a parameter pair

    Parameters:
    -----------
    param1, param2 : str
        Names of parameters to vary
    range1, range2 : tuple
        (min, max) for each parameter
    n_points : int
        Number of points to sample along each axis
    description : str
        Description of the interaction
    """

    print("="*80)
    print(f"2D INTERACTION ANALYSIS: {param1} × {param2}")
    print(description)
    print("="*80)
    print(f"\n{param1} range: [{range1[0]}, {range1[1]}]")
    print(f"{param2} range: [{range2[0]}, {range2[1]}]")
    print(f"Grid resolution: {n_points} × {n_points} = {n_points**2} simulations")
    print()

    # Create parameter grids
    param1_values = np.linspace(range1[0], range1[1], n_points)
    param2_values = np.linspace(range2[0], range2[1], n_points)

    # Initialize results storage
    results = []

    # Run simulations on grid
    total_sims = n_points * n_points
    sim_count = 0

    for i, val1 in enumerate(param1_values):
        for j, val2 in enumerate(param2_values):

            sim_count += 1
            print(f"Simulation {sim_count}/{total_sims}: "
                  f"{param1}={val1:.4f}, {param2}={val2:.4f}")

            # Reset to baseline
            reset_to_baseline()

            # Set both parameters
            set_parameter(param1, val1)
            set_parameter(param2, val2)

            # Run simulation
            metrics = run_simulation()

            if metrics:
                results.append({
                    param1: val1,
                    param2: val2,
                    **metrics
                })
                print(f"  Removal eff: {metrics['removal_efficiency']:.2f}%, "
                      f"Runtime: {metrics['runtime']:.1f}s")
            else:
                print(f"  FAILED")

            print()

    # Reset to baseline
    reset_to_baseline()

    # Save and visualize results
    if len(results) > 0:
        save_2d_results(results, param1, param2, description)
        plot_2d_results(results, param1, param2, range1, range2, description)

    return results

def save_2d_results(results, param1, param2, description):
    """Save 2D interaction results to CSV"""

    df = pd.DataFrame(results)

    csv_file = f'outputs/sensitivity_2d_{param1}_{param2}_results.csv'
    df.to_csv(csv_file, index=False)

    print(f"\nResults saved to: {csv_file}")

def plot_2d_results(results, param1, param2, range1, range2, description):
    """Generate heatmap and contour plots for 2D sensitivity"""

    df = pd.DataFrame(results)

    # Create grids for plotting
    param1_unique = sorted(df[param1].unique())
    param2_unique = sorted(df[param2].unique())

    n1 = len(param1_unique)
    n2 = len(param2_unique)

    # Initialize grids
    removal_grid = np.full((n2, n1), np.nan)
    outflow_grid = np.full((n2, n1), np.nan)

    # Fill grids
    for _, row in df.iterrows():
        i = param1_unique.index(row[param1])
        j = param2_unique.index(row[param2])
        removal_grid[j, i] = row['removal_efficiency']
        outflow_grid[j, i] = row['total_outflow']

    # Create figure with subplots
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    # Plot 1: Removal Efficiency Heatmap
    im1 = ax1.imshow(removal_grid, origin='lower', aspect='auto',
                     extent=[range1[0], range1[1], range2[0], range2[1]],
                     cmap='RdYlGn', vmin=0, vmax=100)
    ax1.set_xlabel(param1, fontsize=12)
    ax1.set_ylabel(param2, fontsize=12)
    ax1.set_title('Removal Efficiency (%)', fontsize=13, fontweight='bold')

    # Add contour lines
    X, Y = np.meshgrid(param1_unique, param2_unique)
    contours1 = ax1.contour(X, Y, removal_grid, colors='black',
                           alpha=0.4, linewidths=0.5)
    ax1.clabel(contours1, inline=True, fontsize=8)

    cbar1 = plt.colorbar(im1, ax=ax1)
    cbar1.set_label('Removal Efficiency (%)', fontsize=11)

    # Plot 2: Total Outflow Heatmap
    im2 = ax2.imshow(outflow_grid, origin='lower', aspect='auto',
                     extent=[range1[0], range1[1], range2[0], range2[1]],
                     cmap='Blues')
    ax2.set_xlabel(param1, fontsize=12)
    ax2.set_ylabel(param2, fontsize=12)
    ax2.set_title('Total Outflow (m³)', fontsize=13, fontweight='bold')

    # Add contour lines
    contours2 = ax2.contour(X, Y, outflow_grid, colors='black',
                           alpha=0.4, linewidths=0.5)
    ax2.clabel(contours2, inline=True, fontsize=8)

    cbar2 = plt.colorbar(im2, ax=ax2)
    cbar2.set_label('Total Outflow (m³)', fontsize=11)

    # Overall title
    fig.suptitle(f'2D Sensitivity Analysis: {description}',
                fontsize=14, fontweight='bold', y=1.00)

    plt.tight_layout()

    # Save plot
    Path('outputs/plots').mkdir(parents=True, exist_ok=True)
    plot_file = f'outputs/plots/sensitivity_2d_{param1}_{param2}_heatmap.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Heatmap saved to: {plot_file}")

    plt.close()

    # Create interaction strength plot
    plot_interaction_strength(results, param1, param2, description)

def plot_interaction_strength(results, param1, param2, description):
    """
    Plot to assess interaction strength (non-additivity)

    If effects are purely additive, lines should be parallel.
    Non-parallel lines indicate interactions.
    """

    df = pd.DataFrame(results)

    param1_unique = sorted(df[param1].unique())
    param2_unique = sorted(df[param2].unique())

    fig, ax = plt.subplots(figsize=(10, 6))

    # Plot removal efficiency vs param1 for different values of param2
    colors = plt.cm.viridis(np.linspace(0, 1, len(param2_unique)))

    for i, val2 in enumerate(param2_unique):
        subset = df[df[param2] == val2].sort_values(param1)
        ax.plot(subset[param1], subset['removal_efficiency'],
               marker='o', label=f'{param2}={val2:.3f}',
               color=colors[i], linewidth=2)

    ax.set_xlabel(param1, fontsize=12)
    ax.set_ylabel('Removal Efficiency (%)', fontsize=12)
    ax.set_title(f'Interaction Plot: {description}\n' +
                '(Parallel lines = no interaction, Non-parallel = interaction)',
                fontsize=13, fontweight='bold')
    ax.legend(loc='best', fontsize=10)
    ax.grid(alpha=0.3)

    plt.tight_layout()

    plot_file = f'outputs/plots/sensitivity_2d_{param1}_{param2}_interaction.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Interaction plot saved to: {plot_file}")

    plt.close()

# =============================================================================
# INTERACTION METRICS
# =============================================================================

def calculate_interaction_index(results, param1, param2):
    """
    Calculate interaction strength index

    Returns a metric quantifying how much the parameters interact
    (0 = no interaction, higher = stronger interaction)
    """

    df = pd.DataFrame(results)

    param1_unique = sorted(df[param1].unique())
    param2_unique = sorted(df[param2].unique())

    # Calculate expected values assuming no interaction (additive)
    # and compare to actual values

    # Get baseline (middle values)
    mid1 = param1_unique[len(param1_unique)//2]
    mid2 = param2_unique[len(param2_unique)//2]

    baseline = df[(df[param1] == mid1) & (df[param2] == mid2)]

    if len(baseline) == 0:
        return None

    baseline_removal = baseline['removal_efficiency'].values[0]

    # Calculate interaction strength as variance from additivity
    interaction_deviations = []

    for val1 in param1_unique:
        for val2 in param2_unique:

            if val1 == mid1 and val2 == mid2:
                continue  # Skip baseline

            # Get actual removal
            actual = df[(df[param1] == val1) & (df[param2] == val2)]
            if len(actual) == 0:
                continue
            actual_removal = actual['removal_efficiency'].values[0]

            # Calculate expected removal (additive model)
            effect1 = df[(df[param1] == val1) & (df[param2] == mid2)]
            effect2 = df[(df[param1] == mid1) & (df[param2] == val2)]

            if len(effect1) == 0 or len(effect2) == 0:
                continue

            expected_removal = (effect1['removal_efficiency'].values[0] +
                              effect2['removal_efficiency'].values[0] -
                              baseline_removal)

            # Deviation from additivity
            deviation = abs(actual_removal - expected_removal)
            interaction_deviations.append(deviation)

    if len(interaction_deviations) == 0:
        return None

    # Interaction index = mean absolute deviation from additivity
    interaction_index = np.mean(interaction_deviations)

    return interaction_index

# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == '__main__':

    print("\n" + "="*80)
    print("MPiRe BIORETENTION MODEL - 2D INTERACTION SENSITIVITY ANALYSIS")
    print("="*80)
    print("\nThis script tests pairs of parameters to identify interactions")
    print("and non-linear effects.\n")

    # Ask user which interactions to test
    print("Available interaction pairs:")
    for i, (p1, p2, r1, r2, n, desc) in enumerate(INTERACTION_PAIRS, 1):
        print(f"  {i}. {desc}")
        print(f"     {p1} × {p2} ({n}×{n} = {n**2} simulations)")

    print("\nSelect which interactions to test:")
    print("  A. All interactions (~150 simulations, ~13 hours)")
    print("  1-6. Individual interaction")
    print()

    choice = input("Enter choice (A or 1-6) [default: 1]: ").strip().upper()

    all_results = {}
    interaction_indices = {}

    if choice == 'A':
        # Run all interactions
        for p1, p2, r1, r2, n, desc in INTERACTION_PAIRS:
            print("\n" + "="*80)
            results = run_2d_analysis(p1, p2, r1, r2, n, desc)
            all_results[f"{p1}_{p2}"] = results

            # Calculate interaction index
            idx = calculate_interaction_index(results, p1, p2)
            if idx is not None:
                interaction_indices[f"{p1}_{p2}"] = idx

    else:
        # Run single interaction
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(INTERACTION_PAIRS):
                p1, p2, r1, r2, n, desc = INTERACTION_PAIRS[idx]
                results = run_2d_analysis(p1, p2, r1, r2, n, desc)
                all_results[f"{p1}_{p2}"] = results

                idx_val = calculate_interaction_index(results, p1, p2)
                if idx_val is not None:
                    interaction_indices[f"{p1}_{p2}"] = idx_val
        except:
            print("Invalid choice, running default (Kd × Ks)")
            p1, p2, r1, r2, n, desc = INTERACTION_PAIRS[0]
            results = run_2d_analysis(p1, p2, r1, r2, n, desc)
            all_results[f"{p1}_{p2}"] = results

            idx_val = calculate_interaction_index(results, p1, p2)
            if idx_val is not None:
                interaction_indices[f"{p1}_{p2}"] = idx_val

    # Save summary of interaction strengths
    if interaction_indices:
        summary_file = 'outputs/sensitivity_2d_interactions_summary.txt'
        with open(summary_file, 'w') as f:
            f.write("="*80 + "\n")
            f.write("2D SENSITIVITY ANALYSIS - INTERACTION STRENGTH SUMMARY\n")
            f.write("="*80 + "\n\n")
            f.write("Interaction Index = Mean absolute deviation from additive model\n")
            f.write("Higher values indicate stronger parameter interactions\n\n")
            f.write(f"{'Parameter Pair':<30} {'Interaction Index':<20}\n")
            f.write("-"*80 + "\n")

            # Sort by interaction strength
            sorted_interactions = sorted(interaction_indices.items(),
                                        key=lambda x: x[1], reverse=True)

            for pair, index in sorted_interactions:
                f.write(f"{pair:<30} {index:>18.4f}\n")

        print(f"\nInteraction summary saved to: {summary_file}")

    print("\n" + "="*80)
    print("2D SENSITIVITY ANALYSIS COMPLETE")
    print("="*80)
    print("\nCheck the outputs/ directory for results and plots.")
    print()
