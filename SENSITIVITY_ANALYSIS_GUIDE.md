# Sensitivity Analysis Guide

**Purpose:** Systematic testing of parameter ranges from Excel database to identify mass balance issues and problematic parameter combinations.

**Created:** 2025-11-19

---

## Overview

This sensitivity analysis framework allows you to:
1. **Extract parameters** from Excel database for any media-contaminant combination
2. **Run systematic tests** to identify which parameter ranges cause mass balance issues
3. **Diagnose problems** and identify common failure modes
4. **Generate reports** with visualizations and recommendations

---

## Quick Start

### Option 1: Run Full Sensitivity Analysis (Recommended First Run)

```bash
# This will test:
# - 10 extreme Kd scenarios (Kd >= 1000 L/kg)
# - 5 low reliability scenarios (Reliability = 5)
# - 10 random scenarios for baseline comparison
# Total: ~25 scenarios, ~15-30 minutes

python3 sensitivity_analysis.py
```

**Outputs:**
- `outputs/sensitivity_analysis_results.json` - Raw results
- `outputs/sensitivity_analysis_summary.txt` - Text summary
- Console output with real-time progress

### Option 2: Custom Sensitivity Analysis

```python
from sensitivity_analysis import SensitivityAnalyzer

analyzer = SensitivityAnalyzer()

# Test specific scenarios
result = analyzer.run_single_scenario('Biochar', 'Atrazine')

# Test extreme Kd values
extreme_results = analyzer.run_extreme_kd_analysis(threshold=10000, max_scenarios=5)

# Test low reliability parameters
reliability_results = analyzer.run_reliability_analysis(reliability_level=5, max_scenarios=10)

# Save and summarize
analyzer.save_results()
print(analyzer.generate_summary_report())
```

### Option 3: Analyze Existing Results

```bash
# After running sensitivity analysis, analyze results:
python3 analyze_sensitivity_results.py
```

**Outputs:**
- `outputs/sensitivity_diagnostics_report.txt` - Comprehensive diagnostic report
- `outputs/plots/sensitivity_analysis_diagnostics.png` - 6-panel diagnostic plot
- Console output with identified issues

---

## Module 1: Parameter Extraction

**File:** `parameter_extractor.py`

### Basic Usage

```python
from parameter_extractor import ParameterExtractor

# Initialize
extractor = ParameterExtractor()

# View available options
media_types = extractor.get_available_media()
# ['Base', 'Biochar', 'GAC', 'Iron Filings', 'Wood Chip', 'Zeolite']

contaminants = extractor.get_available_contaminants()
# ['Atrazine', 'Benzo[a]pyrene', 'Bifenthrin', 'Cadmium', ...]

# Get parameters for specific combination
params = extractor.get_parameters('Biochar', 'Atrazine')
# Returns dict with: Kd, alfak, halfbio, Kvol, distributions, reliability, etc.

# Create contam.txt input file
result = extractor.create_contam_file('Biochar', 'Atrazine')
# Creates data/inputs/contam.txt with parameters from Excel
# Backs up existing file to contam.txt.backup
```

### Advanced Features

```python
# Get statistics for a parameter across all combinations
kd_stats = extractor.get_parameter_stats('Kd')
# Returns: count, min, max, mean, median, std, range

# Find extreme Kd scenarios
extreme = extractor.get_extreme_kd_scenarios(threshold=1000)
# Returns list of (media, contaminant, Kd_value) tuples

# Find low reliability scenarios
low_rel = extractor.get_low_reliability_scenarios(max_reliability=5)
# Returns scenarios with Reliability Score = 5 (undocumented estimates)
```

### Example: Test a Specific Scenario

```python
#!/usr/bin/env python3
from parameter_extractor import ParameterExtractor
import subprocess
import sys

# Extract parameters and create input file
extractor = ParameterExtractor()
result = extractor.create_contam_file('GAC', 'Caffeine')

print(f"\nTesting GAC + Caffeine:")
print(f"  Kd = {result['Kd']:.3g} L/kg")
print(f"  Retardation ~ {1 + 1.5*result['Kd']/0.4:.1f}")

# Run model
subprocess.run([sys.executable, 'hydraulics.py'], check=True)
subprocess.run([sys.executable, 'transport.py'], check=True)

print("\nCheck outputs/outC.txt for concentration results")
```

---

## Module 2: Sensitivity Analysis

**File:** `sensitivity_analysis.py`

### What It Does

