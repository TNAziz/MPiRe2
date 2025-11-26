"""
Comprehensive Visualization Tool for Sensitivity Analysis Results

Generates publication-quality plots and summary tables from
OAT and 2D sensitivity analysis results.

Usage:
    python visualize_sensitivity_results.py

Features:
    - Tornado plots (parameter sensitivity ranking)
    - Spider plots (multi-metric sensitivity)
    - Scatter matrix (parameter correlations)
    - Summary statistics tables
    - Comparative analysis across metrics

Output:
    - outputs/plots/sensitivity_comprehensive_report.png
    - outputs/sensitivity_analysis_report.txt
    - outputs/sensitivity_analysis_report.pdf (if reportlab installed)
"""

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
import glob

# =============================================================================
# DATA LOADING
# =============================================================================

def load_oat_results():
    """Load all available OAT sensitivity results"""

    results = {}

    # Look for OAT result files
    oat_files = glob.glob('outputs/sensitivity_oat_*_results.csv')

    for file in oat_files:
        # Extract priority level from filename
        priority = file.split('_')[-2]  # e.g., 'critical', 'high'
        df = pd.read_csv(file)
        results[priority] = df

    return results

def load_2d_results():
    """Load all available 2D interaction results"""

    results = {}

    # Look for 2D result files
    files_2d = glob.glob('outputs/sensitivity_2d_*_results.csv')

    for file in files_2d:
        # Extract parameter pair from filename
        parts = file.split('_')
        param1 = parts[3]
        param2 = parts[4].replace('.csv', '')
        pair = f"{param1}_{param2}"

        df = pd.read_csv(file)
        results[pair] = df

    return results

# =============================================================================
# TORNADO PLOT (COMPREHENSIVE)
# =============================================================================

def create_comprehensive_tornado_plot(oat_results):
    """
    Create comprehensive tornado plot showing sensitivity of all parameters
    across multiple metrics
    """

    # Combine all OAT results
    all_data = pd.concat(oat_results.values(), ignore_index=True)

    # Get baseline
    baseline = all_data[all_data['parameter'] == 'BASELINE'].iloc[0]

    # Calculate sensitivity for each parameter
    sensitivity_data = []

    params = all_data[all_data['parameter'] != 'BASELINE']['parameter'].unique()

    for param in params:
        param_data = all_data[all_data['parameter'] == param]

        if len(param_data) >= 2:
            # Get min/max values
            removal_values = param_data['removal_efficiency'].values
            removal_min = np.min(removal_values)
            removal_max = np.max(removal_values)
            removal_range = removal_max - removal_min

            outflow_values = param_data['total_outflow'].values
            outflow_min = np.min(outflow_values)
            outflow_max = np.max(outflow_values)
            outflow_range = outflow_max - outflow_min

            sensitivity_data.append({
                'parameter': param,
                'priority': param_data['priority'].iloc[0],
                'removal_range': removal_range,
                'removal_min': removal_min - baseline['removal_efficiency'],
                'removal_max': removal_max - baseline['removal_efficiency'],
                'outflow_range': outflow_range,
                'outflow_pct_change': (outflow_range / baseline['total_outflow']) * 100,
            })

    sens_df = pd.DataFrame(sensitivity_data)
    sens_df = sens_df.sort_values('removal_range', ascending=True)

    # Create figure with two subplots
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))

    # Plot 1: Removal Efficiency Tornado
    y_pos = np.arange(len(sens_df))

    priority_colors = {
        'CRITICAL': ('darkred', 'darkgreen'),
        'HIGH': ('indianred', 'mediumseagreen'),
        'MEDIUM': ('lightcoral', 'lightgreen'),
    }

    for i, row in enumerate(sens_df.itertuples()):
        priority = row.priority
        colors = priority_colors.get(priority, ('steelblue', 'coral'))

        # Positive change (right)
        if row.removal_max > 0:
            ax1.barh(i, row.removal_max, left=0, height=0.8,
                    color=colors[1], alpha=0.7)
        # Negative change (left)
        if row.removal_min < 0:
            ax1.barh(i, abs(row.removal_min), left=row.removal_min, height=0.8,
                    color=colors[0], alpha=0.7)

    ax1.axvline(0, color='black', linewidth=2)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(sens_df['parameter'])
    ax1.set_xlabel('Change in Removal Efficiency from Baseline (%)', fontsize=12)
    ax1.set_title('Parameter Sensitivity: Removal Efficiency',
                 fontsize=13, fontweight='bold')
    ax1.grid(axis='x', alpha=0.3)

    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='darkred', alpha=0.7, label='Decrease (CRITICAL)'),
        Patch(facecolor='darkgreen', alpha=0.7, label='Increase (CRITICAL)'),
        Patch(facecolor='indianred', alpha=0.7, label='Decrease (HIGH)'),
        Patch(facecolor='mediumseagreen', alpha=0.7, label='Increase (HIGH)'),
    ]
    ax1.legend(handles=legend_elements, loc='lower right', fontsize=9)

    # Plot 2: Total Outflow Tornado
    sens_df_outflow = sens_df.sort_values('outflow_pct_change', ascending=True)
    y_pos2 = np.arange(len(sens_df_outflow))

    for i, row in enumerate(sens_df_outflow.itertuples()):
        ax2.barh(i, row.outflow_pct_change, height=0.8,
                color='steelblue', alpha=0.7)

    ax2.set_yticks(y_pos2)
    ax2.set_yticklabels(sens_df_outflow['parameter'])
    ax2.set_xlabel('% Change in Total Outflow from Baseline', fontsize=12)
    ax2.set_title('Parameter Sensitivity: Total Outflow',
                 fontsize=13, fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)

    fig.suptitle('Comprehensive Sensitivity Analysis: All Parameters',
                fontsize=15, fontweight='bold', y=0.98)

    plt.tight_layout()

    Path('outputs/plots').mkdir(parents=True, exist_ok=True)
    plot_file = 'outputs/plots/sensitivity_tornado_comprehensive.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Comprehensive tornado plot saved to: {plot_file}")

    plt.close()

    return sens_df

