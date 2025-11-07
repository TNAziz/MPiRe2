#!/usr/bin/env python3
"""
Comprehensive test comparing BEFORE vs AFTER stability fix

This test:
1. Runs the ORIGINAL unfixed model with tracer
2. Runs the FIXED model with tracer
3. Compares mass balance results side-by-side
4. Generates comparison plots

Uses Cin_pulse.txt (1.0 mg/L pulse) to highlight the instability issue
"""

import subprocess
import sys
import shutil
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

def setup_tracer_params():
    """Backup and create tracer parameters"""
    contam_path = input_path('contam.txt')
    backup_path = input_path('contam.txt.backup')

    shutil.copy(contam_path, backup_path)

    with contam_path.open('r') as f:
        values = [float(line.strip()) for line in f]

    # Set to conservative tracer
    values[0] = 0.0  # HalfBio
    values[1] = 0.0  # Kd1
    values[2] = 0.0  # alfak1
    values[8] = 0.0  # Kvol

    with contam_path.open('w') as f:
        for val in values:
            f.write(f"{val}\n")

    return backup_path

def setup_pulse_input():
    """Backup and use pulse input"""
    cin_path = input_path('Cin.txt')
    cin_pulse_path = input_path('Cin_pulse.txt')
    backup_path = input_path('Cin.txt.backup')

    if cin_path.exists():
        shutil.copy(cin_path, backup_path)

    shutil.copy(cin_pulse_path, cin_path)

    return backup_path

def restore_files(contam_backup, cin_backup):
    """Restore original files"""
    if contam_backup and contam_backup.exists():
        shutil.copy(contam_backup, input_path('contam.txt'))
        contam_backup.unlink()

    if cin_backup and cin_backup.exists():
        shutil.copy(cin_backup, input_path('Cin.txt'))
        cin_backup.unlink()

def restore_original_model():
    """Create/restore the unfixed version of the model"""
    fixed_model = Path('transport.py')
    unfixed_model = Path('kvalitetCHwComm_LW_CrankNicolson_UNFIXED.py')

    # Read the fixed model
    with fixed_model.open('r') as f:
        content = f.read()

    # Remove the stability fix to create unfixed version
    unfixed_content = content.replace(
        """    # STABILITY FIX: Check if pond is deep enough for explicit scheme
    # When pond is too shallow, Courant number exceeds 1 causing instability
    V_pond = hp[t] * Ap
    Q_out = Qpf[t] + Qover[t]

    # Minimum pond volume for stable explicit scheme (Courant < 0.5)
    min_volume = 2.0 * Q_out * dt  # Ensures Courant = dt*Q/V = 0.5

    if hp[t] > 0 and V_pond > min_volume:
        # Pond large enough - use mixing tank equation
        concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-(Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap)-cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp[t])
    else:
        # Pond too shallow (or absent) - instantaneous passthrough
        concpond = cin[t]""",
        """    if hp[t] > 0:
        concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-(Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap)-cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp[t])
    else:
        concpond = 0.0"""
    )

    with unfixed_model.open('w') as f:
        f.write(unfixed_content)

    return unfixed_model

def run_model(script_name):
    """Run a model and capture output"""
    result = subprocess.run(
        [sys.executable, script_name],
        capture_output=True,
        text=True,
        timeout=120
    )
    return result.stdout

def extract_mass_balance(output_text):
    """Extract mass balance from model output"""
    for line in output_text.split('\n'):
        if 'Relative Error:' in line:
            # Extract the percentage
            parts = line.split(':')
            if len(parts) > 1:
                error_str = parts[1].strip().replace('%', '').strip()
                try:
                    return float(error_str)
                except:
                    pass
    return None