For each scenario tested:
1. Extracts parameters from Excel
2. Creates contam.txt
3. Runs hydraulics.py
4. Runs transport.py
5. Parses mass balance from output
6. Records results (success/failure, errors, runtime)
7. Identifies issues

### Result Structure

Each simulation produces a `SimulationResult` with:
- `media`, `contaminant` - Scenario identifiers
- `Kd`, `alfak`, `halfbio_days`, `Kvol_per_day` - Parameter values
- `retardation_factor` - Calculated R value
- `mass_balance_error_pct` - Mass balance error percentage
- `mass_in`, `mass_out`, `mass_stored`, `mass_reacted` - Mass components
- `success` - Boolean (did model complete?)
- `runtime_seconds` - Execution time
- `error_message` - If failed, what went wrong
- `reliability_*` - Data quality scores
- `peak_effluent_conc` - Peak concentration in effluent
- `used_equilibrium_sorption` - Boolean (equilibrium vs kinetic)

### Testing Strategies

#### Strategy 1: Extreme Kd Focus

```python
analyzer = SensitivityAnalyzer()

# Test highest Kd values first (most likely to cause issues)
results = analyzer.run_extreme_kd_analysis(
    threshold=1000,      # Test Kd >= 1000 L/kg
    max_scenarios=20     # Test top 20
)

# Check results
for r in results:
    if r.mass_balance_error_pct > 5.0:
        print(f"⚠️  {r.media} + {r.contaminant}: {r.mass_balance_error_pct:.2f}% error")
```

#### Strategy 2: Data Quality Focus

```python
# Test scenarios with lowest reliability (highest uncertainty)
results = analyzer.run_reliability_analysis(
    reliability_level=5,  # Test Reliability = 5 (undocumented estimates)
    max_scenarios=15
)
```

#### Strategy 3: Systematic Sweep

```python
# Test all combinations for a specific media
media = 'Biochar'
contaminants = extractor.get_available_contaminants()

results = []
for contam in contaminants:
    if contam != 'SRP':  # Skip SRP (different mechanism)
        result = analyzer.run_single_scenario(media, contam)
        results.append(result)

analyzer.save_results(f'biochar_sweep_results.json')
```

---

## Module 3: Diagnostic Analysis

**File:** `analyze_sensitivity_results.py`

### What It Does

Analyzes saved results to identify:
1. **Problematic parameter ranges** - Which Kd, R, alfak ranges cause high errors?
2. **Common issues** - What patterns emerge in failures?
3. **Media/contaminant effects** - Which combinations are problematic?
4. **Sorption method impacts** - Equilibrium vs kinetic performance

### Key Analyses

#### 1. Problematic Parameter Identification

```python
diagnostics = SensitivityDiagnostics()

# Identify parameter ranges with high error rates
analysis = diagnostics.identify_problematic_parameters(error_threshold=5.0)

# Returns breakdown by:
# - Kd ranges (0-10, 10-100, 100-1K, 1K-10K, etc.)
# - R ranges (retardation factor)
# - Sorption method (equilibrium vs kinetic)
# - Media type
# - Contaminant type
```

**Example Output:**
```
Kd Analysis:
  Kd 0-10      L/kg:  15 runs,   1 high error (  6.7%), avg error:  1.234%
  Kd 10-100    L/kg:  20 runs,   2 high error ( 10.0%), avg error:  2.456%
  Kd 100-1K    L/kg:  18 runs,   3 high error ( 16.7%), avg error:  3.789%
  Kd 1K-10K    L/kg:  12 runs,   5 high error ( 41.7%), avg error:  7.123%  ⚠️
  Kd 10K-100K  L/kg:   8 runs,   6 high error ( 75.0%), avg error: 12.456%  ⚠️⚠️
  Kd >100K     L/kg:   5 runs,   5 high error (100.0%), avg error: 25.789%  ⚠️⚠️⚠️
```

#### 2. Common Issue Identification

```python
issues = diagnostics.identify_common_issues()

# Automatically detects:
# - Extreme Kd values (>100,000 L/kg)
# - Very slow sorption kinetics (alfak < 1e-6 s⁻¹)
# - Very persistent contaminants (half-life > 10,000 days)
# - Very high retardation (R > 10,000)
# - Model failures/crashes
# - Low reliability parameters causing high errors
```

**Example Output:**
```
⚠️  Issue 1: Extreme Kd values (>100,000 L/kg)
   Affected scenarios: 8
   Average error: 18.234%
   Examples:
     - Biochar + Benzo[a]pyrene: Kd = 14,220,100 L/kg
     - GAC + Pyrene: Kd = 5,432,100 L/kg
     - Biochar + Pyrene: Kd = 3,210,500 L/kg
```