# =============================================================================
# SPIDER/RADAR PLOT (MULTI-METRIC)
# =============================================================================

def create_spider_plot(oat_results):
    """
    Create spider/radar plot showing how top parameters affect
    multiple performance metrics
    """

    # Combine all OAT results
    all_data = pd.concat(oat_results.values(), ignore_index=True)

    # Get baseline
    baseline = all_data[all_data['parameter'] == 'BASELINE'].iloc[0]

    # Select top 5 most sensitive parameters (by removal efficiency range)
    sensitivity = []
    params = all_data[all_data['parameter'] != 'BASELINE']['parameter'].unique()

    for param in params:
        param_data = all_data[all_data['parameter'] == param]
        if len(param_data) >= 2:
            removal_range = (param_data['removal_efficiency'].max() -
                           param_data['removal_efficiency'].min())
            sensitivity.append((param, removal_range))

    # Sort and get top 5
    top_params = sorted(sensitivity, key=lambda x: x[1], reverse=True)[:5]
    top_param_names = [p[0] for p in top_params]

    # Metrics to compare (normalized 0-100)
    metrics = [
        'removal_efficiency',
        'peak_pond_depth',
        'peak_sz_depth',
        'total_outflow',
        'mass_balance_error',
    ]

    metric_labels = [
        'Removal\nEfficiency',
        'Peak Pond\nDepth',
        'Peak SZ\nDepth',
        'Total\nOutflow',
        'Mass Balance\nError',
    ]

    # Create spider plot
    fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))

    # Calculate angles for each metric
    angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
    angles += angles[:1]  # Complete the circle

    # Plot for each parameter
    colors = plt.cm.Set2(np.linspace(0, 1, len(top_param_names)))

    for i, param in enumerate(top_param_names):
        param_data = all_data[all_data['parameter'] == param]

        # Calculate normalized sensitivity for each metric
        values = []
        for metric in metrics:
            if len(param_data) >= 2:
                metric_range = param_data[metric].max() - param_data[metric].min()
                baseline_val = baseline[metric]

                # Normalize to 0-100 scale (% change from baseline)
                if baseline_val != 0:
                    normalized = (metric_range / baseline_val) * 100
                else:
                    normalized = 0

                values.append(min(normalized, 100))  # Cap at 100%
            else:
                values.append(0)

        values += values[:1]  # Complete the circle

        ax.plot(angles, values, 'o-', linewidth=2, label=param, color=colors[i])
        ax.fill(angles, values, alpha=0.15, color=colors[i])

    # Customize plot
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metric_labels, fontsize=11)
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(['20%', '40%', '60%', '80%', '100%'], fontsize=9)
    ax.grid(True, alpha=0.3)

    ax.set_title('Multi-Metric Sensitivity: Top 5 Parameters\n' +
                '(% Change from Baseline)',
                fontsize=14, fontweight='bold', pad=20)

    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=11)

    plt.tight_layout()

    plot_file = 'outputs/plots/sensitivity_spider_multimetric.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Spider plot saved to: {plot_file}")

    plt.close()

