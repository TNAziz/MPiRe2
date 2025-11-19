# Pollutant Parameter Mass Balance Explorer

## Overview

This tool suite explores how pollutant properties affect mass balance closure and treatment efficiency in the bioretention cell model. It provides comprehensive visualization and analysis of parameter effects.

## Files

### 1. `explore_pollutant_mass_balance.py`
**Interactive exploration tool** with menu-driven interface.

**Features:**
- Interactive parameter selection
- Comprehensive 4-panel visualization for each parameter
- 2D interaction heatmaps
- Statistical summaries
- Option to display plots immediately

**Usage:**
```bash
python explore_pollutant_mass_balance.py
```

Then select from the menu:
1. Biodegradation half-life sweep
2. Sorption coefficient sweep
3. Volatilization rate sweep
4. Degradation-sorption interaction (2D)
5. Run all analyses

### 2. `batch_mass_balance_analysis.py`
**Automated batch processing** for scripted/scheduled analysis.

**Features:**
- Non-interactive execution
- Quick mode for rapid testing
- Optional 2D interaction analysis
- Automated summary report generation

**Usage:**
```bash
# Full comprehensive analysis
python batch_mass_balance_analysis.py

# Quick analysis (fewer parameter values, faster)
python batch_mass_balance_analysis.py --quick

# Skip 2D interaction (saves time)
python batch_mass_balance_analysis.py --no-interaction

# Quick analysis, no interaction
python batch_mass_balance_analysis.py --quick --no-interaction
```

## Parameters Explored

### Biodegradation Half-Life (HalfBio)
- **Units:** hours
- **Range tested:** 0 to 500 hours
- **Physical meaning:** Time for pollutant concentration to degrade to 50% via biological processes
- **Example values:**
  - 0 h: Conservative tracer (no degradation)
  - 1 h: Highly biodegradable (e.g., simple organics)
  - 10 h: Moderate biodegradation (typical organics)
  - 100 h: Persistent pollutants (some PAHs, metals)

### Sorption Coefficient (Kd)
- **Units:** L/kg
- **Range tested:** 0 to 100 L/kg
- **Physical meaning:** Equilibrium partitioning between dissolved and sorbed phases
- **Example values:**
  - 0 L/kg: Non-sorbing (e.g., nitrate)
  - 1 L/kg: Weak sorption
  - 8.3 L/kg: Baseline/moderate sorption
  - 50 L/kg: Strong sorption (e.g., heavy metals, PAHs)

### Volatilization Rate (Kvol)
- **Units:** m/s (or 1/day)
- **Range tested:** 0 to 1×10⁻⁴ m/s
- **Physical meaning:** Rate of mass transfer from water to air at pond surface
- **Example values:**
  - 0 m/s: Non-volatile
  - 1×10⁻¹⁰ m/s: Negligible volatilization (baseline)
  - 1×10⁻⁷ m/s: Moderate (e.g., benzene)
  - 1×10⁻⁵ m/s: High volatilization (e.g., light petroleum products)

## Output Files

### Directory Structure
```
Updated/
├── mass_balance_analysis/          # Figures and summary
│   ├── mass_balance_vs_HalfBio_*.png
│   ├── mass_balance_vs_Kd1_*.png
│   ├── mass_balance_vs_Kvol_*.png
│   ├── interaction_HalfBio_vs_Kd1_*.png
│   └── ANALYSIS_SUMMARY.txt        # Summary report (batch mode)
│
└── testing/parameter_sweep/results/ # CSV data
    ├── degradation_mass_balance.csv
    ├── sorption_mass_balance.csv
    ├── volatilization_mass_balance.csv
    └── degradation_sorption_interaction.csv
```

### Visualization Panels

Each single-parameter analysis generates a **4-panel figure**:

**Panel 1: Mass Balance Error**
- Red line showing relative error (%) vs parameter
- Green shaded zone: acceptable range (±2%)
- Horizontal reference lines at 0%, ±2%

**Panel 2: Fate of Pollutant Mass (Stacked Area)**
- Shows where input mass ends up:
  - Brown: Biodegraded
  - Light blue: Volatilized
  - Orange: Stored (sorbed to soil)
  - Blue: Effluent (breakthrough)
- Total should sum to 100%

**Panel 3: Total Removal Efficiency**
- Green line showing % of input mass removed
- Removal = Biodegraded + Volatilized + Stored
- Does NOT include effluent

**Panel 4: Individual Removal Mechanisms**
- Separate lines for each pathway
- Shows relative importance of different mechanisms
- Helps identify dominant removal process for each parameter range

### 2D Interaction Plots

For two-parameter sweeps, generates a **2-panel heatmap**:

**Left Panel: Mass Balance Error**
- Contour plot showing error across parameter space
- Black contour lines at -2%, 0%, +2%
- Red/green diverging colormap (red = bad, green = good)

