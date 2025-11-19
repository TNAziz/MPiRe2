#!/usr/bin/env python3
"""
Analyze results from pollutant test matrix

Compares performance across different pollutants and Kd values,
calculating removal efficiency, mass balance, and breakthrough curves.

Usage:
    python analyze_test_matrix_results.py
"""

import re
from pathlib import Path
from project_paths import output_path

# Test cases matching run_pollutant_test_matrix.py
TEST_CASES = [
    'NO3_low_mobile',
    'Atrazine_low',
    'Caffeine_low',
    'Zinc_medium',
    'Copper_medium',
    'Cadmium_medium',
    'Lead_high',
    'Pyrene_high',
    'BaP_very_high',
]


def load_results(test_case_name):
    """Load output files for a test case"""
    suffix = f"_{test_case_name}"

    results = {}

    # Load concentration time series
    conc_file = output_path(f'outC{suffix}.txt')
    if conc_file.exists():
        with open(conc_file, 'r') as f:
            results['concentration'] = [float(line.strip()) for line in f if line.strip()]
    else:
        results['concentration'] = None

    # Load mass flux time series
    mass_file = output_path(f'outM{suffix}.txt')
    if mass_file.exists():
        with open(mass_file, 'r') as f:
            results['mass_flux'] = [float(line.strip()) for line in f if line.strip()]
    else:
        results['mass_flux'] = None

    # Load pond concentration
    pond_file = output_path(f'outCpond{suffix}.txt')
    if pond_file.exists():
        with open(pond_file, 'r') as f:
            results['pond_conc'] = [float(line.strip()) for line in f if line.strip()]
    else:
        results['pond_conc'] = None

    return results


def calculate_statistics(results):
    """Calculate summary statistics from results"""
    stats = {}

    if results['concentration']:
        conc = results['concentration']
        stats['max_concentration'] = max(conc)
        stats['mean_concentration'] = sum(conc) / len(conc)
        stats['final_concentration'] = conc[-1]

        # Count timesteps above threshold (e.g., 10% of max)
        threshold = 0.1 * max(conc)
        stats['timesteps_above_threshold'] = sum(1 for c in conc if c > threshold)

    if results['mass_flux']:
        mass = results['mass_flux']
        stats['total_mass_out'] = sum(mass) * 20  # dt = 20 seconds
        stats['peak_mass_flux'] = max(mass) if mass else 0

    if results['pond_conc']:
        pond = results['pond_conc']
        stats['peak_pond_conc'] = max(pond) if pond else 0

    return stats


def calculate_removal_efficiency(test_case_name):
    """Calculate overall removal efficiency from input to output"""
    # Load input concentration
    from project_paths import input_path

    cin_file = input_path(f'Cin_{test_case_name}.txt')
    if not cin_file.exists():
        return None

    with open(cin_file, 'r') as f:
        cin = [float(line.strip()) for line in f if line.strip()]

    # Load output concentration
    suffix = f"_{test_case_name}"
    cout_file = output_path(f'outC{suffix}.txt')
    if not cout_file.exists():
        return None

    with open(cout_file, 'r') as f:
        cout = [float(line.strip()) for line in f if line.strip()]

    # Calculate total mass in and out
    dt = 20  # seconds

    # Mass in (assume flows from OUTPUTC2.txt)
    hydraulics_file = output_path('OUTPUTC2.txt')
    if not hydraulics_file.exists():
        return None

    Qin = []
    Qpipe = []
    with open(hydraulics_file, 'r') as f:
        lines = f.readlines()[1:]  # Skip header
        for line in lines:
            parts = line.split()
            if len(parts) >= 10:
                Qin.append(float(parts[1]))
                Qpipe.append(float(parts[9]))

    # Calculate mass balance
    mass_in = sum(Qin[i] * cin[i] * dt * 1000 for i in range(min(len(Qin), len(cin))))
    mass_out = sum(Qpipe[i] * cout[i] * dt * 1000 for i in range(min(len(Qpipe), len(cout))))

    if mass_in > 0:
        removal_efficiency = 100 * (1 - mass_out / mass_in)
    else:
        removal_efficiency = 0

    return {
        'mass_in_mg': mass_in,
        'mass_out_mg': mass_out,
        'removal_percent': removal_efficiency
    }


def print_comparison_table(results_dict):
    """Print formatted comparison table"""
    print("\n" + "="*100)
    print("POLLUTANT TEST MATRIX RESULTS COMPARISON")
    print("="*100)

    # Header
    print(f"\n{'Test Case':<20} {'Max Conc':>12} {'Mean Conc':>12} {'Final Conc':>12} "
          f"{'Peak Flux':>12} {'Removal %':>12}")
    print("-"*100)

    for test_name in TEST_CASES:
        if test_name in results_dict:
            stats = results_dict[test_name]['stats']
            removal = results_dict[test_name]['removal']

            max_c = stats.get('max_concentration', 0)
            mean_c = stats.get('mean_concentration', 0)
            final_c = stats.get('final_concentration', 0)
            peak_flux = stats.get('peak_mass_flux', 0)
            removal_pct = removal['removal_percent'] if removal else 0

            print(f"{test_name:<20} {max_c:>12.6f} {mean_c:>12.6f} {final_c:>12.6f} "
                  f"{peak_flux:>12.3f} {removal_pct:>11.1f}%")


