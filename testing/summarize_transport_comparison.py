"""
import sys
Transport Model Mass Balance Comparison Summary.

Based on console output from both models.
"""
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import output_path, plot_path

print("=" * 80)
print("TRANSPORT MODEL MASS BALANCE COMPARISON")
print("Using Resampled Hydrograph Results")
print("=" * 80)

# Mass balance data from console outputs
results = {
    'Explicit': {
        'Initial Mass': 2.58,
        'Total Mass In': 1613.32,
        'Mass Out (Pipe)': 1126.46,
        'Mass Out (Overflow)': 655.49,
        'Mass Out (Pond Infiltration)': 0.00,
        'Mass Out (SZ Infiltration)': 0.00,
        'Total Mass Out': 1781.96,
        'Final Mass Stored': 126.41,
        'Total Mass Reacted': 8.31,
        'Mass Balance Error': -300.77,
        'Relative Error (%)': -18.6135
    },
    'Crank-Nicolson': {
        'Initial Mass': 2.58,
        'Total Mass In': 1613.32,
        'Mass Out (Pipe)': 1159.25,
        'Mass Out (Overflow)': 655.49,
        'Mass Out (Pond Infiltration)': 0.00,
        'Mass Out (SZ Infiltration)': 0.00,
        'Total Mass Out': 1814.74,
        'Final Mass Stored': 118.78,
        'Total Mass Reacted': 8.45,
        'Mass Balance Error': -326.07,
        'Relative Error (%)': -20.1790
    }
}

print("\n" + "=" * 80)
print("MASS BALANCE SUMMARY (mg)")
print("=" * 80)

print("\n{:35s} {:>15s} {:>15s} {:>15s}".format(
    "Component", "Explicit", "Crank-Nicolson", "Difference"))
print("-" * 80)

for key in ['Initial Mass', 'Total Mass In', 'Mass Out (Pipe)',
            'Mass Out (Overflow)', 'Total Mass Out', 'Final Mass Stored',
            'Total Mass Reacted', 'Mass Balance Error']:
    exp_val = results['Explicit'][key]
    cn_val = results['Crank-Nicolson'][key]
    diff = cn_val - exp_val
    print("{:35s} {:15.2f} {:15.2f} {:15.2f}".format(key, exp_val, cn_val, diff))

print("\n" + "=" * 80)
print("RELATIVE ERROR COMPARISON")
print("=" * 80)
print(f"Explicit Method:        {results['Explicit']['Relative Error (%)']:8.4f}%")
print(f"Crank-Nicolson Method:  {results['Crank-Nicolson']['Relative Error (%)']:8.4f}%")
diff_err = results['Crank-Nicolson']['Relative Error (%)'] - results['Explicit']['Relative Error (%)']
print(f"Difference (CN - Exp):  {diff_err:8.4f}%")

print("\n" + "=" * 80)
print("ANALYSIS")
print("=" * 80)

# Calculate mass accounting
exp_accounted = (results['Explicit']['Total Mass Out'] +
                 results['Explicit']['Final Mass Stored'] +
                 results['Explicit']['Total Mass Reacted'])
cn_accounted = (results['Crank-Nicolson']['Total Mass Out'] +
                results['Crank-Nicolson']['Final Mass Stored'] +
                results['Crank-Nicolson']['Total Mass Reacted'])

exp_total = results['Explicit']['Initial Mass'] + results['Explicit']['Total Mass In']
cn_total = results['Crank-Nicolson']['Initial Mass'] + results['Crank-Nicolson']['Total Mass In']

print(f"\nEXPLICIT METHOD:")
print(f"  Total available:  {exp_total:.2f} mg (Initial + In)")
print(f"  Total accounted:  {exp_accounted:.2f} mg (Out + Stored + Reacted)")
print(f"  Unaccounted:      {exp_total - exp_accounted:.2f} mg")
print(f"  Error %:          {(exp_total - exp_accounted)/exp_total*100:.4f}%")

print(f"\nCRANK-NICOLSON METHOD:")
print(f"  Total available:  {cn_total:.2f} mg (Initial + In)")
print(f"  Total accounted:  {cn_accounted:.2f} mg (Out + Stored + Reacted)")
print(f"  Unaccounted:      {cn_total - cn_accounted:.2f} mg")
print(f"  Error %:          {(cn_total - cn_accounted)/cn_total*100:.4f}%")