**Right Panel: Treatment Efficiency**
- Total removal (%) across parameter space
- Black contour lines at 25%, 50%, 75%
- Green colormap (darker = better removal)

## CSV Output Format

Each CSV file contains one row per simulation with columns:
- `param_name`: Parameter being varied
- `param_value`: Value tested
- `mass_in`: Total mass entering system (mg)
- `mass_out`: Mass exiting via effluent (mg)
- `mass_stored`: Mass stored in soil (mg)
- `mass_biodegraded`: Mass removed via biodegradation (mg)
- `mass_volatilized`: Mass removed via volatilization (mg)
- `mass_balance_error`: Absolute error (mg)
- `relative_error`: Relative error (%)
- `removal_efficiency`: Total removal (%)
- `runtime`: Simulation time (seconds)

## Interpreting Results

### Mass Balance Error
- **|Error| < 2%**: Excellent - model is conserving mass properly
- **2% < |Error| < 5%**: Acceptable - minor numerical issues
- **|Error| > 5%**: Problematic - investigate numerical stability

### Removal Mechanisms
Look for parameter-dependent patterns:
- **Biodegradation dominates** when HalfBio is low (fast degradation)
- **Sorption dominates** when Kd is high (strong partitioning)
- **Volatilization dominates** when Kvol is high (volatile compounds)
- **Effluent dominates** when all removal rates are low (conservative)

### Parameter Interactions
From 2D plots, identify:
- **Synergistic effects**: Multiple removal mechanisms amplify each other
- **Compensating effects**: One mechanism becomes less important when another is active
- **Problem zones**: Parameter combinations that cause mass balance errors

## Example Workflow

### Quick Check
```bash
# Run quick analysis to verify model behavior
python batch_mass_balance_analysis.py --quick --no-interaction

# Review summary
cat mass_balance_analysis/ANALYSIS_SUMMARY.txt

# Check plots
ls mass_balance_analysis/*.png
```

### Detailed Investigation
```bash
# Run comprehensive analysis
python explore_pollutant_mass_balance.py

# Select option 5 (Run all analyses)
# Review plots interactively

# Export data for further analysis
python -c "
import pandas as pd
df = pd.read_csv('testing/parameter_sweep/results/degradation_mass_balance.csv')
print(df[['param_value', 'relative_error', 'removal_efficiency']].to_string())
"
```

### Custom Parameter Range
Edit `explore_pollutant_mass_balance.py` and modify the parameter arrays:
```python
def explore_degradation_rate(explorer):
    # Custom half-life range focusing on 0-10 hour range
    halflife_values = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0])
    ...
```

## Tips for Effective Use

1. **Start with quick mode** to verify everything works before running comprehensive analysis

2. **Use log scale** for parameters spanning orders of magnitude (volatilization, degradation)

3. **Check CSV files** for exact numerical values to complement visual inspection

4. **Run 2D interaction analysis** when you suspect parameters interact non-linearly

5. **Compare against baseline** parameters (stored in `data/inputs/contam.txt`)

6. **Look for systematic trends** rather than individual outliers

7. **Correlate mass balance errors** with removal efficiency to identify if errors are due to:
   - Numerical instability (high removal → unstable)
   - Missing processes (should be zero in all cases here)

## Troubleshooting

### "Module not found" errors
```bash
# Ensure you're running from the Updated/ directory
cd /path/to/Updated
python explore_pollutant_mass_balance.py
```

### Plots not displaying
- Use batch mode which saves plots without displaying
- Or answer 'y' when prompted to display in interactive mode

### Analysis taking too long
- Use `--quick` mode
- Use `--no-interaction` to skip 2D sweeps
- Reduce number of parameter values in the code

### Mass balance errors > 5%
- Check hydraulic outputs are valid
- Verify contaminant parameter file format
- Review recent commits - may indicate regression

## Technical Details

### Mass Balance Equation
```
Mass_In = Mass_Out + Mass_Stored + Mass_Removed + Error

Where:
  Mass_Removed = Mass_Biodegraded + Mass_Volatilized
  Error = Numerical/truncation errors

Relative Error (%) = 100 × Error / Mass_In
```

### Acceptance Criteria
Based on model validation:
- **Target:** |Error| < 2%
- **Acceptable:** |Error| < 5%
- **Problematic:** |Error| > 5%

### Parameter Relationships
```
Degradation: C(t) = C₀ × exp(-k×t)
             where k = ln(2) / HalfBio

Sorption:    S = Kd × C  (linear isotherm)

Volatilization: dM/dt = -Kvol × A × C
```

## References

- See `MASS_BALANCE_FIX_SUMMARY.md` for background on mass balance fix
- See `testing/parameter_sweep/README.md` (if exists) for framework details
- See `transport.py` for implementation of removal mechanisms
