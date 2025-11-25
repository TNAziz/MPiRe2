#!/usr/bin/env python3
"""
Analyze results from pollutant test matrix

Compares performance across different pollutants and Kd values,
calculating removal efficiency, mass balance, and breakthrough curves.

Usage:
    python analyze_test_matrix_results.py
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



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

    # Load mass balance summary (NEW)
    mass_balance_file = output_path(f'mass_balance_summary{suffix}.csv')
    if mass_balance_file.exists():
        with open(mass_balance_file, 'r') as f:
            lines = f.readlines()
            if len(lines) >= 2:
                headers = lines[0].strip().split(',')
                values = lines[1].strip().split(',')
                results['mass_balance'] = dict(zip(headers, values))
            else:
                results['mass_balance'] = None
    else:
        results['mass_balance'] = None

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
    print("\n" + "="*140)
    print("POLLUTANT TEST MATRIX RESULTS COMPARISON")
    print("="*140)

    # Header
    print(f"\n{'Test Case':<20} {'Kd':>8} {'Removal':>10} {'Effluent':>12} "
          f"{'Mass Err':>10} {'Biodeg':>10} {'Stored':>10} {'Model':<10}")
    print(f"{'':20} {'(L/kg)':>8} {'(%)':>10} {'(mg)':>12} "
          f"{'(%)':>10} {'(%)':>10} {'(%)':>10}")
    print("-"*140)

    for test_name in TEST_CASES:
        if test_name in results_dict:
            mb = results_dict[test_name]['results'].get('mass_balance')

            if mb:
                kd = float(mb.get('Kd_L_per_kg', 0))
                removal = float(mb.get('removal_efficiency_percent', 0))
                effluent = float(mb.get('cumulative_effluent_mass_mg', 0))
                error = float(mb.get('mass_balance_error_closure_percent', 0))
                biodeg = float(mb.get('fraction_biodegraded', 0)) * 100
                stored = float(mb.get('fraction_stored', 0)) * 100
                model = mb.get('sorption_model', 'unknown')

                print(f"{test_name:<20} {kd:>8.1f} {removal:>10.2f} {effluent:>12.2f} "
                      f"{error:>10.4f} {biodeg:>10.2f} {stored:>10.2f} {model:<10}")
            else:
                print(f"{test_name:<20} {'N/A':>8} {'N/A':>10} {'N/A':>12} "
                      f"{'N/A':>10} {'N/A':>10} {'N/A':>10} {'N/A':<10}")

    print("="*140)
    print("\nColumn Definitions:")
    print("  Kd         - Partition coefficient (L/kg)")
    print("  Removal    - Removal efficiency (%)")
    print("  Effluent   - Cumulative effluent mass released from bioretention (mg)")
    print("  Mass Err   - Mass balance error (%)")
    print("  Biodeg     - Fraction biodegraded (%)")
    print("  Stored     - Fraction stored in media (%)")
    print("  Model      - Sorption model used (kinetic/equilibrium)")
    print("="*140)


def group_by_sorption_category(results_dict):
    """Group results by Kd category"""
    categories = {
        'Low Kd (<10)': ['NO3_low_mobile', 'Atrazine_low', 'Caffeine_low'],
        'Medium Kd (10-300)': ['Zinc_medium', 'Copper_medium', 'Cadmium_medium'],
        'High Kd (>300)': ['Lead_high', 'Pyrene_high', 'BaP_very_high'],
    }

    print("\n" + "="*120)
    print("RESULTS BY SORPTION CATEGORY")
    print("="*120)

    for category, test_names in categories.items():
        print(f"\n{category}")
        print("-"*120)
        print(f"  {'Test Case':<20} {'Removal %':>10} {'Effluent (mg)':>15} {'Mass Error %':>15} {'Sorption Model':<15}")
        print("-"*120)

        removal_values = []
        effluent_values = []
        for test_name in test_names:
            if test_name in results_dict:
                mb = results_dict[test_name]['results'].get('mass_balance')
                if mb:
                    removal = float(mb.get('removal_efficiency_percent', 0))
                    effluent = float(mb.get('cumulative_effluent_mass_mg', 0))
                    error = float(mb.get('mass_balance_error_closure_percent', 0))
                    model = mb.get('sorption_model', 'unknown')

                    removal_values.append(removal)
                    effluent_values.append(effluent)

                    print(f"  {test_name:<20} {removal:>10.2f} {effluent:>15.2f} {error:>15.4f} {model:<15}")

        if removal_values:
            avg_removal = sum(removal_values) / len(removal_values)
            avg_effluent = sum(effluent_values) / len(effluent_values)
            print("-"*120)
            print(f"  {'Category Average':<20} {avg_removal:>10.2f} {avg_effluent:>15.2f}")


def print_detailed_mass_balance_table(results_dict):
    """Print detailed mass balance breakdown for all test cases"""
    print("\n" + "="*120)
    print("DETAILED MASS BALANCE BREAKDOWN")
    print("="*120)

    print(f"\n{'Test Case':<20} {'Mass In':>12} {'Pipe Out':>12} {'Overflow':>12} "
          f"{'Biodeg':>12} {'Stored':>12}")
    print(f"{'':20} {'(mg)':>12} {'(mg)':>12} {'(mg)':>12} "
          f"{'(mg)':>12} {'(mg)':>12}")
    print("-"*120)

    for test_name in TEST_CASES:
        if test_name in results_dict:
            mb = results_dict[test_name]['results'].get('mass_balance')

            if mb:
                mass_in = float(mb.get('total_mass_in_mg', 0))
                pipe_out = float(mb.get('mass_out_pipe_mg', 0))
                overflow = float(mb.get('mass_out_overflow_mg', 0))
                biodeg = float(mb.get('mass_biodegraded_mg', 0))
                stored = float(mb.get('mass_stored_closure_method_mg', 0))

                print(f"{test_name:<20} {mass_in:>12.2f} {pipe_out:>12.2f} {overflow:>12.2f} "
                      f"{biodeg:>12.2f} {stored:>12.2f}")

    print("="*120)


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

    # Print detailed mass balance breakdown
    print_detailed_mass_balance_table(results_dict)

    # Analyze breakthrough behavior
    analyze_breakthrough_behavior(results_dict)

    # Summary insights
    print("\n" + "="*120)
    print("KEY INSIGHTS")
    print("="*120)

    removal_by_kd = {}
    effluent_by_kd = {}
    mass_errors = []

    for test_name, data in results_dict.items():
        mb = data['results'].get('mass_balance')
        if mb:
            removal_by_kd[test_name] = float(mb.get('removal_efficiency_percent', 0))
            effluent_by_kd[test_name] = float(mb.get('cumulative_effluent_mass_mg', 0))
            mass_errors.append(float(mb.get('mass_balance_error_closure_percent', 0)))

    if removal_by_kd:
        best_removal = max(removal_by_kd.items(), key=lambda x: x[1])
        worst_removal = min(removal_by_kd.items(), key=lambda x: x[1])

        print(f"\n✓ Best removal:  {best_removal[0]:<20} ({best_removal[1]:.2f}%)")
        print(f"✓ Worst removal: {worst_removal[0]:<20} ({worst_removal[1]:.2f}%)")

        avg_removal = sum(removal_by_kd.values()) / len(removal_by_kd)
        print(f"\n✓ Average removal across all pollutants: {avg_removal:.2f}%")

    if effluent_by_kd:
        min_effluent = min(effluent_by_kd.items(), key=lambda x: x[1])
        max_effluent = max(effluent_by_kd.items(), key=lambda x: x[1])
        total_effluent = sum(effluent_by_kd.values())

        print(f"\n✓ Lowest effluent:  {min_effluent[0]:<20} ({min_effluent[1]:.2f} mg)")
        print(f"✓ Highest effluent: {max_effluent[0]:<20} ({max_effluent[1]:.2f} mg)")
        print(f"✓ Total cumulative effluent (all pollutants): {total_effluent:.2f} mg ({total_effluent/1000:.4f} g)")

    if mass_errors:
        avg_error = sum(mass_errors) / len(mass_errors)
        max_error = max(mass_errors)
        print(f"\n✓ Mass balance performance:")
        print(f"  Average error: {avg_error:.4f}%")
        print(f"  Maximum error: {max_error:.4f}%")
        if max_error < 2.0:
            print(f"  Status: ✓ EXCELLENT (all < 2%)")
        elif max_error < 5.0:
            print(f"  Status: ✓ GOOD (all < 5%)")
        else:
            print(f"  Status: ⚠ NEEDS REVIEW (some > 5%)")

    print("\n" + "="*120)
    print("ANALYSIS COMPLETE")
    print("="*120)


if __name__ == '__main__':
    main()