print("\n" + "-" * 80)
print("KEY OBSERVATIONS:")
print("-" * 80)
print(f"1. Same inflow: {results['Explicit']['Total Mass In']:.2f} mg")
print(f"2. Pipe outflow differs by: {results['Crank-Nicolson']['Mass Out (Pipe)'] - results['Explicit']['Mass Out (Pipe)']:.2f} mg")
pipe_diff_pct = abs(results['Crank-Nicolson']['Mass Out (Pipe)'] - results['Explicit']['Mass Out (Pipe)'])/results['Explicit']['Mass Out (Pipe)']*100
print(f"   ({pipe_diff_pct:.2f}% difference)")
print(f"3. Final storage differs by: {results['Explicit']['Final Mass Stored'] - results['Crank-Nicolson']['Final Mass Stored']:.2f} mg")
storage_diff_pct = abs(results['Explicit']['Final Mass Stored'] - results['Crank-Nicolson']['Final Mass Stored'])/results['Explicit']['Final Mass Stored']*100
print(f"   ({storage_diff_pct:.2f}% difference)")
print(f"4. CN has {abs(diff_err):.2f}% WORSE mass balance error than Explicit")

print("\n" + "=" * 80)
print("VERDICT")
print("=" * 80)

if abs(results['Explicit']['Relative Error (%)']) < abs(results['Crank-Nicolson']['Relative Error (%)']):
    print("[RESULT] EXPLICIT method has BETTER mass conservation")
    print(f"  Explicit error:       {abs(results['Explicit']['Relative Error (%)']):7.4f}%")
    print(f"  Crank-Nicolson error: {abs(results['Crank-Nicolson']['Relative Error (%)']):7.4f}%")
    print(f"  Advantage:            {abs(results['Crank-Nicolson']['Relative Error (%)']) - abs(results['Explicit']['Relative Error (%)']):7.4f}%")
else:
    print("[RESULT] CRANK-NICOLSON method has BETTER mass conservation")
    print(f"  Crank-Nicolson error: {abs(results['Crank-Nicolson']['Relative Error (%)']):7.4f}%")
    print(f"  Explicit error:       {abs(results['Explicit']['Relative Error (%)']):7.4f}%")
    print(f"  Advantage:            {abs(results['Explicit']['Relative Error (%)']) - abs(results['Crank-Nicolson']['Relative Error (%)']):7.4f}%")

print("\n[WARNING] Both methods show POOR mass balance errors (>10%)")
print("          This suggests issues beyond numerical scheme:")
print("          - Contaminant storage calculation may be incorrect")
print("          - Sorption/reaction accounting needs verification")
print("          - Initial conditions for contaminant distribution")
print("\n[NOTE] Hydraulic mass balance was GOOD (0.68% error)")
print("       The contaminant transport has separate issues!")

# Create visualization
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Mass balance components
methods = ['Explicit', 'Crank-Nicolson']
components = ['Pipe Out', 'Overflow', 'Stored', 'Reacted']
exp_values = [results['Explicit']['Mass Out (Pipe)'],
              results['Explicit']['Mass Out (Overflow)'],
              results['Explicit']['Final Mass Stored'],
              results['Explicit']['Total Mass Reacted']]
cn_values = [results['Crank-Nicolson']['Mass Out (Pipe)'],
             results['Crank-Nicolson']['Mass Out (Overflow)'],
             results['Crank-Nicolson']['Final Mass Stored'],
             results['Crank-Nicolson']['Total Mass Reacted']]

x = np.arange(len(components))
width = 0.35

axes[0, 0].bar(x - width/2, exp_values, width, label='Explicit', alpha=0.8, color='blue')
axes[0, 0].bar(x + width/2, cn_values, width, label='Crank-Nicolson', alpha=0.8, color='red')
axes[0, 0].set_ylabel('Mass (mg)', fontsize=11)
axes[0, 0].set_title('Mass Balance Components', fontsize=12, fontweight='bold')
axes[0, 0].set_xticks(x)
axes[0, 0].set_xticklabels(components)
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3, axis='y')

# Plot 2: Relative errors
errors = [abs(results['Explicit']['Relative Error (%)']),
          abs(results['Crank-Nicolson']['Relative Error (%)'])]