# =============================================================================
# SCATTER MATRIX (PARAMETER CORRELATIONS)
# =============================================================================

def create_scatter_matrix(oat_results):
    """
    Create scatter matrix showing correlations between parameters
    and performance metrics
    """

    # Combine all OAT results
    all_data = pd.concat(oat_results.values(), ignore_index=True)
    all_data = all_data[all_data['parameter'] != 'BASELINE']

    # Select key metrics
    metrics = ['removal_efficiency', 'total_outflow', 'peak_pond_depth',
              'mass_balance_error']

    # Create scatter matrix
    fig, axes = plt.subplots(len(metrics), len(metrics), figsize=(16, 16))

    for i, metric_y in enumerate(metrics):
        for j, metric_x in enumerate(metrics):

            ax = axes[i, j]

            if i == j:
                # Diagonal: histogram
                ax.hist(all_data[metric_x].dropna(), bins=20,
                       color='steelblue', alpha=0.7, edgecolor='black')
                ax.set_ylabel('Frequency', fontsize=9)

            else:
                # Off-diagonal: scatter plot
                # Color by priority
                priority_colors = {
                    'CRITICAL': 'red',
                    'HIGH': 'orange',
                    'MEDIUM': 'blue',
                    'LOW': 'gray',
                }

                for priority, color in priority_colors.items():
                    subset = all_data[all_data['priority'] == priority]
                    if len(subset) > 0:
                        ax.scatter(subset[metric_x], subset[metric_y],
                                 alpha=0.6, s=40, color=color, label=priority)

                # Add correlation coefficient
                valid_data = all_data[[metric_x, metric_y]].dropna()
                if len(valid_data) > 2:
                    corr = valid_data[metric_x].corr(valid_data[metric_y])
                    ax.text(0.05, 0.95, f'r={corr:.2f}',
                           transform=ax.transAxes, fontsize=9,
                           verticalalignment='top',
                           bbox=dict(boxstyle='round', facecolor='white', alpha=0.7))

            # Labels
            if i == len(metrics) - 1:
                ax.set_xlabel(metric_x.replace('_', ' ').title(), fontsize=10)
            if j == 0:
                ax.set_ylabel(metric_y.replace('_', ' ').title(), fontsize=10)

            ax.tick_params(labelsize=8)
            ax.grid(alpha=0.3)

    # Add legend to top-right plot
    axes[0, -1].legend(loc='upper right', fontsize=8)

    fig.suptitle('Scatter Matrix: Performance Metric Correlations',
                fontsize=15, fontweight='bold', y=0.995)

    plt.tight_layout()

    plot_file = 'outputs/plots/sensitivity_scatter_matrix.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"Scatter matrix saved to: {plot_file}")

    plt.close()

# =============================================================================
# 2D INTERACTION SUMMARY
# =============================================================================

