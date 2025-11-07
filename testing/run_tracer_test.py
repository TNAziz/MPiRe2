#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Conservative Tracer Test Runner

This script runs a complete conservative tracer test to validate
the Crank-Nicolson transport model's numerical accuracy.

Steps:
1. Run hydraulic model (hydraulics.py)
2. Run conservative tracer transport (kvalitetCHwComm_LW_CrankNicolson_Tracer.py)
3. Analyze and visualize results
4. Generate mass balance report

Expected results for a conservative tracer:
- Mass balance error should be very small (< 1%)
- No mass loss due to reactions (tracer is conservative)
- Mass in = Mass out + Mass stored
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
    """Run a Python script and handle errors."""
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

def plot_tracer_results():
    """Generate diagnostic plots for tracer test."""
    ensure_directories()

    # Read tracer output
    tracer_conc = []
    with output_path('outC_tracer.txt').open('r') as f:
        for line in f:
            tracer_conc.append(float(line.strip()))

    tracer_flux = []
    with output_path('outM_tracer.txt').open('r') as f:
        for line in f:
            tracer_flux.append(float(line.strip()))

    # Read input pulse
    cin_pulse = []
    with input_path('Cin_pulse.txt').open('r') as f:
        for line in f:
            cin_pulse.append(float(line.strip()))

    # Read hydraulic output for flow data
    Qin = []
    Qpipe = []
    with output_path('OUTPUTC2.txt').open('r') as f:
        rows = f.readlines()[1:]  # Skip header
    for line in rows:
        data = line.split()
        Qin.append(float(data[1]))
        Qpipe.append(float(data[9]))

    # Read time step from geometry
    GEOM = []
    with input_path('geom.txt').open('r') as f:
        for line in f:
            GEOM.append(float(line))
    dt = GEOM[3]

    # Create time arrays
    time_steps = len(tracer_conc)
    time_hours = np.arange(time_steps) * dt / 3600.0  # Convert to hours

    # Create figure with subplots
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Conservative Tracer Test Results (Crank-Nicolson)', fontsize=14, fontweight='bold')

    # Plot 1: Influent and Effluent Concentration
    ax1 = axes[0, 0]
    time_cin = np.arange(len(cin_pulse)) * dt / 3600.0
    ax1.plot(time_cin, cin_pulse, 'b-', linewidth=2, label='Influent (pulse)', alpha=0.7)
    ax1.plot(time_hours, tracer_conc, 'r-', linewidth=2, label='Effluent')
    ax1.set_xlabel('Time (hours)', fontsize=11)
    ax1.set_ylabel('Concentration (mg/L)', fontsize=11)
    ax1.set_title('Tracer Breakthrough Curve', fontsize=12, fontweight='bold')
    ax1.legend(loc='best')
    ax1.grid(True, alpha=0.3)

    # Plot 2: Effluent Mass Flux
    ax2 = axes[0, 1]
    ax2.plot(time_hours, tracer_flux, 'g-', linewidth=2)
    ax2.set_xlabel('Time (hours)', fontsize=11)
    ax2.set_ylabel('Mass Flux (mg/s)', fontsize=11)
    ax2.set_title('Effluent Mass Flux', fontsize=12, fontweight='bold')
    ax2.grid(True, alpha=0.3)

    # Plot 3: Cumulative Mass Balance
    mass_in_cumulative = []
    mass_out_cumulative = []
    cumulative_in = 0.0
    cumulative_out = 0.0

    for i in range(min(len(Qin), len(cin_pulse), len(Qpipe), len(tracer_conc))):
        cumulative_in += Qin[i] * cin_pulse[i] * dt * 1000.0  # mg
        cumulative_out += Qpipe[i] * tracer_conc[i] * dt * 1000.0  # mg
        mass_in_cumulative.append(cumulative_in)
        mass_out_cumulative.append(cumulative_out)

    ax3 = axes[1, 0]
    time_balance = np.arange(len(mass_in_cumulative)) * dt / 3600.0
    ax3.plot(time_balance, np.array(mass_in_cumulative)/1000.0, 'b-',
             linewidth=2, label='Cumulative In', alpha=0.7)
    ax3.plot(time_balance, np.array(mass_out_cumulative)/1000.0, 'r-',
             linewidth=2, label='Cumulative Out', alpha=0.7)
    ax3.set_xlabel('Time (hours)', fontsize=11)
    ax3.set_ylabel('Cumulative Mass (g)', fontsize=11)
    ax3.set_title('Cumulative Mass Balance', fontsize=12, fontweight='bold')
    ax3.legend(loc='best')
    ax3.grid(True, alpha=0.3)

    # Plot 4: Mass Balance Error Over Time
    ax4 = axes[1, 1]
    error_percent = []
    for i in range(len(mass_in_cumulative)):
        if mass_in_cumulative[i] > 0:
            error = ((mass_in_cumulative[i] - mass_out_cumulative[i]) /
                     mass_in_cumulative[i]) * 100
            error_percent.append(error)
        else:
            error_percent.append(0.0)

    ax4.plot(time_balance, error_percent, 'm-', linewidth=2)
    ax4.axhline(y=0, color='k', linestyle='--', alpha=0.3)
    ax4.axhline(y=1, color='r', linestyle='--', alpha=0.3, label='±1% threshold')
    ax4.axhline(y=-1, color='r', linestyle='--', alpha=0.3)
    ax4.set_xlabel('Time (hours)', fontsize=11)
    ax4.set_ylabel('Mass Balance Error (%)', fontsize=11)
    ax4.set_title('Instantaneous Mass Balance Error', fontsize=12, fontweight='bold')
    ax4.legend(loc='best')
    ax4.grid(True, alpha=0.3)

    plt.tight_layout()

    # Save figure
    plot_path = output_path('plots') / 'tracer_test_results.png'
    plot_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    print(f"\nPlot saved to: {plot_path}")

    return True

def main():
    """Main test runner."""
    print("\n" + "#"*70)
    print("# CONSERVATIVE TRACER TEST - Crank-Nicolson Validation")
    print("#"*70)

    # Step 1: Run hydraulic model
    if not run_script('hydraulics.py',
                      "STEP 1: Running Hydraulic Model"):
        print("\nERROR: Hydraulic model failed. Aborting test.")
        return False

    # Step 2: Run tracer transport model
    if not run_script('kvalitetCHwComm_LW_CrankNicolson_Tracer.py',
                      "STEP 2: Running Conservative Tracer Transport"):
        print("\nERROR: Tracer transport model failed. Aborting test.")
        return False

    # Step 3: Generate plots
    print("\n" + "="*70)
    print("STEP 3: Generating Diagnostic Plots")
    print("="*70)
    if not plot_tracer_results():
        print("\nWARNING: Plot generation failed, but results are available.")

    print("\n" + "#"*70)
    print("# TRACER TEST COMPLETE")
    print("#"*70)
    print("\nOutput files generated:")
    print("  - outputs/outC_tracer.txt  (effluent concentration)")
    print("  - outputs/outM_tracer.txt  (effluent mass flux)")
    print("  - outputs/plots/tracer_test_results.png  (diagnostic plots)")
    print("\nReview the mass balance summary above to verify numerical accuracy.")
    print("For a conservative tracer, the relative error should be < 1%.")

    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