colors = ['blue', 'red']
bars = axes[0, 1].bar(methods, errors, color=colors, alpha=0.8)
axes[0, 1].axhline(y=5, color='orange', linestyle='--', label='5% threshold', linewidth=2)
axes[0, 1].axhline(y=10, color='darkred', linestyle='--', label='10% threshold', linewidth=2)
axes[0, 1].set_ylabel('Absolute Error (%)', fontsize=11)
axes[0, 1].set_title('Mass Balance Error Comparison', fontsize=12, fontweight='bold')
axes[0, 1].legend()
axes[0, 1].grid(True, alpha=0.3, axis='y')
# Add value labels on bars
for bar in bars:
    height = bar.get_height()
    axes[0, 1].text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.2f}%', ha='center', va='bottom', fontweight='bold')

# Plot 3: Explicit method pie chart
labels_exp = ['Pipe Out', 'Overflow', 'Stored', 'Reacted', 'ERROR']
sizes_exp = [results['Explicit']['Mass Out (Pipe)'],
             results['Explicit']['Mass Out (Overflow)'],
             results['Explicit']['Final Mass Stored'],
             results['Explicit']['Total Mass Reacted'],
             abs(results['Explicit']['Mass Balance Error'])]
colors_pie = ['#ff9999', '#66b3ff', '#99ff99', '#ffcc99', '#ff6666']

axes[1, 0].pie(sizes_exp, labels=labels_exp, colors=colors_pie, autopct='%1.1f%%',
               startangle=90)
axes[1, 0].set_title('Explicit Method\nMass Distribution', fontsize=11, fontweight='bold')

# Plot 4: Crank-Nicolson pie chart
sizes_cn = [results['Crank-Nicolson']['Mass Out (Pipe)'],
            results['Crank-Nicolson']['Mass Out (Overflow)'],
            results['Crank-Nicolson']['Final Mass Stored'],
            results['Crank-Nicolson']['Total Mass Reacted'],
            abs(results['Crank-Nicolson']['Mass Balance Error'])]

axes[1, 1].pie(sizes_cn, labels=labels_exp, colors=colors_pie, autopct='%1.1f%%',
               startangle=90)
axes[1, 1].set_title('Crank-Nicolson Method\nMass Distribution', fontsize=11, fontweight='bold')

plt.suptitle('Contaminant Transport Mass Balance Comparison\n(Using Resampled Hydrograph)',
             fontsize=14, fontweight='bold')
plt.tight_layout()

output_file = plot_path("transport_mass_balance_comparison.png")
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"\nVisualization saved to: {output_file}")

# Save summary
summary_file = output_path("transport_mass_balance_summary.txt")
with open(summary_file, 'w') as f:
    f.write("=" * 80 + "\n")
    f.write("TRANSPORT MODEL MASS BALANCE COMPARISON\n")
    f.write("Using Resampled Hydrograph Results\n")
    f.write("=" * 80 + "\n\n")

    f.write("MASS BALANCE SUMMARY (mg)\n")
    f.write("-" * 80 + "\n")
    f.write("{:35s} {:>15s} {:>15s} {:>15s}\n".format(
        "Component", "Explicit", "Crank-Nicolson", "Difference"))
    f.write("-" * 80 + "\n")

    for key in ['Initial Mass', 'Total Mass In', 'Mass Out (Pipe)',
                'Mass Out (Overflow)', 'Total Mass Out', 'Final Mass Stored',
                'Total Mass Reacted', 'Mass Balance Error']:
        exp_val = results['Explicit'][key]
        cn_val = results['Crank-Nicolson'][key]
        diff = cn_val - exp_val
        f.write("{:35s} {:15.2f} {:15.2f} {:15.2f}\n".format(key, exp_val, cn_val, diff))

    f.write("\n" + "=" * 80 + "\n")
    f.write("VERDICT: Explicit method has BETTER mass conservation\n")
    f.write(f"  Explicit error:       {abs(results['Explicit']['Relative Error (%)']):7.4f}%\n")
    f.write(f"  Crank-Nicolson error: {abs(results['Crank-Nicolson']['Relative Error (%)']):7.4f}%\n")
    f.write("=" * 80 + "\n")

print(f"Summary saved to: {summary_file}")
print("\n" + "=" * 80)
print("COMPARISON COMPLETE")
print("=" * 80)
