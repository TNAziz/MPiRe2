# Quick Start: Mass Balance Exploration Tools

## New Files Added

Three new files for exploring pollutant parameter effects on mass balance:

1. **`explore_pollutant_mass_balance.py`** - Interactive exploration tool
2. **`batch_mass_balance_analysis.py`** - Automated batch processing
3. **`MASS_BALANCE_EXPLORER_GUIDE.md`** - Comprehensive documentation

## Quick Start

### Install Dependencies (if not already installed)
```bash
pip install -r requirements.txt
```

### Interactive Exploration
```bash
python explore_pollutant_mass_balance.py
```
Then select from the menu which parameter to explore.

### Automated Batch Analysis
```bash
# Quick test (5 values per parameter, ~2-3 minutes)
python batch_mass_balance_analysis.py --quick --no-interaction

# Full analysis (~10-15 minutes)
python batch_mass_balance_analysis.py
```

## What These Tools Do

### Explores Three Key Pollutant Parameters:

1. **Biodegradation Half-Life (HalfBio)**
   - How quickly pollutants degrade biologically
   - Range: 0-500 hours

2. **Sorption Coefficient (Kd)**
   - How strongly pollutants bind to soil
   - Range: 0-100 L/kg

3. **Volatilization Rate (Kvol)**
   - How quickly pollutants evaporate from pond
   - Range: 0 to 1×10⁻⁴ m/s

### For Each Parameter, Shows:

- **Mass balance error** - How well the model conserves mass
- **Removal pathways** - Biodegradation, volatilization, sorption
- **Treatment efficiency** - % of pollutant removed
- **Parameter sensitivity** - Which mechanisms dominate

## Output

All results saved to:
```
mass_balance_analysis/           # Plots and figures
├── mass_balance_vs_HalfBio_*.png
├── mass_balance_vs_Kd1_*.png
├── mass_balance_vs_Kvol_*.png
├── interaction_HalfBio_vs_Kd1_*.png
└── ANALYSIS_SUMMARY.txt         # Summary report

testing/parameter_sweep/results/ # CSV data files
├── degradation_mass_balance.csv
├── sorption_mass_balance.csv
└── volatilization_mass_balance.csv
```

## Visualization Examples

Each single-parameter analysis produces a 4-panel figure:

```
┌─────────────────────┬─────────────────────┐
│  Mass Balance Error │  Fate of Mass       │
│  (should be near 0%)│  (stacked: where    │
│                     │   mass ends up)     │
├─────────────────────┼─────────────────────┤
│  Total Removal      │  Individual         │
│  Efficiency         │  Mechanisms         │
│  (% removed)        │  (separate lines)   │
└─────────────────────┴─────────────────────┘
```

2D interaction plots show heatmaps of:
- Mass balance error across parameter combinations
- Treatment efficiency across parameter space

## Example Use Cases

### 1. Verify Model Reliability
```bash
python batch_mass_balance_analysis.py --quick --no-interaction
cat mass_balance_analysis/ANALYSIS_SUMMARY.txt
```
Check that mass balance errors are < 2% across all parameters.

### 2. Understand Dominant Removal Mechanisms
Run interactive mode and compare the "Individual Mechanisms" panel:
- Low Kd → biodegradation/volatilization dominant
- High Kd → sorption dominant
- Low HalfBio → biodegradation dominant

### 3. Test Specific Pollutant Type
Edit parameter values in the script to focus on your pollutant of interest:
```python
# Example: Test PAH-like compound
kd_values = [5.0, 8.0, 10.0, 15.0, 20.0]  # High sorption
halflife_values = [20.0, 50.0, 100.0]     # Persistent
```

### 4. Compare Conservative vs Reactive
Run degradation sweep and compare:
- HalfBio = 0 (conservative tracer) → 100% should exit or be stored
- HalfBio = 1 hour (reactive) → significant biodegradation

## Integration with Existing Code

These tools use the existing parameter sweep framework (`testing/parameter_sweep/run_parameter_sweep.py`) and extend it with:
- Enhanced visualization (4-panel plots, heatmaps)
- Mass balance focus (error tracking, pathway breakdown)
- User-friendly interfaces (menu-driven, batch processing)

They do NOT modify the core models (`hydraulics.py`, `transport.py`).

## For More Details

See **`MASS_BALANCE_EXPLORER_GUIDE.md`** for:
- Complete parameter descriptions
- Detailed output format specifications
- Interpretation guidelines
- Troubleshooting
- Technical details

## Quick Reference

| Task | Command |
|------|---------|
| Quick test | `python batch_mass_balance_analysis.py --quick --no-interaction` |
| Interactive exploration | `python explore_pollutant_mass_balance.py` |
| Full automated analysis | `python batch_mass_balance_analysis.py` |
| View plots | Check `mass_balance_analysis/*.png` |
| View data | Check `testing/parameter_sweep/results/*.csv` |
| Summary report | Check `mass_balance_analysis/ANALYSIS_SUMMARY.txt` |