def create_2d_interaction_summary(results_2d):
    """Create summary visualization of 2D interactions"""

    if len(results_2d) == 0:
        print("No 2D interaction results found.")
        return

    # Create grid of small multiples showing all interactions
    n_interactions = len(results_2d)
    n_cols = 3
    n_rows = int(np.ceil(n_interactions / n_cols))

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(15, 5*n_rows))
    axes = axes.flatten() if n_interactions > 1 else [axes]

    for idx, (pair, df) in enumerate(results_2d.items()):

        ax = axes[idx]

        # Get parameter names
        params = df.columns[:2].tolist()  # First two columns are parameters
        param1, param2 = params

        # Create simple scatter plot colored by removal efficiency
        scatter = ax.scatter(df[param1], df[param2],
                           c=df['removal_efficiency'],
                           cmap='RdYlGn', vmin=0, vmax=100,
                           s=100, alpha=0.7, edgecolors='black')

        ax.set_xlabel(param1, fontsize=11)
        ax.set_ylabel(param2, fontsize=11)
        ax.set_title(f'{param1} × {param2}', fontsize=12, fontweight='bold')
        ax.grid(alpha=0.3)

        # Add colorbar
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label('Removal %', fontsize=9)

    # Hide unused subplots
    for idx in range(n_interactions, len(axes)):
        axes[idx].axis('off')

    fig.suptitle('2D Parameter Interaction Summary',
                fontsize=15, fontweight='bold', y=0.995)

    plt.tight_layout()

    plot_file = 'outputs/plots/sensitivity_2d_summary.png'
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"2D interaction summary saved to: {plot_file}")

    plt.close()

# =============================================================================
# TEXT REPORT GENERATION
# =============================================================================

def generate_text_report(oat_results, results_2d, sens_df):
    """Generate comprehensive text report"""

    report_file = 'outputs/sensitivity_analysis_report.txt'

    with open(report_file, 'w') as f:

        f.write("="*80 + "\n")
        f.write("COMPREHENSIVE SENSITIVITY ANALYSIS REPORT\n")
        f.write("MPiRe Bioretention Model\n")
        f.write("="*80 + "\n\n")

        # SECTION 1: OAT Results Summary
        f.write("SECTION 1: ONE-AT-A-TIME (OAT) SENSITIVITY ANALYSIS\n")
        f.write("-"*80 + "\n\n")

        all_data = pd.concat(oat_results.values(), ignore_index=True)
        baseline = all_data[all_data['parameter'] == 'BASELINE'].iloc[0]

        f.write("BASELINE PERFORMANCE:\n")
        f.write(f"  Removal Efficiency:    {baseline['removal_efficiency']:8.2f} %\n")
        f.write(f"  Total Outflow:         {baseline['total_outflow']:8.2f} m3\n")
        f.write(f"  Peak Pond Depth:       {baseline['peak_pond_depth']:8.3f} m\n")
        f.write(f"  Peak SZ Depth:         {baseline['peak_sz_depth']:8.3f} m\n")
        f.write(f"  Mass Balance Error:    {baseline['mass_balance_error']:8.4f} %\n")
        f.write(f"  Simulation Runtime:    {baseline['runtime']:8.1f} s\n\n")

        f.write("TOP 10 MOST SENSITIVE PARAMETERS (by Removal Efficiency Range):\n")
        f.write(f"{'Rank':<6} {'Parameter':<15} {'Priority':<12} {'Range (% pts)':<15} "
               f"{'Min Change':<15} {'Max Change':<15}\n")
        f.write("-"*80 + "\n")

        top10 = sens_df.nlargest(10, 'removal_range')

        for rank, row in enumerate(top10.itertuples(), 1):
            f.write(f"{rank:<6} {row.parameter:<15} {row.priority:<12} "
                   f"{row.removal_range:>13.2f}   "
                   f"{row.removal_min:>13.2f}   "
                   f"{row.removal_max:>13.2f}\n")

        f.write("\n")

        # SECTION 2: Critical Parameters
        f.write("\nSECTION 2: CRITICAL PARAMETER DETAILS\n")
        f.write("-"*80 + "\n\n")

        critical_params = sens_df[sens_df['priority'] == 'CRITICAL'].nlargest(5, 'removal_range')

        for row in critical_params.itertuples():
            f.write(f"Parameter: {row.parameter}\n")
            f.write(f"  Removal Efficiency Range: {row.removal_range:.2f} percentage points\n")
            f.write(f"  Removal Change (min to max): {row.removal_min:+.2f}% to {row.removal_max:+.2f}%\n")
            f.write(f"  Outflow % Change: {row.outflow_pct_change:+.2f}%\n")
            f.write("\n")

        # SECTION 3: 2D Interactions
        if len(results_2d) > 0:
            f.write("\nSECTION 3: TWO-PARAMETER INTERACTIONS\n")
            f.write("-"*80 + "\n\n")

            f.write(f"Number of interaction pairs tested: {len(results_2d)}\n\n")

            for pair, df in results_2d.items():
                f.write(f"Interaction: {pair}\n")
                f.write(f"  Removal Efficiency Range: "
                       f"{df['removal_efficiency'].min():.2f}% to "
                       f"{df['removal_efficiency'].max():.2f}%\n")
                f.write(f"  Total simulations: {len(df)}\n")
                f.write("\n")

        # SECTION 4: Recommendations
        f.write("\nSECTION 4: RECOMMENDATIONS FOR PARAMETER ESTIMATION\n")
        f.write("-"*80 + "\n\n")

        f.write("Based on sensitivity analysis results, prioritize calibration/measurement of:\n\n")

        top5_critical = sens_df[sens_df['priority'] == 'CRITICAL'].nlargest(5, 'removal_range')

        for rank, row in enumerate(top5_critical.itertuples(), 1):
            f.write(f"{rank}. {row.parameter}\n")
            f.write(f"   Rationale: {row.removal_range:.1f}% pts range in removal efficiency\n")

        f.write("\n")
        f.write("Lower priority parameters (small sensitivity) can use literature values.\n")

        # SECTION 5: Summary Statistics
        f.write("\n\nSECTION 5: SUMMARY STATISTICS\n")
        f.write("-"*80 + "\n\n")

        f.write(f"Total parameters tested: {len(sens_df)}\n")
        f.write(f"  CRITICAL priority: {len(sens_df[sens_df['priority'] == 'CRITICAL'])}\n")
        f.write(f"  HIGH priority: {len(sens_df[sens_df['priority'] == 'HIGH'])}\n")
        f.write(f"  MEDIUM priority: {len(sens_df[sens_df['priority'] == 'MEDIUM'])}\n")
        f.write(f"\nTotal simulations run: {len(all_data)}\n")

        f.write("\n" + "="*80 + "\n")
        f.write("END OF REPORT\n")
        f.write("="*80 + "\n")

    print(f"\nText report saved to: {report_file}")

# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == '__main__':

    print("\n" + "="*80)
    print("SENSITIVITY ANALYSIS VISUALIZATION TOOL")
    print("="*80 + "\n")

    # Load results
    print("Loading results...")
    oat_results = load_oat_results()
    results_2d = load_2d_results()

    if len(oat_results) == 0:
        print("\nNo OAT sensitivity results found!")
        print("Please run run_sensitivity_analysis_oat.py first.")
        exit(1)

    print(f"  Found {len(oat_results)} OAT result files")
    print(f"  Found {len(results_2d)} 2D interaction result files\n")

    # Generate visualizations
    print("Generating visualizations...\n")

    print("1. Creating comprehensive tornado plot...")
    sens_df = create_comprehensive_tornado_plot(oat_results)

    print("2. Creating multi-metric spider plot...")
    create_spider_plot(oat_results)

    print("3. Creating scatter matrix...")
    create_scatter_matrix(oat_results)

    if len(results_2d) > 0:
        print("4. Creating 2D interaction summary...")
        create_2d_interaction_summary(results_2d)

    # Generate text report
    print("\n5. Generating text report...")
    generate_text_report(oat_results, results_2d, sens_df)

    print("\n" + "="*80)
    print("VISUALIZATION COMPLETE")
    print("="*80)
    print("\nGenerated files:")
    print("  - outputs/plots/sensitivity_tornado_comprehensive.png")
    print("  - outputs/plots/sensitivity_spider_multimetric.png")
    print("  - outputs/plots/sensitivity_scatter_matrix.png")
    if len(results_2d) > 0:
        print("  - outputs/plots/sensitivity_2d_summary.png")
    print("  - outputs/sensitivity_analysis_report.txt")
    print()
