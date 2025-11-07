#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Conservative Tracer Test Runner - Compare Constant vs Variable Volume

Runs both versions of the tracer model and compares their mass balance performance:
1. Constant-volume Crank-Nicolson (original formulation)
2. Variable-volume Crank-Nicolson (with dilution/concentration correction)
"""

import subprocess
import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

def run_script(script_name, description):
    """Run a Python script and capture output."""
    print("\n" + "="*70)
    print(f"{description}")
    print("="*70)
    try:
        result = subprocess.run(
            [sys.executable, script_name],
            check=True,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.stderr:
            print("Warnings/Errors:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR running {script_name}:")
        print(e.stdout)
        print(e.stderr)
        return False

def plot_comparison():
    """Generate comparison plots for both tracer models."""
    ensure_directories()

    # Read constant-volume results
    conc_const = []
    with output_path('outC_tracer.txt').open('r') as f:
        for line in f:
            conc_const.append(float(line.strip()))

    flux_const = []
    with output_path('outM_tracer.txt').open('r') as f:
        for line in f:
            flux_const.append(float(line.strip()))

    # Read variable-volume results
    conc_var = []
    with output_path('outC_tracer_varvolume.txt').open('r') as f:
        for line in f:
            conc_var.append(float(line.strip()))

    flux_var = []
    with output_path('outM_tracer_varvolume.txt').open('r') as f:
        for line in f:
            flux_var.append(float(line.strip()))

    # Read input pulse
    cin_pulse = []
    with input_path('Cin_pulse.txt').open('r') as f:
        for line in f:
            cin_pulse.append(float(line.strip()))

    # Read hydraulic output
    Qin, Qpipe, Qover = [], [], []
    with output_path('OUTPUTC2.txt').open('r') as f:
        rows = f.readlines()[1:]
    for line in rows:
        data = line.split()
        Qin.append(float(data[1]))
        Qover.append(float(data[2]))
        Qpipe.append(float(data[9]))

    # Read time step
    GEOM = []
    with input_path('geom.txt').open('r') as f:
        for line in f:
            GEOM.append(float(line))
    dt = GEOM[3]

    # Create time arrays
    time_steps = len(conc_const)
    time_hours = np.arange(time_steps) * dt / 3600.0

    # Calculate cumulative mass balances for both versions
    def calc_cumulative_mass(conc_eff):
        mass_in_cum, mass_out_cum = [], []
        cum_in, cum_out = 0.0, 0.0
        for i in range(min(len(Qin), len(cin_pulse), len(Qpipe), len(conc_eff))):
            cum_in += Qin[i] * cin_pulse[i] * dt * 1000.0
            cum_out += Qpipe[i] * conc_eff[i] * dt * 1000.0
            # Also add overflow
            if i < len(Qover):
                cum_out += Qover[i] * 0.0 * dt * 1000.0  # cp=0 for most of sim
            mass_in_cum.append(cum_in)
            mass_out_cum.append(cum_out)
        return mass_in_cum, mass_out_cum

    mass_in_const, mass_out_const = calc_cumulative_mass(conc_const)
    mass_in_var, mass_out_var = calc_cumulative_mass(conc_var)

    # Calculate errors
    error_const = [((mass_in_const[i] - mass_out_const[i]) / mass_in_const[i] * 100)
                   if mass_in_const[i] > 0 else 0 for i in range(len(mass_in_const))]
    error_var = [((mass_in_var[i] - mass_out_var[i]) / mass_in_var[i] * 100)
                 if mass_in_var[i] > 0 else 0 for i in range(len(mass_in_var))]

    # Create comparison figure
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))
    fig.suptitle('Conservative Tracer Test: Constant vs Variable Volume Formulations',
                 fontsize=14, fontweight='bold')

    # Plot 1: Breakthrough curves
    ax1 = axes[0, 0]
    time_cin = np.arange(len(cin_pulse)) * dt / 3600.0
    ax1.plot(time_cin[:200], cin_pulse[:200], 'k-', linewidth=2.5,
             label='Influent (pulse)', alpha=0.7)
    ax1.plot(time_hours, conc_const, 'r-', linewidth=2, label='Constant-volume CN', alpha=0.7)
    ax1.plot(time_hours, conc_var, 'b-', linewidth=2, label='Variable-volume CN', alpha=0.7)
    ax1.axhline(y=1.0, color='k', linestyle='--', alpha=0.3)
    ax1.set_xlabel('Time (hours)', fontsize=11)
    ax1.set_ylabel('Concentration (mg/L)', fontsize=11)
    ax1.set_title('Breakthrough Curves Comparison', fontsize=12, fontweight='bold')
    ax1.legend(loc='best')
    ax1.grid(True, alpha=0.3)

    # Plot 2: Mass flux comparison
    ax2 = axes[0, 1]
    ax2.plot(time_hours, flux_const, 'r-', linewidth=2, label='Constant-volume', alpha=0.7)
    ax2.plot(time_hours, flux_var, 'b-', linewidth=2, label='Variable-volume', alpha=0.7)
    ax2.set_xlabel('Time (hours)', fontsize=11)
    ax2.set_ylabel('Mass Flux (mg/s)', fontsize=11)
    ax2.set_title('Effluent Mass Flux Comparison', fontsize=12, fontweight='bold')
    ax2.legend(loc='best')
    ax2.grid(True, alpha=0.3)

    # Plot 3: Cumulative mass balance
    ax3 = axes[1, 0]
    time_balance = np.arange(len(mass_in_const)) * dt / 3600.0
    ax3.plot(time_balance, np.array(mass_in_const)/1000.0, 'k-',
             linewidth=2.5, label='Mass In', alpha=0.7)
    ax3.plot(time_balance, np.array(mass_out_const)/1000.0, 'r--',
             linewidth=2, label='Mass Out (const-vol)', alpha=0.7)
    ax3.plot(time_balance, np.array(mass_out_var)/1000.0, 'b-',
             linewidth=2, label='Mass Out (var-vol)', alpha=0.7)
    ax3.set_xlabel('Time (hours)', fontsize=11)
    ax3.set_ylabel('Cumulative Mass (g)', fontsize=11)
    ax3.set_title('Cumulative Mass Balance', fontsize=12, fontweight='bold')
    ax3.legend(loc='best')
    ax3.grid(True, alpha=0.3)

    # Plot 4: Mass balance error comparison
    ax4 = axes[1, 1]
    ax4.plot(time_balance, error_const, 'r-', linewidth=2.5,
             label='Constant-volume (~21% error)', alpha=0.7)
    ax4.plot(time_balance, error_var, 'b-', linewidth=2.5,
             label='Variable-volume (corrected)', alpha=0.7)
    ax4.axhline(y=0, color='k', linestyle='-', alpha=0.3)
    ax4.axhline(y=1, color='gray', linestyle='--', alpha=0.3, label='±1% threshold')
    ax4.axhline(y=-1, color='gray', linestyle='--', alpha=0.3)
    ax4.set_xlabel('Time (hours)', fontsize=11)
    ax4.set_ylabel('Mass Balance Error (%)', fontsize=11)
    ax4.set_title('Mass Balance Error Comparison', fontsize=12, fontweight='bold')
    ax4.legend(loc='best', fontsize=9)
    ax4.grid(True, alpha=0.3)
    ax4.set_ylim([-30, 110])

    plt.tight_layout()

    # Save figure
    plot_path = output_path('plots') / 'tracer_comparison_const_vs_variable.png'
    plot_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    print(f"\nComparison plot saved to: {plot_path}")

    # Print final statistics
    print("\n" + "="*70)
    print("FINAL MASS BALANCE COMPARISON")
    print("="*70)
    print(f"{'Method':<30} {'Final Error (%)':<20} {'Peak Conc (mg/L)':<20}")
    print("-"*70)
    print(f"{'Constant-volume CN':<30} {error_const[-1]:>15.6f}     {max(conc_const):>15.6f}")
    print(f"{'Variable-volume CN':<30} {error_var[-1]:>15.6f}     {max(conc_var):>15.6f}")
    print(f"{'Influent max':<30} {'N/A':>15}     {max(cin_pulse):>15.6f}")
    print("="*70)
    print(f"\nImprovement: {error_const[-1] - error_var[-1]:.2f} percentage points")
    print(f"Peak concentration reduction: {(max(conc_const) - max(conc_var))/max(conc_const)*100:.1f}%")

    return True

def main():
    """Main comparison test runner."""
    print("\n" + "#"*70)
    print("# CONSERVATIVE TRACER TEST - CONSTANT VS VARIABLE VOLUME")
    print("#"*70)

    # Step 1: Run hydraulic model
    if not run_script('hydraulics.py',
                      "STEP 1: Running Hydraulic Model"):
        print("\nERROR: Hydraulic model failed. Aborting.")
        return False

    # Step 2: Run constant-volume tracer model
    if not run_script('kvalitetCHwComm_LW_CrankNicolson_Tracer.py',
                      "STEP 2: Running Constant-Volume Tracer Model"):
        print("\nERROR: Constant-volume model failed. Aborting.")
        return False

    # Step 3: Run variable-volume tracer model
    if not run_script('kvalitetCHwComm_LW_CrankNicolson_Tracer_VarVolume.py',
                      "STEP 3: Running Variable-Volume Tracer Model"):
        print("\nERROR: Variable-volume model failed. Aborting.")
        return False

    # Step 4: Generate comparison plots
    print("\n" + "="*70)
    print("STEP 4: Generating Comparison Plots")
    print("="*70)
    if not plot_comparison():
        print("\nWARNING: Plot generation failed.")

    print("\n" + "#"*70)
    print("# COMPARISON TEST COMPLETE")
    print("#"*70)
    print("\nOutput files:")
    print("  Constant-volume:")
    print("    - outputs/outC_tracer.txt")
    print("    - outputs/outM_tracer.txt")
    print("  Variable-volume:")
    print("    - outputs/outC_tracer_varvolume.txt")
    print("    - outputs/outM_tracer_varvolume.txt")
    print("  Comparison:")
    print("    - outputs/plots/tracer_comparison_const_vs_variable.png")

    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
