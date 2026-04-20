#!/usr/bin/env python3
"""
Simplified timestep comparison: dt=100s vs dt=20s for 1-year simulation

Runs the 2018 data with both timesteps across test conditions and compares:
- Hydraulic performance (hydrographs)
- Mass balance
- Computational efficiency
- Numerical stability
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import subprocess
import shutil
import time
import numpy as np
import matplotlib.pyplot as plt
from project_paths import input_path, output_path, plot_path, tmp_path, ensure_directories

# Test configurations
TEST_CASES = [
    {
        'name': 'Hydraulic_Only',
        'description': 'Pure water balance (no contaminant)',
        'HalfBio': 0.0,
        'Kd1': 0.0,
        'Kd2': 0.0,
        'alfak1': 0.0,
        'Kvol': 0.0,
        'run_transport': False,
    },
    {
        'name': 'Conservative_Tracer',
        'description': 'No sorption (Kd=0)',
        'HalfBio': 0.0,
        'Kd1': 0.0,
        'Kd2': 0.0,
        'alfak1': 0.0,
        'Kvol': 0.0,
        'run_transport': True,
    },
    {
        'name': 'Light_Sorption',
        'description': 'Light sorption (Kd=0.5)',
        'HalfBio': 0.0,
        'Kd1': 0.5,
        'Kd2': 0.5,
        'alfak1': 0.001,
        'Kvol': 0.0,
        'run_transport': True,
    },
    {
        'name': 'Moderate_Sorption',
        'description': 'Moderate sorption (Kd=50)',
        'HalfBio': 0.0,
        'Kd1': 50.0,
        'Kd2': 50.0,
        'alfak1': 0.001,
        'Kvol': 0.0,
        'run_transport': True,
    },
    {
        'name': 'Copper_Reference',
        'description': 'Copper (Kd=200)',
        'HalfBio': 0.0,
        'Kd1': 200.0,
        'Kd2': 200.0,
        'alfak1': 0.001,
        'Kvol': 0.0,
        'run_transport': True,
    },
    {
        'name': 'High_Sorption',
        'description': 'High sorption (Kd=800)',
        'HalfBio': 0.0,
        'Kd1': 800.0,
        'Kd2': 800.0,
        'alfak1': 0.0001,
        'Kvol': 0.0,
        'run_transport': True,
    },
]

# Python executable
PYTHON_EXE = (
    shutil.which("python3")
    or shutil.which("python")
    or r'C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe'
)


def read_time_series(file_path):
    """Read time series data from file"""
    data = []
    with open(file_path, 'r') as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                try:
                    data.append(float(stripped))
                except ValueError:
                    continue
    return np.array(data)


def prepare_contam_file(test_case):
    """Update contam.txt for specific test case"""
    contam_file = input_path('contam.txt')

    contam_data = [
        test_case['HalfBio'],      # [0] halfbio (d)
        test_case['Kd1'],          # [1] Kd (L/kg)
        test_case['alfak1'],       # [2] alfak (1/s)
        0.0,                       # [3] cBack (mg/L)
        0.0,                       # [4] skBack (mg/kg)
        0.0,                       # [5] H'_c (unused)
        0.0,                       # [6] kL/kG (unused)
        0.0,                       # [7] K_Lgsur (unused)
        test_case['Kvol'],         # [8] Kvol (1/d)
    ]

    with open(contam_file, 'w') as f:
        for value in contam_data:
            f.write(f"{value}\n")


def setup_input_files(dt):
    """Setup input files for the given timestep"""
    if dt == 20:
        # Use 20s resolution files
        shutil.copy2(input_path('hydrograph_resampled_20s.txt'), input_path('hydrograph_resampled.txt'))
        shutil.copy2(input_path('Cin_20s.txt'), input_path('Cin.txt'))
        shutil.copy2(input_path('PET_20s.txt'), input_path('PET.txt'))
    elif dt == 100:
        # Use 100s resolution files
        shutil.copy2(input_path('hydrograph_resampled_100s_backup.txt'), input_path('hydrograph_resampled.txt'))
        shutil.copy2(input_path('Cin_100s_backup.txt'), input_path('Cin.txt'))
        shutil.copy2(input_path('PET_100s_backup.txt'), input_path('PET.txt'))
    else:
        raise ValueError(f"Unsupported dt={dt}s")


def read_outputc2():
    """Read OUTPUTC2.txt and extract key variables"""
    data = {'time': [], 'Qin': [], 'Qout': [], 'hp': [], 'hf': [], 'hsz': []}

    with open(output_path('OUTPUTC2.txt'), 'r') as f:
        next(f)  # Skip header
        for line in f:
            parts = line.split()
            if len(parts) >= 13:
                data['time'].append(float(parts[0]))
                data['Qin'].append(float(parts[1]))
                data['Qout'].append(float(parts[2]) + float(parts[9]))  # Qover + Qpipe
                data['hp'].append(float(parts[10]))
                data['hf'].append(float(parts[11]))
                data['hsz'].append(float(parts[12]))

    return {k: np.array(v) for k, v in data.items()}


def calculate_mass_balance(test_case, dt):
    """Calculate mass balance for transport"""
    if not test_case['run_transport']:
        return None

    # Read geometry
    with open(input_path('geom.txt'), 'r') as f:
        geom_lines = f.readlines()

    Abott = float(geom_lines[0])

    # Read design
    with open(input_path('design.txt'), 'r') as f:
        design_lines = f.readlines()
    Ap = float(design_lines[0])

    # Read koef
    with open(input_path('koef.txt'), 'r') as f:
        koef_lines = f.readlines()
    nf = float(koef_lines[4])
    nsz = float(koef_lines[5])

    # Read hydraulic output
    hyd_data = read_outputc2()

    # Read concentration inputs
    cin_data = read_time_series(input_path('Cin.txt'))

    # Read concentration output
    cout_data = read_time_series(output_path('outC.txt'))

    # Calculate mass balance
    mass_in = np.sum(hyd_data['Qin'][:len(cin_data)] * cin_data[:len(hyd_data['Qin'])] * dt * 1000.0)
    mass_out = np.sum(hyd_data['Qout'][:len(cout_data)] * cout_data[:len(hyd_data['Qout'])] * dt * 1000.0)

    # Storage (simplified)
    mass_stored = cout_data[-1] * (hyd_data['hsz'][-1] * nsz * Abott) * 1000.0

    mass_removed = mass_in - mass_out - mass_stored
    removal_eff = (mass_removed / mass_in * 100.0) if mass_in > 0 else 0.0

    return {
        'mass_in_kg': mass_in / 1000.0,
        'mass_out_kg': mass_out / 1000.0,
        'mass_stored_kg': mass_stored / 1000.0,
        'removal_efficiency': removal_eff,
    }


def run_simulation(dt, test_case):
    """Run simulation for given timestep and test case"""
    print(f"\n{'='*80}")
    print(f"Running: {test_case['name']} with dt={dt}s")
    print(f"Description: {test_case['description']}")
    print(f"{'='*80}")

    # Setup input files for this timestep
    setup_input_files(dt)

    # Update geom.txt
    with open(input_path('geom.txt'), 'r') as f:
        geom_lines = f.readlines()

    # Ensure we have at least 4 lines
    if len(geom_lines) < 4:
        print(f"  ERROR: geom.txt has only {len(geom_lines)} lines, expected 4+")
        print(f"  Please restore geom.txt from backup: cp data/inputs/geom_20s_backup.txt data/inputs/geom.txt")
        return None

    geom_lines[3] = f"{dt}\n"

    with open(input_path('geom.txt'), 'w') as f:
        f.writelines(geom_lines)

    # Update contam.txt
    prepare_contam_file(test_case)

    # Run hydraulic model
    print("  [1/2] Running hydraulic model...")
    start_time = time.time()

    result = subprocess.run(
        [PYTHON_EXE, 'core/hydraulics.py'],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"  ERROR: Hydraulic model failed")
        print(f"  {result.stderr}")
        return None

    hydraulic_time = time.time() - start_time
    print(f"  Hydraulic model completed in {hydraulic_time:.2f}s")

    # Run transport model if needed
    transport_time = 0
    if test_case['run_transport']:
        print("  [2/2] Running transport model...")
        start_time = time.time()

        result = subprocess.run(
            [PYTHON_EXE, 'core/transport.py'],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print(f"  ERROR: Transport model failed")
            print(f"  {result.stderr}")
            return None

        transport_time = time.time() - start_time
        print(f"  Transport model completed in {transport_time:.2f}s")

    total_time = hydraulic_time + transport_time
    print(f"  Total runtime: {total_time:.2f}s")

    # Backup results
    backup_suffix = f"_{test_case['name']}_dt{dt}s"

    shutil.copy2(output_path('OUTPUTC2.txt'), output_path(f'OUTPUTC2{backup_suffix}.txt'))

    if test_case['run_transport']:
        shutil.copy2(output_path('outC.txt'), output_path(f'outC{backup_suffix}.txt'))

    # Calculate mass balance
    mass_balance = calculate_mass_balance(test_case, dt)

    # Read hydraulic data
    hyd_data = read_outputc2()

    return {
        'runtime': total_time,
        'hydraulic_time': hydraulic_time,
        'transport_time': transport_time,
        'mass_balance': mass_balance,
        'hydraulic_data': hyd_data,
        'test_case': test_case,
    }


def compare_results(results_20s, results_100s):
    """Compare results between two timesteps"""
    print(f"\n{'='*80}")
    print("COMPARISON: dt=20s vs dt=100s")
    print(f"{'='*80}")

    # Runtime comparison
    print(f"\nRuntime Comparison:")
    print(f"  dt=20s:  {results_20s['runtime']:.2f}s")
    print(f"  dt=100s: {results_100s['runtime']:.2f}s")
    print(f"  Speedup: {results_20s['runtime'] / results_100s['runtime']:.2f}x")

    # Mass balance comparison (if transport was run)
    if results_20s['mass_balance'] is not None and results_100s['mass_balance'] is not None:
        mb_20s = results_20s['mass_balance']
        mb_100s = results_100s['mass_balance']

        print(f"\nMass Balance Comparison:")
        print(f"  Removal Efficiency:")
        print(f"    dt=20s:  {mb_20s['removal_efficiency']:.2f}%")
        print(f"    dt=100s: {mb_100s['removal_efficiency']:.2f}%")
        print(f"    Difference: {abs(mb_20s['removal_efficiency'] - mb_100s['removal_efficiency']):.2f}%")

        print(f"  Mass Out:")
        print(f"    dt=20s:  {mb_20s['mass_out_kg']:.4f} kg")
        print(f"    dt=100s: {mb_100s['mass_out_kg']:.4f} kg")
        relative_diff = abs(mb_20s['mass_out_kg'] - mb_100s['mass_out_kg']) / mb_20s['mass_out_kg'] * 100 if mb_20s['mass_out_kg'] > 0 else 0
        print(f"    Relative difference: {relative_diff:.2f}%")

    # Hydraulic comparison
    hyd_20s = results_20s['hydraulic_data']
    hyd_100s = results_100s['hydraulic_data']

    print(f"\nHydraulic Comparison:")
    print(f"  Peak pond depth:")
    print(f"    dt=20s:  {np.max(hyd_20s['hp']):.4f} m")
    print(f"    dt=100s: {np.max(hyd_100s['hp']):.4f} m")

    print(f"  Total outflow:")
    total_out_20s = np.sum(hyd_20s['Qout']) * 20
    total_out_100s = np.sum(hyd_100s['Qout']) * 100
    print(f"    dt=20s:  {total_out_20s:.2f} m^3")
    print(f"    dt=100s: {total_out_100s:.2f} m^3")
    print(f"    Difference: {abs(total_out_20s - total_out_100s) / total_out_20s * 100:.2f}%")


def plot_comparison(all_results):
    """Generate comprehensive comparison plots"""
    print("\nGenerating comparison plots...")

    fig = plt.figure(figsize=(20, 14))
    gs = fig.add_gridspec(4, 3, hspace=0.35, wspace=0.3)

    test_names = [r['test_case']['name'] for r in all_results if r is not None]

    # Plot 1: Runtime comparison
    ax1 = fig.add_subplot(gs[0, 0])
    runtime_20s = [r['results_20s']['runtime'] for r in all_results if r is not None]
    runtime_100s = [r['results_100s']['runtime'] for r in all_results if r is not None]

    x = np.arange(len(test_names))
    width = 0.35

    ax1.bar(x - width/2, runtime_20s, width, label='dt=20s', alpha=0.8, color='steelblue')
    ax1.bar(x + width/2, runtime_100s, width, label='dt=100s', alpha=0.8, color='coral')
    ax1.set_ylabel('Runtime (s)', fontsize=11)
    ax1.set_title('Computational Efficiency', fontsize=12, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(test_names, rotation=45, ha='right', fontsize=9)
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')

    # Plot 2: Speedup factor
    ax2 = fig.add_subplot(gs[0, 1])
    speedup = [rt20 / rt100 for rt20, rt100 in zip(runtime_20s, runtime_100s)]
    ax2.bar(x, speedup, color='green', alpha=0.7)
    ax2.axhline(y=5, color='red', linestyle='--', linewidth=2, label='Expected (5x)')
    ax2.set_ylabel('Speedup Factor', fontsize=11)
    ax2.set_title('Speedup: dt=20s / dt=100s', fontsize=12, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(test_names, rotation=45, ha='right', fontsize=9)
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')

    # Plot 3: Removal efficiency comparison (transport cases only)
    ax3 = fig.add_subplot(gs[0, 2])
    transport_results = [r for r in all_results if r is not None and r['results_20s']['mass_balance'] is not None]
    transport_names = [r['test_case']['name'] for r in transport_results]

    if transport_results:
        removal_20s = [r['results_20s']['mass_balance']['removal_efficiency'] for r in transport_results]
        removal_100s = [r['results_100s']['mass_balance']['removal_efficiency'] for r in transport_results]

        x_transport = np.arange(len(transport_names))
        ax3.bar(x_transport - width/2, removal_20s, width, label='dt=20s', alpha=0.8, color='steelblue')
        ax3.bar(x_transport + width/2, removal_100s, width, label='dt=100s', alpha=0.8, color='coral')
        ax3.set_ylabel('Removal Efficiency (%)', fontsize=11)
        ax3.set_title('Contaminant Removal Efficiency', fontsize=12, fontweight='bold')
        ax3.set_xticks(x_transport)
        ax3.set_xticklabels(transport_names, rotation=45, ha='right', fontsize=9)
        ax3.legend()
        ax3.grid(True, alpha=0.3, axis='y')

    # Plot 4-6: Example hydrograph comparisons (first 3 test cases)
    for idx in range(min(3, len(all_results))):
        if all_results[idx] is not None:
            ax = fig.add_subplot(gs[1, idx])
            hyd_20s = all_results[idx]['results_20s']['hydraulic_data']
            hyd_100s = all_results[idx]['results_100s']['hydraulic_data']

            # Downsample for plotting (plot every 100th point)
            skip_20s = max(1, len(hyd_20s['time']) // 5000)
            skip_100s = max(1, len(hyd_100s['time']) // 5000)

            time_20s = hyd_20s['time'][::skip_20s] / 3600
            time_100s = hyd_100s['time'][::skip_100s] / 3600

            ax.plot(time_20s, hyd_20s['Qout'][::skip_20s], label='dt=20s',
                   linewidth=1.5, alpha=0.8, color='steelblue')
            ax.plot(time_100s, hyd_100s['Qout'][::skip_100s], label='dt=100s',
                   linewidth=1.5, alpha=0.8, linestyle='--', color='coral')

            ax.set_xlabel('Time (hours)', fontsize=10)
            ax.set_ylabel('Outflow (m3/s)', fontsize=10)
            ax.set_title(f'{all_results[idx]["test_case"]["name"]}', fontsize=11, fontweight='bold')
            ax.legend(fontsize=9)
            ax.grid(True, alpha=0.3)

    # Plot 7: Mass balance difference
    ax7 = fig.add_subplot(gs[2, 0])
    if transport_results:
        mass_diff = []
        for r in transport_results:
            mb_20s = r['results_20s']['mass_balance']['mass_out_kg']
            mb_100s = r['results_100s']['mass_balance']['mass_out_kg']
            rel_diff = abs(mb_20s - mb_100s) / mb_20s * 100 if mb_20s > 0 else 0
            mass_diff.append(rel_diff)

        ax7.bar(x_transport, mass_diff, color='orange', alpha=0.7)
        ax7.set_ylabel('Relative Difference (%)', fontsize=11)
        ax7.set_title('Mass Balance Difference |dt=20s - dt=100s|', fontsize=12, fontweight='bold')
        ax7.set_xticks(x_transport)
        ax7.set_xticklabels(transport_names, rotation=45, ha='right', fontsize=9)
        ax7.grid(True, alpha=0.3, axis='y')

    # Plot 8: Peak pond depth comparison
    ax8 = fig.add_subplot(gs[2, 1])
    peak_hp_20s = [np.max(r['results_20s']['hydraulic_data']['hp']) for r in all_results if r is not None]
    peak_hp_100s = [np.max(r['results_100s']['hydraulic_data']['hp']) for r in all_results if r is not None]

    ax8.bar(x - width/2, peak_hp_20s, width, label='dt=20s', alpha=0.8, color='steelblue')
    ax8.bar(x + width/2, peak_hp_100s, width, label='dt=100s', alpha=0.8, color='coral')
    ax8.set_ylabel('Peak Depth (m)', fontsize=11)
    ax8.set_title('Peak Pond Depth', fontsize=12, fontweight='bold')
    ax8.set_xticks(x)
    ax8.set_xticklabels(test_names, rotation=45, ha='right', fontsize=9)
    ax8.legend()
    ax8.grid(True, alpha=0.3, axis='y')

    # Plot 9: Summary statistics
    ax9 = fig.add_subplot(gs[2, 2])
    ax9.axis('off')

    avg_speedup = np.mean(speedup)
    total_runtime_20s = sum(runtime_20s)
    total_runtime_100s = sum(runtime_100s)

    summary_text = f"""