def group_by_sorption_category(results_dict):
    """Group results by Kd category"""
    categories = {
        'Low Kd (<10)': ['NO3_low_mobile', 'Atrazine_low', 'Caffeine_low'],
        'Medium Kd (10-300)': ['Zinc_medium', 'Copper_medium', 'Cadmium_medium'],
        'High Kd (>300)': ['Lead_high', 'Pyrene_high', 'BaP_very_high'],
    }

    print("\n" + "="*100)
    print("RESULTS BY SORPTION CATEGORY")
    print("="*100)

    for category, test_names in categories.items():
        print(f"\n{category}")
        print("-"*100)

        removal_values = []
        for test_name in test_names:
            if test_name in results_dict and results_dict[test_name]['removal']:
                removal = results_dict[test_name]['removal']['removal_percent']
                removal_values.append(removal)
                print(f"  {test_name:<20} Removal: {removal:>6.1f}%")

        if removal_values:
            avg_removal = sum(removal_values) / len(removal_values)
            print(f"  {'Average':<20} Removal: {avg_removal:>6.1f}%")


def analyze_breakthrough_behavior(results_dict):
    """Analyze breakthrough curves"""
    print("\n" + "="*100)
    print("BREAKTHROUGH BEHAVIOR ANALYSIS")
    print("="*100)

    for test_name in TEST_CASES:
        if test_name not in results_dict:
            continue

        conc = results_dict[test_name]['results'].get('concentration')
        if not conc:
            continue

        max_conc = max(conc)
        breakthrough_threshold = 0.1 * max_conc

        # Find first breakthrough
        first_breakthrough = None
        for i, c in enumerate(conc):
            if c > breakthrough_threshold:
                first_breakthrough = i
                break

        # Find time to peak
        peak_time = conc.index(max_conc) if max_conc in conc else None

        # Calculate persistence (time above 10% of peak)
        persistence = sum(1 for c in conc if c > breakthrough_threshold)

        print(f"\n{test_name}:")
        print(f"  Max concentration: {max_conc:.6f} mg/L")
        if first_breakthrough:
            print(f"  First breakthrough: timestep {first_breakthrough} ({first_breakthrough*20/3600:.1f} hours)")
        if peak_time:
            print(f"  Time to peak: timestep {peak_time} ({peak_time*20/3600:.1f} hours)")
        print(f"  Persistence (>10% peak): {persistence} timesteps ({persistence*20/3600:.1f} hours)")


def main():
    """Run complete analysis"""
    print("="*100)
    print("ANALYZING POLLUTANT TEST MATRIX RESULTS")
    print("="*100)

    results_dict = {}

    # Load results for all test cases
    print("\nLoading results...")
    for test_name in TEST_CASES:
        print(f"  Loading: {test_name}...", end='')
        results = load_results(test_name)

        if results['concentration'] is None:
            print(" NOT FOUND")
            continue

        stats = calculate_statistics(results)
        removal = calculate_removal_efficiency(test_name)

        results_dict[test_name] = {
            'results': results,
            'stats': stats,
            'removal': removal
        }
        print(" ✓")

    if not results_dict:
        print("\nNo results found. Run test matrix first:")
        print("  python run_pollutant_test_matrix.py")
        return

    print(f"\nLoaded results for {len(results_dict)} test cases")

    # Print comparison table
    print_comparison_table(results_dict)

    # Group by sorption category
    group_by_sorption_category(results_dict)

    # Analyze breakthrough behavior
    analyze_breakthrough_behavior(results_dict)

    # Summary insights
    print("\n" + "="*100)
    print("KEY INSIGHTS")
    print("="*100)

    removal_by_kd = {}
    for test_name, data in results_dict.items():
        if data['removal']:
            removal_by_kd[test_name] = data['removal']['removal_percent']

    if removal_by_kd:
        best_removal = max(removal_by_kd.items(), key=lambda x: x[1])
        worst_removal = min(removal_by_kd.items(), key=lambda x: x[1])

        print(f"\n✓ Best removal:  {best_removal[0]:<20} ({best_removal[1]:.1f}%)")
        print(f"✓ Worst removal: {worst_removal[0]:<20} ({worst_removal[1]:.1f}%)")

        avg_removal = sum(removal_by_kd.values()) / len(removal_by_kd)
        print(f"\n✓ Average removal across all pollutants: {avg_removal:.1f}%")

    print("\n" + "="*100)
    print("ANALYSIS COMPLETE")
    print("="*100)


if __name__ == '__main__':
    main()
