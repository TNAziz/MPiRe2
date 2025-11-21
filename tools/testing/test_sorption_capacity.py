#!/usr/bin/env python3
"""
Test to investigate sorption capacity limitations in the current model

This script examines whether the model accounts for finite sorption capacity
by simulating continuous contaminant loading over extended periods.
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from parameter_extractor import ParameterExtractor
from project_paths import input_path, output_path, ensure_directories
import subprocess
import sys

ensure_directories()
extractor = ParameterExtractor()

print("="*80)
print("SORPTION CAPACITY INVESTIGATION")
print("="*80)

# Test scenario: GAC + Benzo[a]pyrene (high Kd)
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')
Kd = result['Kd']

print(f"\nTest Scenario: GAC + Benzo[a]pyrene")
print(f"  Kd = {Kd:,.0f} L/kg")

# Calculate theoretical capacity
ro = 1.5  # kg/L = 1500 kg/m³ (bulk density)
nf = 0.4  # porosity
Df = 0.5  # m (filter depth)
Abott = 13.0275  # m² (filter area)

filter_volume_m3 = Df * Abott  # m³
filter_soil_mass_kg = ro * 1000 * filter_volume_m3  # kg

print(f"\nFilter Properties:")
print(f"  Volume: {filter_volume_m3:.2f} m³")
print(f"  Soil mass: {filter_soil_mass_kg:.0f} kg")

print("\n" + "="*80)
print("LINEAR ISOTHERM MODEL (Current Implementation)")
print("="*80)

print(f"""
Current model uses: sk = Kd × c

Where:
  sk = sorbed concentration [mg/kg]
  c = dissolved concentration [mg/L]
  Kd = {Kd:,.0f} L/kg (partition coefficient)

KEY LIMITATION: This has NO MAXIMUM CAPACITY!
  - sk can grow indefinitely as long as c > 0
  - In reality, sorption sites are finite
  - Media has maximum sorption capacity (Smax)
""")

# Example: what happens if we continuously load contaminant?
print("\n" + "="*80)
print("HYPOTHETICAL LONG-TERM LOADING SCENARIO")
print("="*80)

# Assume continuous loading at 1 mg/L for increasing durations
c_inflow = 1.0  # mg/L (continuous)
duration_years = [1, 5, 10, 20, 50]

# At equilibrium with linear isotherm
# If inflow concentration is 1 mg/L and it reaches filter at ~0.5 mg/L
c_filter_dissolved = 0.5  # mg/L (example steady-state)

print(f"\nAssuming steady-state dissolved concentration in filter: {c_filter_dissolved} mg/L")
print(f"With linear isotherm: sk = {Kd:,.0f} × {c_filter_dissolved} = {Kd * c_filter_dissolved:,.0f} mg/kg")
print(f"\nTotal sorbed mass = {Kd * c_filter_dissolved:,.0f} mg/kg × {filter_soil_mass_kg:.0f} kg")
print(f"                   = {Kd * c_filter_dissolved * filter_soil_mass_kg:,.0f} mg")
print(f"                   = {Kd * c_filter_dissolved * filter_soil_mass_kg / 1000:,.0f} grams")
print(f"                   = {Kd * c_filter_dissolved * filter_soil_mass_kg / 1e6:,.1f} kg")

print("\n⚠️  This is the SAME for 1 year or 50 years!")
print("    The model assumes infinite capacity at this concentration level.")

print("\n" + "="*80)
print("REALISTIC SORPTION ISOTHERMS")
print("="*80)

print("""
Real-world sorption has FINITE CAPACITY modeled by:

1. LANGMUIR ISOTHERM (most common for activated carbon):

   sk = (Smax × Kd × c) / (1 + Kd × c)

   Where Smax = maximum sorption capacity [mg/kg]

   Behavior:
   - At LOW c: sk ≈ Kd × c (linear, like current model)
   - At HIGH c: sk → Smax (saturation)

   Example for GAC + organics:
     Smax ≈ 100,000 - 400,000 mg/kg (10-40% by weight)

2. FREUNDLICH ISOTHERM (often used for soil):

   sk = Kf × c^n

   Where:
     Kf = Freundlich coefficient [mg/kg / (mg/L)^n]
     n = exponent (typically 0.3 - 0.9 for favorable sorption)

   Behavior:
   - Nonlinear capacity limitation
   - As c increases, incremental sorption decreases

3. DUAL-MODE ISOTHERM (sometimes for activated carbon):

   sk = Kd × c + (Smax × b × c) / (1 + b × c)

   Linear + Langmuir components