SUMMARY STATISTICS

Total Runtime:
  dt=20s:  {total_runtime_20s:.1f}s ({total_runtime_20s/60:.1f} min)
  dt=100s: {total_runtime_100s:.1f}s ({total_runtime_100s/60:.1f} min)

Average Speedup: {avg_speedup:.2f}x

Time Saved: {total_runtime_20s - total_runtime_100s:.1f}s
            ({(total_runtime_20s - total_runtime_100s)/60:.1f} min)

Number of Tests: {len(test_names)}
Tests with Transport: {len(transport_results)}

Efficiency Gain: {(1 - total_runtime_100s/total_runtime_20s)*100:.1f}%
"""

    ax9.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
             verticalalignment='center')

    # Plot 10-12: More hydrograph details (zoom on first storm)
    for idx in range(min(3, len(all_results))):
        if all_results[idx] is not None:
            ax = fig.add_subplot(gs[3, idx])
            hyd_20s = all_results[idx]['results_20s']['hydraulic_data']
            hyd_100s = all_results[idx]['results_100s']['hydraulic_data']

            # Plot first 72 hours only
            max_time = 72 * 3600  # 72 hours in seconds
            mask_20s = hyd_20s['time'] <= max_time
            mask_100s = hyd_100s['time'] <= max_time

            time_20s = hyd_20s['time'][mask_20s] / 3600
            time_100s = hyd_100s['time'][mask_100s] / 3600

            ax.plot(time_20s, hyd_20s['hp'][mask_20s], label='dt=20s',
                   linewidth=1.5, alpha=0.8, color='steelblue')
            ax.plot(time_100s, hyd_100s['hp'][mask_100s], label='dt=100s',
                   linewidth=1.5, alpha=0.8, linestyle='--', color='coral')

            ax.set_xlabel('Time (hours)', fontsize=10)
            ax.set_ylabel('Pond Depth (m)', fontsize=10)
            ax.set_title(f'{all_results[idx]["test_case"]["name"]} - First 72h', fontsize=11, fontweight='bold')
            ax.legend(fontsize=9)
            ax.grid(True, alpha=0.3)

    plt.savefig(plot_path('timestep_comparison_comprehensive.png'), dpi=150, bbox_inches='tight')
    print(f"  Saved: {plot_path('timestep_comparison_comprehensive.png')}")


def main():
    """Main execution function"""
    print("="*80)
    print("COMPREHENSIVE TIMESTEP COMPARISON: dt=100s vs dt=20s")
    print("1-Year Simulation with 2018 Data")
    print("="*80)

    ensure_directories()

    all_results = []

    for test_case in TEST_CASES:
        print(f"\n{'#'*80}")
        print(f"# Test Case: {test_case['name']}")
        print(f"# {test_case['description']}")
        print(f"{'#'*80}")

        # Run with dt=20s
        results_20s = run_simulation(20, test_case)

        if results_20s is None:
            print(f"  SKIPPING {test_case['name']} due to errors")
            continue

        # Run with dt=100s
        results_100s = run_simulation(100, test_case)

        if results_100s is None:
            print(f"  SKIPPING {test_case['name']} due to errors")
            continue

        # Compare
        compare_results(results_20s, results_100s)

        all_results.append({
            'test_case': test_case,
            'results_20s': results_20s,
            'results_100s': results_100s,
        })

    # Generate comprehensive plots
    if all_results:
        plot_comparison(all_results)

    # Final summary
    print("\n" + "="*80)
    print("COMPREHENSIVE COMPARISON COMPLETE")
    print("="*80)
    print(f"\nTotal tests completed: {len(all_results)}/{len(TEST_CASES)}")
    print(f"\nResults saved in: {output_path('')}")
    print(f"Plots saved in: {plot_path('')}")

    # Write summary to file
    summary_file = output_path('timestep_comparison_summary.txt')
    with open(summary_file, 'w') as f:
        f.write("="*80 + "\n")
        f.write("TIMESTEP COMPARISON SUMMARY: dt=100s vs dt=20s\n")
        f.write("1-Year Simulation with 2018 Data\n")
        f.write("="*80 + "\n\n")

        for result in all_results:
            f.write(f"\nTest: {result['test_case']['name']}\n")
            f.write(f"Description: {result['test_case']['description']}\n")
            f.write("-"*80 + "\n")

            r20 = result['results_20s']
            r100 = result['results_100s']

            f.write(f"Runtime:\n")
            f.write(f"  dt=20s:  {r20['runtime']:.2f}s\n")
            f.write(f"  dt=100s: {r100['runtime']:.2f}s\n")
            f.write(f"  Speedup: {r20['runtime'] / r100['runtime']:.2f}x\n")

            if r20['mass_balance'] is not None:
                mb20 = r20['mass_balance']
                mb100 = r100['mass_balance']
                f.write(f"\nMass Balance:\n")
                f.write(f"  Removal Efficiency (dt=20s):  {mb20['removal_efficiency']:.2f}%\n")
                f.write(f"  Removal Efficiency (dt=100s): {mb100['removal_efficiency']:.2f}%\n")
                f.write(f"  Difference: {abs(mb20['removal_efficiency'] - mb100['removal_efficiency']):.2f}%\n")

                f.write(f"\n  Mass Out (dt=20s):  {mb20['mass_out_kg']:.4f} kg\n")
                f.write(f"  Mass Out (dt=100s): {mb100['mass_out_kg']:.4f} kg\n")
                rel_diff = abs(mb20['mass_out_kg'] - mb100['mass_out_kg']) / mb20['mass_out_kg'] * 100 if mb20['mass_out_kg'] > 0 else 0
                f.write(f"  Relative Difference: {rel_diff:.2f}%\n")

            f.write("\n")

    print(f"\nSummary written to: {summary_file}")


if __name__ == '__main__':
    main()