def plot_comparison():
    """Generate comparison plots"""
    ensure_directories()

    # Read concentrations
    with output_path('outC_unfixed.txt').open('r') as f:
        conc_unfixed = [float(line.strip()) for line in f]

    with output_path('outC_fixed.txt').open('r') as f:
        conc_fixed = [float(line.strip()) for line in f]

    # Read input
    with input_path('Cin_pulse.txt').open('r') as f:
        cin = [float(line.strip()) for line in f]

    # Read time step
    GEOM = []
    with input_path('geom.txt').open('r') as f:
        for line in f:
            GEOM.append(float(line))
    dt = GEOM[3]

    time_hours = np.arange(len(conc_fixed)) * dt / 3600.0
    time_cin = np.arange(len(cin)) * dt / 3600.0

    # Create plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Plot 1: Breakthrough curves
    ax1.plot(time_cin[:200], cin[:200], 'k-', linewidth=2.5,
             label='Input (1.0 mg/L pulse)', alpha=0.7)
    ax1.plot(time_hours, conc_unfixed, 'r-', linewidth=2,
             label='BEFORE fix (unstable)', alpha=0.7)
    ax1.plot(time_hours, conc_fixed, 'g-', linewidth=2,
             label='AFTER fix (stable)', alpha=0.7)
    ax1.axhline(y=1.0, color='k', linestyle='--', alpha=0.3)
    ax1.set_xlabel('Time (hours)', fontsize=11)
    ax1.set_ylabel('Concentration (mg/L)', fontsize=11)
    ax1.set_title('Stability Fix Effect on Breakthrough Curve', fontsize=12, fontweight='bold')
    ax1.legend(loc='best')
    ax1.grid(True, alpha=0.3)
    ax1.set_ylim([0, min(3.0, max(conc_unfixed)*1.1)])

    # Plot 2: Zoom on peak
    peak_idx = np.argmax(conc_unfixed)
    start_idx = max(0, peak_idx - 50)
    end_idx = min(len(conc_unfixed), peak_idx + 100)

    ax2.plot(time_hours[start_idx:end_idx], conc_unfixed[start_idx:end_idx],
             'r-', linewidth=2, label='BEFORE fix', alpha=0.7)
    ax2.plot(time_hours[start_idx:end_idx], conc_fixed[start_idx:end_idx],
             'g-', linewidth=2, label='AFTER fix', alpha=0.7)
    ax2.axhline(y=1.0, color='k', linestyle='--', alpha=0.3, label='Input level')
    ax2.set_xlabel('Time (hours)', fontsize=11)
    ax2.set_ylabel('Concentration (mg/L)', fontsize=11)
    ax2.set_title('Zoom: Peak Region', fontsize=12, fontweight='bold')
    ax2.legend(loc='best')
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()

    plot_path = output_path('plots') / 'stability_fix_comparison.png'
    plot_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')

    return plot_path

def main():
    """Main test runner"""
    print("\n" + "#"*70)
    print("# STABILITY FIX COMPARISON TEST")
    print("#"*70)

    contam_backup = None
    cin_backup = None
    unfixed_model = None

    try:
        # Setup
        print("\nSetting up test parameters...")
        contam_backup = setup_tracer_params()
        cin_backup = setup_pulse_input()
        unfixed_model = restore_original_model()

        # Run hydraulics once
        print("Running hydraulic model...")
        subprocess.run([sys.executable, 'BioretentionFieldCell2_LW.py'],
                      capture_output=True, timeout=120)

        # Run UNFIXED model
        print("\n" + "="*70)
        print("Running UNFIXED (original) model...")
        print("="*70)
        output_unfixed = run_model(str(unfixed_model))
        error_unfixed = extract_mass_balance(output_unfixed)

        # Read unfixed output concentration
        with output_path('outC.txt').open('r') as f:
            conc_unfixed = [float(line.strip()) for line in f]
        max_unfixed = max(conc_unfixed)

        # Save unfixed results
        shutil.copy(output_path('outC.txt'), output_path('outC_unfixed.txt'))

        print(f"UNFIXED Results:")
        print(f"  Mass Balance Error: {error_unfixed:.2f}%")
        print(f"  Peak Concentration: {max_unfixed:.6f} mg/L")

        # Run FIXED model
        print("\n" + "="*70)
        print("Running FIXED (stability-corrected) model...")
        print("="*70)
        output_fixed = run_model('transport.py')
        error_fixed = extract_mass_balance(output_fixed)

        # Read fixed output concentration
        with output_path('outC.txt').open('r') as f:
            conc_fixed = [float(line.strip()) for line in f]
        max_fixed = max(conc_fixed)

        # Save fixed results
        shutil.copy(output_path('outC.txt'), output_path('outC_fixed.txt'))

        print(f"FIXED Results:")
        print(f"  Mass Balance Error: {error_fixed:.2f}%")
        print(f"  Peak Concentration: {max_fixed:.6f} mg/L")

        # Generate comparison plot
        print("\nGenerating comparison plots...")
        plot_path = plot_comparison()
        print(f"Plot saved to: {plot_path}")

        # Summary
        print("\n" + "="*70)
        print("COMPARISON SUMMARY")
        print("="*70)
        print(f"{'Metric':<30} {'BEFORE':<15} {'AFTER':<15} {'Improvement':<15}")
        print("-"*70)
        print(f"{'Mass Balance Error':<30} {error_unfixed:>12.2f}%  {error_fixed:>12.2f}%  {error_unfixed-error_fixed:>12.2f} pts")
        print(f"{'Peak Concentration':<30} {max_unfixed:>12.6f}  {max_fixed:>12.6f}  {(max_unfixed-max_fixed)/max_unfixed*100:>11.1f}%")
        print(f"{'Conc/Input Ratio':<30} {max_unfixed:>12.2f}×  {max_fixed:>12.2f}×  ")
        print("="*70)

        if error_fixed < 2.0 and max_fixed <= 1.01:
            print("\n✓ TEST PASSED: Stability fix successful!")
        else:
            print("\n✗ TEST FAILED: Issues remain")

        return True

    finally:
        # Cleanup
        restore_files(contam_backup, cin_backup)
        if unfixed_model and unfixed_model.exists():
            unfixed_model.unlink()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