""")

print("\n" + "="*80)
print("BREAKTHROUGH CURVES")
print("="*80)

print("""
In practice, activated carbon beds show BREAKTHROUGH:

1. Initial Phase (clean media):
   - High removal efficiency (>99%)
   - Effluent concentration ≈ 0

2. Loading Phase:
   - Mass transfer zone moves through bed
   - Upstream layers approach saturation
   - Downstream layers still clean

3. Breakthrough Phase:
   - Front reaches end of bed
   - Effluent concentration increases
   - Removal efficiency decreases

4. Exhaustion Phase:
   - All media near saturation
   - Effluent ≈ Influent
   - No more removal

Current model with linear isotherm will NEVER show breakthrough!
""")

print("\n" + "="*80)
print("ESTIMATED CAPACITY FOR GAC")
print("="*80)

# Typical GAC capacity for PAHs (like Benzo[a]pyrene)
typical_capacity_range = (50000, 200000)  # mg/kg (5-20% by weight)

for Smax in typical_capacity_range:
    total_capacity_mg = Smax * filter_soil_mass_kg
    total_capacity_kg = total_capacity_mg / 1e6

    print(f"\nIf Smax = {Smax:,} mg/kg ({Smax/10000:.1f}% by weight):")
    print(f"  Total filter capacity: {total_capacity_mg:,.0f} mg = {total_capacity_kg:.2f} kg")

    # How long would it take to reach 50% capacity?
    # Assume 1000 mg enters filter per 10-hour storm event
    mg_per_event = 950  # From our previous analysis
    events_to_50_percent = (0.5 * total_capacity_mg) / mg_per_event
    years_to_50_percent = events_to_50_percent * 10 / (24 * 365)  # Assume 10-hour events

    print(f"  Events to reach 50% capacity: {events_to_50_percent:,.0f}")
    print(f"  Continuous loading time: {years_to_50_percent:.1f} years")

    # More realistic: storm events
    storms_per_year = 20  # Example
    years_realistic = events_to_50_percent / storms_per_year
    print(f"  With {storms_per_year} storms/year: {years_realistic:.1f} years to 50% capacity")

print("\n" + "="*80)
print("CONCLUSIONS")
print("="*80)

print("""
1. ✅ Current Model Assumption:
   - Linear isotherm: sk = Kd × c
   - Appropriate for SHORT-TERM simulations (hours to days)
   - Appropriate when concentrations remain LOW
   - Appropriate when sorbed mass << sorption capacity

2. ⚠️  Model Limitation:
   - Does NOT account for finite sorption capacity
   - Will NOT show breakthrough behavior
   - NOT suitable for LONG-TERM simulations (years)
   - NOT suitable for HIGH concentration scenarios

3. 🔧 For Long-Term Simulations, Need:
   - Langmuir or Freundlich isotherms
   - Maximum sorption capacity (Smax) parameter
   - Breakthrough curve modeling
   - Media replacement/regeneration tracking

4. 📊 Design Service Life Estimation:
   - Requires capacity-limited isotherm model
   - Laboratory testing to determine Smax
   - Safety factor for design (typically replace at 50-70% capacity)
   - Consider multiple contaminants competing for sites

5. ✅ When Current Model IS Appropriate:
   - Individual storm event simulations (✓ current use case)
   - Clean or lightly-loaded media
   - Dissolved concentrations well below saturation
   - Focus on hydraulic performance and peak concentrations

6. ❌ When Current Model is NOT Appropriate:
   - Multi-year continuous operation
   - Media service life estimation
   - Breakthrough time prediction
   - Sizing media depth for complete capture
""")

print("\n" + "="*80)
print("RECOMMENDATIONS")
print("="*80)

print("""
For your current use case (10-hour storm events):
  ✅ Linear isotherm is ACCEPTABLE
  - Fresh or lightly-loaded media assumed
  - Short duration relative to breakthrough timescale
  - Typical bioretention design assumes periodic media replacement

For future enhancements:
  1. Add Langmuir isotherm option:
     sk = (Smax × Kd × c) / (1 + Kd × c)

  2. Add Smax to parameter database
     - Literature values for GAC, biochar, zeolite, etc.
     - Typically 50,000-400,000 mg/kg for activated carbon
     - Much lower for sand/soil (100-1,000 mg/kg)

  3. Track cumulative mass loaded over multiple events
     - Could run sequential simulations
     - Adjust initial sk for subsequent events

  4. Add breakthrough warning:
     If (current_sk / Smax) > 0.7:
         WARNING: Media approaching saturation, consider replacement

For now: Document that model assumes fresh media with adequate capacity
          for the simulated event(s).
""")

print("\n" + "="*80)
