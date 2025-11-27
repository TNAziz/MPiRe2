#!/usr/bin/env python3
"""
Visualization for Contaminant-Media Test Matrix Results

Creates bar charts showing removal efficiency for each media type
across all 17 contaminants.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# ==============================================================================
# CONFIGURATION
# ==============================================================================

RESULTS_FILE = os.path.join('outputs', 'contaminant_media_matrix_results.csv')
OUTPUT_DIR = 'outputs'
FIG_FILE = os.path.join(OUTPUT_DIR, 'contaminant_media_matrix_visualization.png')

# Color scheme for media types
MEDIA_COLORS = {
    'Base': '#7f7f7f',          # Gray
    'Biochar': '#8c564b',       # Brown
    'GAC': '#1f77b4',           # Blue
    'Iron Filings': '#ff7f0e',  # Orange
    'Wood Chip': '#2ca02c',     # Green
    'Zeolite': '#9467bd',       # Purple
}

# ==============================================================================
# MAIN VISUALIZATION FUNCTION
# ==============================================================================

def create_visualization():
    """Create bar chart visualization of removal efficiency by media and contaminant."""

    print("Loading results data...")
    df = pd.read_csv(RESULTS_FILE)

    # Filter successful cases only
    df = df[~df['removal_efficiency_percent'].isna()].copy()

    print(f"  Loaded {len(df)} successful simulation results")
    print(f"  Contaminants: {df['contaminant'].nunique()}")
    print(f"  Media types: {df['media'].nunique()}")

    # Get sorted lists
    contaminants = sorted(df['contaminant'].unique())
    media_types = sorted(df['media'].unique())

    print("\nCreating visualization...")

    # Create figure with subplots - one for each media type
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    fig.suptitle('Contaminant Removal Efficiency by Media Type',
                 fontsize=16, fontweight='bold', y=0.995)

    # Flatten axes for easier iteration
    axes_flat = axes.flatten()

    # Create a subplot for each media type
    for idx, media in enumerate(media_types):
        ax = axes_flat[idx]

        # Get data for this media type
        media_data = df[df['media'] == media].copy()
        media_data = media_data.set_index('contaminant').reindex(contaminants)

        # Extract removal efficiencies
        removal_eff = media_data['removal_efficiency_percent'].values

        # Create bar chart
        x_pos = np.arange(len(contaminants))
        bars = ax.bar(x_pos, removal_eff, color=MEDIA_COLORS[media],
                      alpha=0.8, edgecolor='black', linewidth=0.5)

        # Customize subplot
        ax.set_title(f'{media}', fontsize=12, fontweight='bold')
        ax.set_ylabel('Removal Efficiency (%)', fontsize=10)
        ax.set_ylim(0, 105)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(contaminants, rotation=45, ha='right', fontsize=8)
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.axhline(y=90, color='red', linestyle='--', linewidth=1, alpha=0.5, label='90% target')

        # Add mean line
        mean_removal = removal_eff.mean()
        ax.axhline(y=mean_removal, color='blue', linestyle='--',
                   linewidth=1.5, alpha=0.7, label=f'Mean: {mean_removal:.1f}%')

        # Add value labels on bars for values < 50% or > 99%
        for i, (bar, val) in enumerate(zip(bars, removal_eff)):
            if val < 50 or val > 99:
                ax.text(bar.get_x() + bar.get_width()/2, val + 2,
                       f'{val:.1f}', ha='center', va='bottom', fontsize=7)

        ax.legend(fontsize=8, loc='lower right')

    # Adjust layout
    plt.tight_layout()

    # Save figure
    print(f"\nSaving figure to: {FIG_FILE}")
    plt.savefig(FIG_FILE, dpi=300, bbox_inches='tight')
    print("  Figure saved successfully!")

    # Also create a summary comparison figure
    create_summary_comparison(df, contaminants, media_types)

    print("\nVisualization complete!")


def create_summary_comparison(df, contaminants, media_types):
    """Create a grouped bar chart comparing all media types for each contaminant."""

    FIG_FILE_2 = os.path.join(OUTPUT_DIR, 'contaminant_media_comparison.png')

    print("\nCreating comparison visualization...")

    # Pivot data for grouped bar chart
    pivot_data = df.pivot(index='contaminant', columns='media', values='removal_efficiency_percent')
    pivot_data = pivot_data.reindex(contaminants)
    pivot_data = pivot_data[media_types]  # Ensure consistent ordering

    # Create figure
    fig, ax = plt.subplots(figsize=(16, 8))

    # Set up bar positions
    x = np.arange(len(contaminants))
    width = 0.14  # Width of each bar
    multiplier = 0

    # Create grouped bars
    for media in media_types:
        offset = width * multiplier
        bars = ax.bar(x + offset, pivot_data[media], width,
                     label=media, color=MEDIA_COLORS[media],
                     alpha=0.8, edgecolor='black', linewidth=0.5)
        multiplier += 1

    # Customize plot
    ax.set_xlabel('Contaminant', fontsize=12, fontweight='bold')
    ax.set_ylabel('Removal Efficiency (%)', fontsize=12, fontweight='bold')
    ax.set_title('Contaminant Removal Efficiency: Comparison Across All Media Types',
                fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * 2.5)
    ax.set_xticklabels(contaminants, rotation=45, ha='right', fontsize=9)
    ax.set_ylim(0, 105)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.axhline(y=90, color='red', linestyle='--', linewidth=1, alpha=0.5, label='90% target')
    ax.legend(loc='upper right', fontsize=10, ncol=2)

    # Adjust layout
    plt.tight_layout()

    # Save figure
    print(f"Saving comparison figure to: {FIG_FILE_2}")
    plt.savefig(FIG_FILE_2, dpi=300, bbox_inches='tight')
    print("  Comparison figure saved successfully!")

    # Create heatmap
    create_heatmap(pivot_data, contaminants, media_types)


def create_heatmap(pivot_data, contaminants, media_types):
    """Create a heatmap showing removal efficiency across all combinations."""

    FIG_FILE_3 = os.path.join(OUTPUT_DIR, 'contaminant_media_heatmap.png')

    print("\nCreating heatmap visualization...")

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 12))

    # Create heatmap
    im = ax.imshow(pivot_data.values, cmap='RdYlGn', aspect='auto', vmin=0, vmax=100)

    # Set ticks and labels
    ax.set_xticks(np.arange(len(media_types)))
    ax.set_yticks(np.arange(len(contaminants)))
    ax.set_xticklabels(media_types, fontsize=10)
    ax.set_yticklabels(contaminants, fontsize=10)

    # Rotate x-axis labels
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

    # Add colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Removal Efficiency (%)', rotation=270, labelpad=20, fontsize=11)

    # Add text annotations
    for i in range(len(contaminants)):
        for j in range(len(media_types)):
            value = pivot_data.iloc[i, j]
            if pd.notna(value):
                text_color = 'white' if value < 50 else 'black'
                text = ax.text(j, i, f'{value:.1f}',
                             ha="center", va="center", color=text_color, fontsize=8)

    # Set title
    ax.set_title('Contaminant Removal Efficiency Heatmap\n(Contaminant × Media Type)',
                fontsize=13, fontweight='bold', pad=20)

    # Adjust layout
    plt.tight_layout()

    # Save figure
    print(f"Saving heatmap to: {FIG_FILE_3}")
    plt.savefig(FIG_FILE_3, dpi=300, bbox_inches='tight')
    print("  Heatmap saved successfully!")


def print_summary_statistics(df):
    """Print summary statistics about the results."""

    print("\n" + "="*80)
    print("SUMMARY STATISTICS")
    print("="*80)

    # Overall statistics
    print(f"\nOverall Removal Efficiency:")
    print(f"  Mean:   {df['removal_efficiency_percent'].mean():.2f}%")
    print(f"  Median: {df['removal_efficiency_percent'].median():.2f}%")
    print(f"  Std:    {df['removal_efficiency_percent'].std():.2f}%")
    print(f"  Min:    {df['removal_efficiency_percent'].min():.2f}%")
    print(f"  Max:    {df['removal_efficiency_percent'].max():.2f}%")

    # By media type
    print(f"\nBy Media Type:")
    media_summary = df.groupby('media')['removal_efficiency_percent'].agg(['mean', 'std', 'min', 'max'])
    media_summary = media_summary.sort_values('mean', ascending=False)
    for media, row in media_summary.iterrows():
        print(f"  {media:15s}: {row['mean']:6.2f}% (±{row['std']:5.2f}%) [{row['min']:6.2f}% - {row['max']:6.2f}%]")

    # By contaminant
    print(f"\nBy Contaminant (Top 5 and Bottom 5):")
    contam_summary = df.groupby('contaminant')['removal_efficiency_percent'].mean().sort_values(ascending=False)
    print("  Top 5:")
    for contam, mean_val in contam_summary.head(5).items():
        print(f"    {contam:20s}: {mean_val:6.2f}%")
    print("  Bottom 5:")
    for contam, mean_val in contam_summary.tail(5).items():
        print(f"    {contam:20s}: {mean_val:6.2f}%")


# ==============================================================================
# COMMAND LINE INTERFACE
# ==============================================================================

if __name__ == '__main__':
    print("="*80)
    print("CONTAMINANT-MEDIA MATRIX VISUALIZATION")
    print("="*80)
    print()

    # Check if results file exists
    if not os.path.exists(RESULTS_FILE):
        print(f"ERROR: Results file not found: {RESULTS_FILE}")
        print("Please run the test matrix first: python analysis/run_contaminant_media_matrix.py")
        exit(1)

    # Load data and print summary
    df = pd.read_csv(RESULTS_FILE)
    df = df[~df['removal_efficiency_percent'].isna()].copy()
    print_summary_statistics(df)

    print()

    # Create visualizations
    create_visualization()

    print("\n" + "="*80)
    print("All visualizations created successfully!")
    print("="*80)
    print("\nOutput files:")
    print(f"  1. {os.path.join(OUTPUT_DIR, 'contaminant_media_matrix_visualization.png')}")
    print(f"  2. {os.path.join(OUTPUT_DIR, 'contaminant_media_comparison.png')}")
    print(f"  3. {os.path.join(OUTPUT_DIR, 'contaminant_media_heatmap.png')}")
    print()