#### 3. Diagnostic Plots

Generates 6-panel diagnostic plot:
1. **Error vs Kd** (log-log plot)
2. **Error vs Retardation Factor** (with R=10 threshold marked)
3. **Error Distribution** (histogram with mean/median)
4. **Error vs alfak** (sorption rate)
5. **Sorption Method Comparison** (equilibrium vs kinetic box plots)
6. **Media Type Comparison** (box plots by media)

---

## Interpretation Guide

### Mass Balance Error Thresholds

| Error | Interpretation | Action |
|-------|----------------|--------|
| < 2% | ✅ Excellent | Model performing well |
| 2-5% | ⚠️ Acceptable | Monitor, may need investigation |
| 5-10% | ⚠️⚠️ Concerning | Investigation recommended |
| > 10% | ❌ Unacceptable | Critical issue - model unreliable |

### Common Patterns and Causes

#### Pattern 1: High Error with Extreme Kd

**Observation:** Error increases with Kd > 10,000 L/kg

**Cause:**
- Very high sorption → most mass in sorbed phase
- Operator splitting errors accumulate
- Submerged zone may have mathematical inconsistency (see CODE_REVIEW_FINDINGS.md)

**Solutions:**
1. Use equilibrium sorption (model already does this for R > 10)
2. Fix submerged zone operator splitting (Critical Issue #1)
3. Increase spatial resolution (more cells)
4. Reduce time step

#### Pattern 2: Kinetic vs Equilibrium Performance

**Observation:** Equilibrium sorption (R > 10) has better mass balance

**Cause:**
- Equilibrium assumption simplifies calculations
- Kinetic sorption uses operator splitting (more complex)
- Submerged zone issues more pronounced for kinetic cases

**Solutions:**
- For high Kd: Equilibrium is appropriate and performs better
- For low-moderate Kd: Fix submerged zone implementation

#### Pattern 3: Media-Specific Issues

**Observation:** Biochar and GAC show higher errors

**Cause:**
- These media have very high Kd values (strong sorbents)
- Falls into extreme Kd regime

**Solutions:**
- Same as Pattern 1
- Consider if these extreme Kd values are realistic (check literature)

#### Pattern 4: Contaminant-Specific Issues

**Observation:** PAHs (Benzo[a]pyrene, Pyrene, etc.) show high errors

**Cause:**
- PAHs have very high Kd values (hydrophobic, strongly sorbing)
- Heavy metals may have very long half-lives (persistent)

**Solutions:**
- Validate parameter values from Excel
- May need specialized modeling approaches for highly hydrophobic compounds

### Red Flags to Investigate

1. **Error > 10% for multiple scenarios** → Model has systematic issue
2. **All failures in one parameter range** → Threshold problem (e.g., Kd > X)
3. **Specific media-contaminant combinations always fail** → Bad parameter values?
4. **Equilibrium always better than kinetic** → Operator splitting issue (known)
5. **Errors correlate with low reliability scores** → Need better parameter data

---

## Example Workflow

### Step 1: Initial Survey

```bash
# Run sensitivity analysis with defaults
python3 sensitivity_analysis.py

# This tests ~25 scenarios in ~15-30 minutes
# Focuses on likely problem areas (extreme Kd, low reliability)
```

### Step 2: Analyze Results

```bash
# Generate diagnostics
python3 analyze_sensitivity_results.py

# Review:
# - outputs/sensitivity_analysis_summary.txt
# - outputs/sensitivity_diagnostics_report.txt
# - outputs/plots/sensitivity_analysis_diagnostics.png
```

### Step 3: Investigate Issues

Based on diagnostic report, investigate specific issues:

```python
from parameter_extractor import ParameterExtractor
from sensitivity_analysis import SensitivityAnalyzer

extractor = ParameterExtractor()
analyzer = SensitivityAnalyzer()

# If Issue: "Biochar + Benzo[a]pyrene has 25% error"

# 1. Check parameters
params = extractor.get_parameters('Biochar', 'Benzo[a]pyrene')
print(f"Kd = {params['Kd']['avg']:.3g} L/kg")
print(f"Reliability: {params['Kd']['reliability']}")
print(f"Reference: {params['Kd']['references']}")

# 2. Check if Kd is realistic
kd_stats = extractor.get_parameter_stats('Kd')
print(f"This Kd is {params['Kd']['avg']/kd_stats['median']:.1f}× higher than median")

# 3. Test with reduced Kd to see if that's the issue
# (would need to manually edit contam.txt)

# 4. Check model outputs for clues
# - Look at outputs/outC.txt for concentration profiles
# - Check if concentrations go negative or exceed input
```

### Step 4: Targeted Testing

```python
# Based on findings, test related scenarios
# Example: If Biochar + PAHs all fail, test all Biochar + PAHs

PAHs = ['Benzo[a]pyrene', 'Pyrene', 'Fluoranthene']

for contam in PAHs:
    result = analyzer.run_single_scenario('Biochar', contam)
    print(f"{contam:20s}: {result.mass_balance_error_pct:.2f}% error, "
          f"Kd={result.Kd:.3g}, R={result.retardation_factor:.1f}")
```

### Step 5: Report Findings

Create summary of:
1. **Which parameter ranges are problematic?**
   - Kd > X causes Y% error
   - R > Z requires equilibrium sorption

2. **Which scenarios should be flagged?**
   - List specific media-contaminant combinations to avoid or handle carefully

3. **What model improvements are needed?**
   - Fix submerged zone operator splitting
   - Validate extreme parameter values
   - Possibly add specialized methods for extreme cases

4. **What data improvements are needed?**
   - Which Reliability 5 parameters need measurement?
   - Which parameter ranges need better documentation?

---

## Advanced Usage

### Custom Parameter Testing

Test with modified parameters (not from Excel):

```python
from project_paths import input_path

# Manually create contam.txt with specific values
with input_path('contam.txt').open('w') as f:
    f.write("120\n")      # halfbio (hours)
    f.write("50000\n")    # Kd (L/kg) - extreme value to test
    f.write("0.001\n")    # alfak (1/s)
    f.write("0\n")        # cBack
    f.write("0\n")        # skBack
    f.write("1.0\n")      # fe1
    f.write("1.0\n")      # fe2
    f.write("0.01\n")     # dispersivity
    f.write("0\n")        # Kvol
    f.write("0\n")        # unused

# Run model and check result
analyzer = SensitivityAnalyzer()
# ... run hydraulics and transport manually ...
```

### Batch Processing

```python
# Test all combinations for selected contaminants
priority_contaminants = ['Atrazine', 'Copper', 'Caffeine', 'DEHP']
all_media = extractor.get_available_media()

for contam in priority_contaminants:
    print(f"\n{'='*60}\nTesting all media for {contam}\n{'='*60}")
    for media in all_media:
        result = analyzer.run_single_scenario(media, contam)
        print(f"  {media:15s}: {result.mass_balance_error_pct:6.3f}% error")

analyzer.save_results(f'priority_contaminants_sweep.json')
```

---

## Troubleshooting

### Issue: "Excel file not found"
**Solution:** Ensure `MPiRe contam summary v050825.xlsx` is in repository root directory

### Issue: "No module named 'openpyxl'"
**Solution:** `pip install openpyxl`

### Issue: "OUTPUTC2.txt not found"
**Cause:** Hydraulics.py not run before transport.py
**Solution:** The sensitivity_analysis.py script runs both automatically

### Issue: Model times out
**Solution:** Increase timeout in `run_single_scenario()`:
```python
result = analyzer.run_single_scenario(media, contam, timeout=300)  # 5 minutes
```

### Issue: All scenarios show 999% error
**Cause:** Mass balance parsing failed
**Solution:** Check that transport.py outputs mass balance summary to stdout

### Issue: Results seem wrong
**Solution:** Test a known scenario manually:
```bash
# Base + Atrazine (should work well, moderate Kd)
python3 -c "from parameter_extractor import ParameterExtractor; ParameterExtractor().create_contam_file('Base', 'Atrazine')"
python3 hydraulics.py
python3 transport.py
# Check output manually
```

---

## Next Steps

Based on sensitivity analysis results:

1. **Prioritize fixes:**
   - Critical: Submerged zone operator splitting (CODE_REVIEW_FINDINGS.md Issue #1)
   - High: Validate extreme Kd values in Excel
   - Medium: Improve low reliability parameters

2. **Expand testing:**
   - Test all 102 media-contaminant combinations
   - Perform uncertainty analysis using distributions from Excel
   - Compare with field data if available

3. **Documentation:**
   - Document acceptable parameter ranges
   - Create list of validated scenarios
   - Flag problematic combinations for users

4. **Model improvements:**
   - Implement fixes from code review
   - Add warning messages for extreme parameters
   - Consider specialized methods for very high Kd

---

**Created:** 2025-11-19
**Version:** 1.0
**Author:** Sensitivity Analysis Framework for MPiRe2
