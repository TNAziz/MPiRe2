"""
Explore and visualize pollutant parameter ranges

Analyzes the Kd (partition coefficient) ranges across contaminants and media types
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pollutant_parameter_sampler import PollutantParameterSampler


def analyze_kd_ranges():
    """
    Analyze Kd ranges for all contaminants
    """
    sampler = PollutantParameterSampler()

    print("=" * 80)
    print("PARTITION COEFFICIENT (Kd) ANALYSIS")
    print("=" * 80)
    print()

    # Collect Kd data for all contaminants
    kd_summary = []

    for contaminant in sampler.contaminants:
        kd_range = sampler.get_kd_range(contaminant)

        if kd_range['min'] is not None:
            kd_summary.append({
                'Contaminant': contaminant,
                'Kd_min': kd_range['min'],
                'Kd_max': kd_range['max'],
                'Kd_range': kd_range['max'] / kd_range['min'],
                'Base_Kd': kd_range['media_values'].get('Base', {}).get('avg', np.nan)
            })

    # Create DataFrame
    kd_df = pd.DataFrame(kd_summary).sort_values('Base_Kd')

    print("Kd Summary (sorted by Base media Kd):")
    print("=" * 80)
    print(f"{'Contaminant':<20} {'Base Kd':>12} {'Min Kd':>12} {'Max Kd':>12} {'Range':>10}")
    print(f"{'':20} {'(L/kg)':>12} {'(L/kg)':>12} {'(L/kg)':>12} {'(max/min)':>10}")
    print("-" * 80)

    for _, row in kd_df.iterrows():
        print(f"{row['Contaminant']:<20} {row['Base_Kd']:12.1f} {row['Kd_min']:12.1f} "
              f"{row['Kd_max']:12.1f} {row['Kd_range']:10.1f}×")

    print()
    print("Key observations:")
    print(f"  - Lowest Kd:  {kd_df.iloc[0]['Contaminant']} ({kd_df.iloc[0]['Base_Kd']:.1f} L/kg)")
    print(f"  - Highest Kd: {kd_df.iloc[-1]['Contaminant']} ({kd_df.iloc[-1]['Base_Kd']:.1f} L/kg)")
    print(f"  - Kd spans {kd_df['Base_Kd'].max() / kd_df['Base_Kd'].min():.0f}× range in Base media")
    print()

    return kd_df


def compare_media_types():
    """
    Compare Kd values across media types for selected contaminants
    """
    sampler = PollutantParameterSampler()

    # Select representative contaminants
    contaminants = ['Atrazine', 'Caffeine', 'Copper', 'Lead', 'Zinc', 'Pyrene']

    print("=" * 80)
    print("Kd COMPARISON ACROSS MEDIA TYPES")
    print("=" * 80)
    print()

    for contaminant in contaminants:
        if contaminant not in sampler.contaminants:
            continue

        print(f"{contaminant}:")
        kd_range = sampler.get_kd_range(contaminant)

        for media in ['Base', 'Biochar', 'GAC', 'Zeolite', 'Wood Chip', 'Iron Filings']:
            if media in kd_range['media_values']:
                kd_data = kd_range['media_values'][media]
                avg = kd_data['avg']
                dist = kd_data['distribution']
                print(f"  {media:15s}: {avg:10.1f} L/kg  ({dist})")

        print()


def plot_kd_ranges(kd_df, output_file='kd_ranges.png'):
    """
    Create visualization of Kd ranges
    """
    sampler = PollutantParameterSampler()

    # Create figure with multiple subplots
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    # Plot 1: Kd by contaminant (Base media)
    ax1 = axes[0]
    contaminants = kd_df['Contaminant'].values
    kd_base = kd_df['Base_Kd'].values

    colors = ['blue' if kd < 10 else 'green' if kd < 100 else 'orange' if kd < 1000 else 'red'
              for kd in kd_base]

    ax1.barh(range(len(contaminants)), kd_base, color=colors, alpha=0.7)
    ax1.set_yticks(range(len(contaminants)))
    ax1.set_yticklabels(contaminants, fontsize=9)
    ax1.set_xlabel('Kd (L/kg) - Base Media', fontsize=11)
    ax1.set_title('Partition Coefficient (Kd) for Different Contaminants', fontsize=12, fontweight='bold')
    ax1.set_xscale('log')
    ax1.grid(True, alpha=0.3, which='both')
    ax1.axvline(10, color='gray', linestyle='--', linewidth=1, alpha=0.5, label='Kd thresholds')
    ax1.axvline(100, color='gray', linestyle='--', linewidth=1, alpha=0.5)
    ax1.axvline(1000, color='gray', linestyle='--', linewidth=1, alpha=0.5)

    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='blue', alpha=0.7, label='Very Low (Kd < 10)'),
        Patch(facecolor='green', alpha=0.7, label='Low (10 ≤ Kd < 100)'),
        Patch(facecolor='orange', alpha=0.7, label='Medium (100 ≤ Kd < 1000)'),
        Patch(facecolor='red', alpha=0.7, label='High (Kd ≥ 1000)')
    ]
    ax1.legend(handles=legend_elements, loc='lower right', fontsize=9)

    # Plot 2: Kd range across media types for selected contaminants
    ax2 = axes[1]
    selected = ['Atrazine', 'Caffeine', 'Copper', 'Lead', 'Zinc', 'Pyrene']
    media_types = ['Base', 'Biochar', 'GAC']

    x_pos = np.arange(len(selected))
    width = 0.25

    for i, media in enumerate(media_types):
        kd_values = []
        for contaminant in selected:
            kd_range = sampler.get_kd_range(contaminant)
            if media in kd_range['media_values']:
                kd_values.append(kd_range['media_values'][media]['avg'])
            else:
                kd_values.append(np.nan)

        ax2.bar(x_pos + i*width, kd_values, width, label=media, alpha=0.7)

    ax2.set_ylabel('Kd (L/kg)', fontsize=11)
    ax2.set_xlabel('Contaminant', fontsize=11)
    ax2.set_title('Kd Comparison Across Media Types', fontsize=12, fontweight='bold')
    ax2.set_xticks(x_pos + width)
    ax2.set_xticklabels(selected, rotation=45, ha='right')
    ax2.set_yscale('log')
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"Plot saved to {output_file}")

    return fig


def generate_monte_carlo_sets(contaminant, media, n_sets=1000, seed=42):
    """
    Generate Monte Carlo parameter sets for a contaminant

    Args:
        contaminant: Contaminant name
        media: Media type
        n_sets: Number of parameter sets to generate
        seed: Random seed

    Returns:
        DataFrame with sampled parameters
    """
    sampler = PollutantParameterSampler()

    print(f"Generating {n_sets} Monte Carlo parameter sets for {contaminant} in {media} media...")

    params = sampler.sample_all_parameters(contaminant, media, n_samples=n_sets, seed=seed)

    # Convert to DataFrame
    df = pd.DataFrame(params)

    # Remove columns that are all None or NaN
    df = df.dropna(axis=1, how='all')

    print(f"  Generated {len(df)} parameter sets")
    print(f"  Parameters: {', '.join(df.columns)}")
    print()

    # Show statistics
    print("Parameter Statistics:")
    print(df.describe())
    print()

    return df


if __name__ == "__main__":

    print("=" * 80)
    print("POLLUTANT PARAMETER RANGE EXPLORER")
    print("=" * 80)
    print()

    # Analyze Kd ranges
    kd_df = analyze_kd_ranges()
    print()

    # Compare media types
    compare_media_types()

    # Generate Monte Carlo sets for Copper
    print("=" * 80)
    print("MONTE CARLO PARAMETER GENERATION EXAMPLE")
    print("=" * 80)
    print()

    mc_df = generate_monte_carlo_sets('Copper', 'Base', n_sets=100, seed=42)

    # Plot Kd ranges
    print("=" * 80)
    print("CREATING VISUALIZATIONS")
    print("=" * 80)
    print()

    plot_kd_ranges(kd_df, 'kd_ranges.png')
    print()

    print("=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
