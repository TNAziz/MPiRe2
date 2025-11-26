"""
Regenerate summary report and plots from existing sensitivity results

Use this if the analysis completed but report generation failed.

Usage:
    python regenerate_contaminant_reports.py
"""

import pandas as pd
import sys

# Import functions from main script
from run_contaminant_sensitivity import (
    generate_summary_report,
    plot_contaminant_sensitivity,
    CONTAMINANT_PARAMS
)

print("="*80)
print("REGENERATING CONTAMINANT SENSITIVITY REPORTS")
print("="*80)
print()

# Load saved results
try:
    results_file = 'outputs/contaminant_sensitivity_results.csv'
    df = pd.read_csv(results_file)
    print(f"Loaded results from: {results_file}")
    print(f"  Total simulations: {len(df)}")
    print()
except FileNotFoundError:
    print(f"ERROR: Could not find {results_file}")
    print("Please run the full analysis first:")
    print("  python run_contaminant_sensitivity.py")
    sys.exit(1)

# Convert 'value' column to numeric where possible, leave as string for baseline
# This handles the "baseline" string in the baseline row
df['value_numeric'] = pd.to_numeric(df['value'], errors='coerce')

# Convert to list of dicts (format expected by functions)
results = df.to_dict('records')

# Get baseline metrics
baseline_metrics = [r for r in results if r['parameter'] == 'BASELINE']
if len(baseline_metrics) == 0:
    print("ERROR: No baseline results found in CSV")
    sys.exit(1)

baseline_metrics = baseline_metrics[0]

print(f"Baseline removal efficiency: {baseline_metrics['removal_efficiency']:.2f}%")
print()

# Generate summary report
print("Generating summary report...")
try:
    generate_summary_report(results, baseline_metrics)
    print("  Summary report generated successfully")
except Exception as e:
    print(f"  ERROR: {e}")

# Generate plots
print("\nGenerating plots...")
try:
    plot_contaminant_sensitivity(results, baseline_metrics)
    print("  Plots generated successfully")
except Exception as e:
    print(f"  ERROR: {e}")

print()
print("="*80)
print("REGENERATION COMPLETE")
print("="*80)
print()
print("Output files:")
print("  - outputs/contaminant_sensitivity_summary.txt")
print("  - outputs/plots/contaminant_sensitivity_comprehensive.png")
print()
