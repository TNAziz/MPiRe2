#!/usr/bin/env python3
"""
Visualize 20-year capacity utilization for different media types
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
import matplotlib.pyplot as plt

# Filter properties
filter_soil_mass_kg = 9771  # kg

# Media capacities
media_types = ['GAC', 'Biochar', 'Zeolite', 'Sand']
Smax_values = [150000, 50000, 15000, 500]  # mg/kg
colors = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D']

# Loading scenarios
mass_per_event_mg = 954  # mg per event
service_life_years = 20

# Storm scenarios
storm_frequencies = {
    'Arid\n(10/yr)': 10,
    'Temperate\n(25/yr)': 25,
    'Humid\n(40/yr)': 40
}

# Contaminant multipliers
contaminant_scenarios = {
    'Single': 1,
    'PAH-mix': 3,
    'Mixed\norganic': 5,
    'Full\nspectrum': 10
}

# Background multipliers
background_scenarios = {
    'None': 1.0,
    '+20%': 1.2,
    '+35%': 1.35,
    '+50%': 1.5
}

# Aging factors
aging_scenarios = {
    'New': 1.0,
    '20% loss': 0.8,
    '40% loss': 0.6
}

# Create comprehensive figure
fig = plt.figure(figsize=(16, 12))
gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)

# ============================================================================
# PLOT 1: Single contaminant, different storm frequencies
# ============================================================================
ax1 = fig.add_subplot(gs[0, 0])

x_pos = np.arange(len(storm_frequencies))
width = 0.2

for i, (media, Smax) in enumerate(zip(media_types, Smax_values)):
    capacity_mg = Smax * filter_soil_mass_kg
    utilizations = []

    for storm_freq in storm_frequencies.values():
        total_storms = storm_freq * service_life_years
        loading = total_storms * mass_per_event_mg
        util = 100 * loading / capacity_mg
        utilizations.append(util)

    ax1.bar(x_pos + i*width, utilizations, width, label=media, color=colors[i])

ax1.set_ylabel('Capacity Utilization (%)', fontsize=11, fontweight='bold')
ax1.set_xlabel('Climate Scenario', fontsize=11, fontweight='bold')
ax1.set_title('Effect of Storm Frequency\n(Single Contaminant)', fontsize=12, fontweight='bold')
ax1.set_xticks(x_pos + width * 1.5)
ax1.set_xticklabels(storm_frequencies.keys(), fontsize=9)
ax1.legend(fontsize=9)
ax1.grid(axis='y', alpha=0.3)
ax1.set_ylim([0, max(utilizations) * 1.2])

# ============================================================================
# PLOT 2: Multiple contaminants effect (temperate climate)
# ============================================================================
ax2 = fig.add_subplot(gs[0, 1])

x_pos = np.arange(len(contaminant_scenarios))
width = 0.2
storm_freq = 25  # Temperate climate

for i, (media, Smax) in enumerate(zip(media_types, Smax_values)):
    capacity_mg = Smax * filter_soil_mass_kg
    utilizations = []

    for multiplier in contaminant_scenarios.values():
        total_storms = storm_freq * service_life_years
        loading = total_storms * mass_per_event_mg * multiplier
        util = 100 * loading / capacity_mg
        utilizations.append(util)

    ax2.bar(x_pos + i*width, utilizations, width, label=media, color=colors[i])

ax2.set_ylabel('Capacity Utilization (%)', fontsize=11, fontweight='bold')
ax2.set_xlabel('Contaminant Loading', fontsize=11, fontweight='bold')
ax2.set_title('Effect of Multiple Contaminants\n(Temperate, 25 storms/yr)', fontsize=12, fontweight='bold')
ax2.set_xticks(x_pos + width * 1.5)
ax2.set_xticklabels(contaminant_scenarios.keys(), fontsize=9)
ax2.legend(fontsize=9)
ax2.grid(axis='y', alpha=0.3)

# ============================================================================
# PLOT 3: Background contamination effect
# ============================================================================
ax3 = fig.add_subplot(gs[0, 2])

# Focus on GAC and Biochar only for clarity
selected_media = ['GAC', 'Biochar']
selected_Smax = [150000, 50000]
selected_colors = ['#2E86AB', '#A23B72']

x_pos = np.arange(len(background_scenarios))
width = 0.35
storm_freq = 25
contam_mult = 5  # Mixed organic

for i, (media, Smax) in enumerate(zip(selected_media, selected_Smax)):
    capacity_mg = Smax * filter_soil_mass_kg
    utilizations = []

    for bg_mult in background_scenarios.values():
        total_storms = storm_freq * service_life_years
        loading = total_storms * mass_per_event_mg * contam_mult * bg_mult
        util = 100 * loading / capacity_mg
        utilizations.append(util)

    ax3.bar(x_pos + i*width, utilizations, width, label=media, color=selected_colors[i])

ax3.set_ylabel('Capacity Utilization (%)', fontsize=11, fontweight='bold')
ax3.set_xlabel('Background Loading', fontsize=11, fontweight='bold')
ax3.set_title('Effect of Background Contamination\n(Mixed organics, 25 storms/yr)', fontsize=12, fontweight='bold')
ax3.set_xticks(x_pos + width * 0.5)
ax3.set_xticklabels(background_scenarios.keys(), fontsize=9)
ax3.legend(fontsize=9)
ax3.grid(axis='y', alpha=0.3)

# ============================================================================
# PLOT 4: Media aging effect
# ============================================================================
ax4 = fig.add_subplot(gs[1, 0])

x_pos = np.arange(len(aging_scenarios))
width = 0.35
storm_freq = 25
contam_mult = 5
bg_mult = 1.35

for i, (media, Smax_theoretical) in enumerate(zip(selected_media, selected_Smax)):
    utilizations = []

    for aging_factor in aging_scenarios.values():
        Smax_effective = Smax_theoretical * aging_factor
        capacity_mg = Smax_effective * filter_soil_mass_kg
        total_storms = storm_freq * service_life_years
        loading = total_storms * mass_per_event_mg * contam_mult * bg_mult
        util = 100 * loading / capacity_mg
        utilizations.append(util)

    ax4.bar(x_pos + i*width, utilizations, width, label=media, color=selected_colors[i])

ax4.set_ylabel('Capacity Utilization (%)', fontsize=11, fontweight='bold')
ax4.set_xlabel('Aging Scenario', fontsize=11, fontweight='bold')
ax4.set_title('Effect of Media Aging\n(Realistic loading)', fontsize=12, fontweight='bold')
ax4.set_xticks(x_pos + width * 0.5)
ax4.set_xticklabels(aging_scenarios.keys(), fontsize=9)
ax4.legend(fontsize=9)
ax4.grid(axis='y', alpha=0.3)
ax4.axhline(50, color='orange', linestyle='--', linewidth=1.5, alpha=0.7, label='Design limit (50%)')
ax4.axhline(70, color='red', linestyle='--', linewidth=1.5, alpha=0.7, label='Replacement (70%)')

# ============================================================================
# PLOT 5: Comparison of all scenarios for GAC
# ============================================================================
ax5 = fig.add_subplot(gs[1, 1])

scenarios_gac = [
    ('Best case\n(arid, single)', 10, 1, 1.0, 1.0),
    ('Typical\n(temp, mixed)', 25, 5, 1.2, 0.8),
    ('Realistic\n(temp, multi+bg)', 25, 5, 1.35, 0.6),
    ('Worst case\n(humid, all)', 40, 10, 1.5, 0.6),
]

scenario_names = [s[0] for s in scenarios_gac]
utilizations_gac = []

Smax = 150000  # GAC

for name, storms, contam, bg, aging in scenarios_gac:
    Smax_eff = Smax * aging
    capacity_mg = Smax_eff * filter_soil_mass_kg
    total_storms = storms * service_life_years
    loading = total_storms * mass_per_event_mg * contam * bg
    util = 100 * loading / capacity_mg
    utilizations_gac.append(util)

bars = ax5.barh(scenario_names, utilizations_gac, color='#2E86AB', alpha=0.7)

# Color code by utilization level
for i, (bar, util) in enumerate(zip(bars, utilizations_gac)):
    if util < 1:
        bar.set_color('#2ECC71')  # Green
    elif util < 3:
        bar.set_color('#F39C12')  # Orange
    else:
        bar.set_color('#E74C3C')  # Red

ax5.set_xlabel('Capacity Utilization (%)', fontsize=11, fontweight='bold')
ax5.set_title('GAC: Range of 20-Year Scenarios', fontsize=12, fontweight='bold')
ax5.grid(axis='x', alpha=0.3)
ax5.axvline(50, color='orange', linestyle='--', linewidth=1.5, alpha=0.5)
ax5.axvline(70, color='red', linestyle='--', linewidth=1.5, alpha=0.5)

# Add value labels
for i, util in enumerate(utilizations_gac):
    ax5.text(util + 0.05, i, f'{util:.2f}%', va='center', fontsize=9, fontweight='bold')

# ============================================================================
# PLOT 6: Service life prediction for different media
# ============================================================================
ax6 = fig.add_subplot(gs[1, 2])

# Calculate years to reach 50% and 70% capacity
# Realistic scenario: 25 storms/yr, 5x contam, 1.35 bg, 0.6 aging
storms_per_year = 25
contam_mult = 5
bg_mult = 1.35
aging_factor = 0.6
loading_per_year = storms_per_year * mass_per_event_mg * contam_mult * bg_mult  # mg/year

media_plot = ['GAC', 'Biochar', 'Zeolite']
Smax_plot = [150000, 50000, 15000]
colors_plot = ['#2E86AB', '#A23B72', '#F18F01']

years_50 = []
years_70 = []

for Smax in Smax_plot:
    Smax_eff = Smax * aging_factor
    capacity_mg = Smax_eff * filter_soil_mass_kg

    y50 = 0.5 * capacity_mg / loading_per_year
    y70 = 0.7 * capacity_mg / loading_per_year

    years_50.append(min(y50, 500))  # Cap at 500 for display
    years_70.append(min(y70, 500))

x_pos = np.arange(len(media_plot))
width = 0.35

ax6.bar(x_pos, years_50, width, label='50% capacity', color=colors_plot, alpha=0.6)
ax6.bar(x_pos + width, years_70, width, label='70% capacity', color=colors_plot, alpha=0.9)

ax6.set_ylabel('Years to Capacity', fontsize=11, fontweight='bold')
ax6.set_xlabel('Media Type', fontsize=11, fontweight='bold')
ax6.set_title('Predicted Service Life\n(Sorption capacity only)', fontsize=12, fontweight='bold')
ax6.set_xticks(x_pos + width/2)
ax6.set_xticklabels(media_plot, fontsize=10)
ax6.legend(fontsize=9)
ax6.grid(axis='y', alpha=0.3)
ax6.axhline(20, color='green', linestyle='--', linewidth=2, alpha=0.7, label='Design life')
ax6.set_ylim([0, 250])

# Add note
ax6.text(0.5, 0.95, 'Note: Actual replacement typically\nneeded at 10-20 years due to\nhydraulic failure, not capacity',
         transform=ax6.transAxes, ha='center', va='top', fontsize=8,
         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

# ============================================================================
# PLOT 7: Cumulative loading over time
# ============================================================================
ax7 = fig.add_subplot(gs[2, :])

years = np.arange(0, 51)
storms_per_year = 25
contam_mult = 5
bg_mult = 1.35

# Calculate cumulative loading for each media
for media, Smax, color in zip(media_types[:3], Smax_values[:3], colors[:3]):
    Smax_eff = Smax * 0.6  # With aging
    capacity_mg = Smax_eff * filter_soil_mass_kg

    cumulative_loading = years * storms_per_year * mass_per_event_mg * contam_mult * bg_mult
    capacity_percent = 100 * cumulative_loading / capacity_mg

    ax7.plot(years, capacity_percent, linewidth=2.5, color=color, label=media)

    # Mark 50% and 70% points
    if capacity_percent[-1] < 100:
        idx_50 = np.where(capacity_percent >= 50)[0]
        if len(idx_50) > 0:
            yr_50 = years[idx_50[0]]
            ax7.plot(yr_50, 50, 'o', color=color, markersize=8, markeredgecolor='white', markeredgewidth=1.5)

        idx_70 = np.where(capacity_percent >= 70)[0]
        if len(idx_70) > 0:
            yr_70 = years[idx_70[0]]
            ax7.plot(yr_70, 70, 's', color=color, markersize=8, markeredgecolor='white', markeredgewidth=1.5)

# Design life and limits
ax7.axvline(20, color='green', linestyle='--', linewidth=2, alpha=0.7, label='Design life (20 yr)')
ax7.axhline(50, color='orange', linestyle='--', linewidth=1.5, alpha=0.5, label='50% capacity')
ax7.axhline(70, color='red', linestyle='--', linewidth=1.5, alpha=0.5, label='70% capacity')

ax7.fill_between(years, 0, 50, alpha=0.1, color='green', label='Safe zone')
ax7.fill_between(years, 50, 70, alpha=0.1, color='orange')
ax7.fill_between(years, 70, 100, alpha=0.1, color='red', label='Replace')

ax7.set_xlabel('Years of Operation', fontsize=12, fontweight='bold')
ax7.set_ylabel('Capacity Utilization (%)', fontsize=12, fontweight='bold')
ax7.set_title('Cumulative Capacity Utilization Over Time\n(Realistic scenario: 25 storms/yr, mixed organics, 35% background, 40% aging)',
              fontsize=13, fontweight='bold')
ax7.legend(loc='upper left', fontsize=10, ncol=2)
ax7.grid(True, alpha=0.3)
ax7.set_xlim([0, 50])
ax7.set_ylim([0, 15])

# Add annotation
ax7.annotate('Even after 20 years,\nGAC uses <1% capacity!',
            xy=(20, 0.4), xytext=(30, 3),
            arrowprops=dict(arrowstyle='->', lw=2, color='#2E86AB'),
            fontsize=11, fontweight='bold', color='#2E86AB',
            bbox=dict(boxstyle='round', facecolor='white', edgecolor='#2E86AB', linewidth=2))

plt.suptitle('20-Year Sorption Capacity Analysis for Bioretention Filter Media',
             fontsize=16, fontweight='bold', y=0.995)

plt.savefig('data/outputs/20year_capacity_analysis.png', dpi=300, bbox_inches='tight')
print("\nFigure saved: data/outputs/20year_capacity_analysis.png")

plt.show()
